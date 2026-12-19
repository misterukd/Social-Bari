const enc = new TextEncoder();
const b64u = bytes => {
  let s = ""; for (const b of bytes) s += String.fromCharCode(b);
  return btoa(s).replaceAll("=", "").replaceAll("+", "-").replaceAll("/", "_");
};
async function accessToken(sa) {
  const now = Math.floor(Date.now() / 1000);
  const h = b64u(enc.encode(JSON.stringify({alg:"RS256",typ:"JWT"})));
  const c = b64u(enc.encode(JSON.stringify({
    iss:sa.client_email,
    scope:"https://www.googleapis.com/auth/firebase.messaging https://www.googleapis.com/auth/datastore",
    aud:"https://oauth2.googleapis.com/token",iat:now,exp:now+3500
  })));
  const pem = sa.private_key.replaceAll("-----BEGIN PRIVATE KEY-----","").replaceAll("-----END PRIVATE KEY-----","").replaceAll("\n","").replaceAll("\r","").replaceAll(" ","");
  const key = await crypto.subtle.importKey("pkcs8",Uint8Array.from(atob(pem),x=>x.charCodeAt(0)),
    {name:"RSASSA-PKCS1-v1_5",hash:"SHA-256"},false,["sign"]);
  const sig = await crypto.subtle.sign("RSASSA-PKCS1-v1_5",key,enc.encode(h+"."+c));
  const assertion = h+"."+c+"."+b64u(new Uint8Array(sig));
  const r = await fetch("https://oauth2.googleapis.com/token",{method:"POST",
    headers:{"content-type":"application/x-www-form-urlencoded"},
    body:new URLSearchParams({grant_type:"urn:ietf:params:oauth:grant-type:jwt-bearer",assertion})});
  const j=await r.json(); if(!r.ok||!j.access_token) throw new Error("Google OAuth token request failed");
  return j.access_token;
}
async function verifyCaller(token, apiKey) {
  const r=await fetch("https://identitytoolkit.googleapis.com/v1/accounts:lookup?key="+encodeURIComponent(apiKey),
    {method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({idToken:token})});
  const j=await r.json(); if(!r.ok||!j.users?.[0]?.localId) throw new Error("Firebase caller authentication failed");
  return j.users[0].localId;
}
async function getDoc(path, token, project, database) {
  const url="https://firestore.googleapis.com/v1/projects/"+project+"/databases/"+database+"/documents/"+path;
  const r=await fetch(url,{headers:{authorization:"Bearer "+token}});
  const j=await r.json(); if(!r.ok) throw new Error("Firestore read failed ("+r.status+")");
  return j;
}
async function patchDoc(path, token, project, database, fields) {
  const base="https://firestore.googleapis.com/v1/projects/"+project+"/databases/"+database+"/documents/"+path;
  const params=new URLSearchParams();
  for(const key of Object.keys(fields)) params.append("updateMask.fieldPaths",key);
  const r=await fetch(base+"?"+params.toString(),{
    method:"PATCH",
    headers:{authorization:"Bearer "+token,"content-type":"application/json"},
    body:JSON.stringify({fields})
  });
  const j=await r.json();
  if(!r.ok) throw new Error("Firestore update failed ("+r.status+"): "+(j.error?.message||"unknown"));
  return j;
}
const str=(doc,key)=>doc?.fields?.[key]?.stringValue||"";
const cors={"access-control-allow-origin":"*","access-control-allow-methods":"POST, OPTIONS",
  "access-control-allow-headers":"authorization, content-type","content-type":"application/json; charset=utf-8"};
export default { async fetch(request,env) {
  const url=new URL(request.url);
  if(request.method==="OPTIONS") return new Response(null,{headers:cors});
  if(url.pathname!=="/send-call"||request.method!=="POST") return Response.json({error:"not found"},{status:404,headers:cors});
  try {
    const auth=request.headers.get("authorization")||"";
    if(!auth.startsWith("Bearer ")) return Response.json({error:"unauthorized"},{status:401,headers:cors});
    const payload=await request.json(), callId=String(payload.callId||""), calleeId=String(payload.calleeId||"");
    if(!callId||!calleeId) return Response.json({error:"missing callId/calleeId"},{status:400,headers:cors});
    const callerId=await verifyCaller(auth.slice(7),env.FIREBASE_WEB_API_KEY);
    const sa=JSON.parse(env.FIREBASE_SERVICE_ACCOUNT_JSON);
    if(sa.project_id!==env.FIREBASE_PROJECT_ID) throw new Error("Service-account project mismatch");
    const token=await accessToken(sa), database=env.FIRESTORE_DATABASE_ID||"(default)";
    const call=await getDoc("calls/"+encodeURIComponent(callId),token,env.FIREBASE_PROJECT_ID,database);
    if(str(call,"callerId")!==callerId||str(call,"calleeId")!==calleeId||str(call,"status")!=="CALLING")
      return Response.json({error:"call is not authorized or no longer calling"},{status:403,headers:cors});
    const conversationId=str(call,"conversationId"), callType=str(call,"callType");
    if(!conversationId||!["AUDIO","VIDEO"].includes(callType)) return Response.json({error:"invalid call document"},{status:400,headers:cors});
    const profile=await getDoc("users/"+encodeURIComponent(calleeId),token,env.FIREBASE_PROJECT_ID,database);
    const lastSeen=Date.parse(profile?.fields?.lastSeenAt?.timestampValue||"");
    const foreground=profile?.fields?.isOnline?.booleanValue===true &&
      Number.isFinite(lastSeen) && Date.now()-lastSeen<=90_000;
    if(foreground) return Response.json({ok:true,delivery:"foreground"}, {headers:cors});
    const privateDoc=await getDoc("users/"+encodeURIComponent(calleeId)+"/private/account",token,env.FIREBASE_PROJECT_ID,database);
    const fcmToken=str(privateDoc,"fcmToken");
    if(!fcmToken) return Response.json({error:"callee has no registered FCM token"},{status:409,headers:cors});
    const sent=await fetch("https://fcm.googleapis.com/v1/projects/"+env.FIREBASE_PROJECT_ID+"/messages:send",{
      method:"POST",headers:{authorization:"Bearer "+token,"content-type":"application/json"},
      body:JSON.stringify({message:{token:fcmToken,data:{type:"INCOMING_CALL",callId,conversationId,
        callerName:String(payload.callerName||"Social-Bari user").slice(0,80),callType},
        android:{priority:"HIGH",ttl:"45s"}}})});
    const result=await sent.json();
    if(!sent.ok) return Response.json({error:"FCM delivery failed",details:result.error?.message||"unknown"},{status:502,headers:cors});
    await patchDoc("calls/"+encodeURIComponent(callId),token,env.FIREBASE_PROJECT_ID,database,{
      status:{stringValue:"RINGING"},
      updatedAt:{timestampValue:new Date().toISOString()}
    });
    return Response.json({ok:true,delivery:"push",messageName:result.name||"sent"},{headers:cors});
  } catch(e) { return Response.json({error:e?.message||"internal error"},{status:500,headers:cors}); }
}};
