const enc = new TextEncoder();
const b64u = bytes => {
  let s = ""; for (const b of bytes) s += String.fromCharCode(b);
  return btoa(s).replaceAll("=", "").replaceAll("+", "-").replaceAll("/", "_");
};
async function accessToken(sa) {
  const now = Math.floor(Date.now()/1000);
  const h=b64u(enc.encode(JSON.stringify({alg:"RS256",typ:"JWT"})));
  const c=b64u(enc.encode(JSON.stringify({iss:sa.client_email,scope:"https://www.googleapis.com/auth/firebase.messaging https://www.googleapis.com/auth/datastore",aud:"https://oauth2.googleapis.com/token",iat:now,exp:now+3500})));
  const pem=sa.private_key.replaceAll("-----BEGIN PRIVATE KEY-----","").replaceAll("-----END PRIVATE KEY-----","").replaceAll("\n","").replaceAll("\r","").replaceAll(" ","");
  const key=await crypto.subtle.importKey("pkcs8",Uint8Array.from(atob(pem),x=>x.charCodeAt(0)),{name:"RSASSA-PKCS1-v1_5",hash:"SHA-256"},false,["sign"]);
  const sig=await crypto.subtle.sign("RSASSA-PKCS1-v1_5",key,enc.encode(h+"."+c));
  const assertion=h+"."+c+"."+b64u(new Uint8Array(sig));
  const r=await fetch("https://oauth2.googleapis.com/token",{method:"POST",headers:{"content-type":"application/x-www-form-urlencoded"},body:new URLSearchParams({grant_type:"urn:ietf:params:oauth:grant-type:jwt-bearer",assertion})});
  const j=await r.json(); if(!r.ok||!j.access_token) throw new Error("Google OAuth token request failed"); return j.access_token;
}
async function verifyCaller(idToken,apiKey) {
  const r=await fetch("https://identitytoolkit.googleapis.com/v1/accounts:lookup?key="+encodeURIComponent(apiKey),{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({idToken})});
  const j=await r.json(); if(!r.ok||!j.users?.[0]?.localId) throw new Error("Firebase authentication failed"); return j.users[0].localId;
}
async function getDoc(path,token,project,database) {
  const url="https://firestore.googleapis.com/v1/projects/"+project+"/databases/"+database+"/documents/"+path;
  const r=await fetch(url,{headers:{authorization:"Bearer "+token}}); const j=await r.json();
  if(!r.ok) throw new Error("Firestore read failed ("+r.status+")"); return j;
}
const field=(doc,key)=>doc?.fields?.[key];
const str=(doc,key)=>field(doc,key)?.stringValue||"";
const cors={"access-control-allow-origin":"*","access-control-allow-methods":"POST, OPTIONS","access-control-allow-headers":"authorization, content-type","content-type":"application/json; charset=utf-8"};
export default {async fetch(request,env) {
  const url=new URL(request.url);
  if(request.method==="OPTIONS") return new Response(null,{headers:cors});
  if(url.pathname!=="/send-message"||request.method!=="POST") return Response.json({error:"not found"},{status:404,headers:cors});
  try {
    const auth=request.headers.get("authorization")||"";
    if(!auth.startsWith("Bearer ")) return Response.json({error:"unauthorized"},{status:401,headers:cors});
    const body=await request.json(), conversationId=String(body.conversationId||""), messageId=String(body.messageId||"");
    if(!/^[A-Za-z0-9_-]{1,150}$/.test(conversationId)||!/^[A-Za-z0-9_-]{1,150}$/.test(messageId))
      return Response.json({error:"invalid conversationId/messageId"},{status:400,headers:cors});
    const senderId=await verifyCaller(auth.slice(7),env.FIREBASE_WEB_API_KEY);
    const sa=env.FIREBASE_SERVICE_ACCOUNT_JSON
      ? JSON.parse(env.FIREBASE_SERVICE_ACCOUNT_JSON)
      : {project_id:env.FIREBASE_PROJECT_ID,client_email:env.FIREBASE_CLIENT_EMAIL,private_key:(env.FIREBASE_PRIVATE_KEY||"").replaceAll("\\n","\n")};
    if(!sa.project_id||!sa.client_email||!sa.private_key) throw new Error("Missing Firebase service-account configuration");
    if(sa.project_id!==env.FIREBASE_PROJECT_ID) throw new Error("Service-account project mismatch");
    const token=await accessToken(sa), db=env.FIRESTORE_DATABASE_ID||"(default)", project=env.FIREBASE_PROJECT_ID;
    const msg=await getDoc("messages/"+messageId,token,project,db);
    if(str(msg,"conversationId")!==conversationId||str(msg,"senderId")!==senderId)
      return Response.json({error:"message does not belong to authenticated sender/conversation"},{status:403,headers:cors});
    const conv=await getDoc("conversations/"+conversationId,token,project,db);
    const participants=field(conv,"participantIds")?.arrayValue?.values||[];
    const recipientId=participants.map(x=>x.stringValue).find(x=>x&&x!==senderId);
    if(!recipientId) return Response.json({error:"recipient not found"},{status:409,headers:cors});
    const sender=await getDoc("users/"+encodeURIComponent(senderId),token,project,db);
    const privateDoc=await getDoc("users/"+encodeURIComponent(recipientId)+"/private/account",token,project,db);
    const fcmToken=str(privateDoc,"fcmToken");
    if(!fcmToken) return Response.json({error:"recipient has no registered FCM token"},{status:409,headers:cors});
    const senderName=(str(sender,"fullName")||str(msg,"senderName")||"New message").slice(0,60);
    const messageText=str(msg,"text");
    const mediaType=str(msg,"mediaType");
    const preview=(messageText|| (mediaType&&mediaType!=="TEXT" ? "Sent a "+mediaType.toLowerCase() : "Sent you a message")).slice(0,180);
    const avatar=str(sender,"photoUrl").slice(0,500);
    const sent=await fetch("https://fcm.googleapis.com/v1/projects/"+project+"/messages:send",{
      method:"POST",headers:{authorization:"Bearer "+token,"content-type":"application/json"},
      body:JSON.stringify({message:{token:fcmToken,data:{type:"CHAT_MESSAGE",title:senderName,body:preview,conversationId,senderId,avatarUrl:avatar,messageId},
        android:{priority:"HIGH",ttl:"2419200s"}}})});
    const result=await sent.json();
    if(!sent.ok) return Response.json({error:"FCM send failed",details:result.error?.message||"unknown"},{status:502,headers:cors});
    return Response.json({ok:true,delivery:"queued",messageName:result.name||"sent"},{headers:cors});
  } catch(e) { return Response.json({error:e?.message||"internal error"},{status:500,headers:cors}); }
}};
