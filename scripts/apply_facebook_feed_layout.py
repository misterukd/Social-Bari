from pathlib import Path
import sys
import re
root=Path(sys.argv[1]); base=root/"app/src/main/java/com/example"
def f(rel): return base/rel
def edit(rel,fn):
 p=f(rel); s=p.read_text(); p.write_text(fn(s))
def topbar(s):
 s=s.replace("import androidx.compose.material.icons.rounded.LocationOn\n","import androidx.compose.material.icons.rounded.LocationOn\nimport androidx.compose.material.icons.rounded.Menu\n")
 a=s.index("@Composable\nfun SocialBariTopBar("); b=s.index("\n@Composable\nfun CreatePostComposerCard(",a)
 n=r'''@Composable
fun SocialBariTopBar(fullName:String,photoUrl:String?,onSearchClick:()->Unit,onMessengerClick:()->Unit,onProfileClick:()->Unit,onMenuClick:()->Unit,onCreatePostClick:()->Unit,isHome:Boolean,modifier:Modifier=Modifier) {
 Surface(modifier=modifier.fillMaxWidth(),color=Color(0xFF0866FF),tonalElevation=0.dp,shadowElevation=2.dp) {
  Row(modifier=Modifier.fillMaxWidth().height(60.dp).padding(horizontal=12.dp),verticalAlignment=Alignment.CenterVertically,horizontalArrangement=Arrangement.spacedBy(8.dp)) {
   SocialBariBrandMark(showWordmark=true,wordmarkColor=Color.White,modifier=Modifier.weight(1f))
   IconButton(onClick=onSearchClick,modifier=Modifier.size(42.dp).testTag("topbar_search_button")) { Icon(Icons.Rounded.Search,contentDescription=stringResource(R.string.cd_search),tint=Color.White,modifier=Modifier.size(28.dp)) }
   Surface(modifier=Modifier.size(40.dp).clip(CircleShape).clickable(onClick=onMessengerClick).testTag("topbar_messenger_button"),color=Color.White,shape=CircleShape) {
    Box(contentAlignment=Alignment.Center) { Icon(Icons.AutoMirrored.Rounded.Chat,contentDescription=stringResource(R.string.cd_messenger),tint=Color(0xFF0866FF),modifier=Modifier.size(23.dp)) }
   }
   IconButton(onClick=onMenuClick,modifier=Modifier.size(42.dp).testTag("topbar_menu_button")) { Icon(Icons.Rounded.Menu,contentDescription="Menu",tint=Color.White,modifier=Modifier.size(30.dp)) }
  }
 }
}
'''
 return s[:a]+n+s[b:]
def composer(s):
 a=s.index("@Composable\nfun CreatePostComposerCard("); b=s.index("\n@Composable\nprivate fun ComposerQuickAction(",a)
 n=r'''@Composable
fun CreatePostComposerCard(fullName:String,photoUrl:String?,onProfileClick:()->Unit,onComposerClick:()->Unit,modifier:Modifier=Modifier) {
 Surface(modifier=modifier.fillMaxWidth(),color=Color.White) {
  Row(modifier=Modifier.fillMaxWidth().padding(horizontal=14.dp,vertical=12.dp),verticalAlignment=Alignment.CenterVertically,horizontalArrangement=Arrangement.spacedBy(12.dp)) {
   Box(modifier=Modifier.clip(CircleShape).clickable(onClick=onProfileClick)) { UserAvatar(fullName=fullName,photoUrl=photoUrl,size=42.dp) }
   Surface(shape=RoundedCornerShape(28.dp),color=Color.White,modifier=Modifier.weight(1f).height(46.dp).border(1.dp,Color(0xFFD0D3D8),RoundedCornerShape(28.dp)).clip(RoundedCornerShape(28.dp)).clickable(onClick=onComposerClick).testTag("composer_prompt_button")) {
    Box(modifier=Modifier.fillMaxSize().padding(horizontal=16.dp),contentAlignment=Alignment.CenterStart) { Text("What's on your mind?",style=MaterialTheme.typography.bodyLarge,color=Color(0xFF25282D),maxLines=1,overflow=TextOverflow.Ellipsis) }
   }
   IconButton(onClick=onComposerClick,modifier=Modifier.size(42.dp).testTag("composer_photo_button")) { Icon(Icons.Rounded.PhotoLibrary,contentDescription=stringResource(R.string.composer_photo),tint=Color(0xFF606770),modifier=Modifier.size(27.dp)) }
  }
 }
}
'''
 return s[:a]+n+s[b:]
def stories(s):
 s=s.replace("import androidx.compose.foundation.layout.padding\n","import androidx.compose.foundation.layout.padding\nimport androidx.compose.foundation.layout.offset\n")
 a=s.index("@Composable\nfun LiveStoriesStrip("); b=s.index("\n@Composable\nfun CreateStoryDialog(",a)
 n=r'''@Composable
fun LiveStoriesStrip(currentProfile:UserProfile,stories:List<StoryItem>,viewedIds:Set<String>,onAddStoryClick:()->Unit,onStoryClick:(StoryItem)->Unit,modifier:Modifier=Modifier) {
 LazyRow(modifier=modifier.fillMaxWidth().background(Color.White).padding(vertical=10.dp),contentPadding=PaddingValues(horizontal=8.dp),horizontalArrangement=Arrangement.spacedBy(8.dp)) {
  item {
   Box(modifier=Modifier.width(116.dp).height(210.dp).clip(RoundedCornerShape(14.dp)).background(Color(0xFFE7E9ED)).clickable(onClick=onAddStoryClick).testTag("add_story_card")) {
    if(!currentProfile.photoUrl.isNullOrBlank()) AsyncImage(model=currentProfile.photoUrl,contentDescription=null,contentScale=ContentScale.Crop,modifier=Modifier.fillMaxWidth().height(158.dp).align(Alignment.TopCenter))
    Box(modifier=Modifier.align(Alignment.TopCenter).fillMaxWidth().height(158.dp).background(Color.Black.copy(alpha=.08f)))
    Surface(modifier=Modifier.align(Alignment.BottomCenter).fillMaxWidth().height(58.dp),color=Color.White,shape=RoundedCornerShape(bottomStart=14.dp,bottomEnd=14.dp)) {
     Column(horizontalAlignment=Alignment.CenterHorizontally,verticalArrangement=Arrangement.Bottom) {
      Box(modifier=Modifier.offset(y=(-12).dp).size(34.dp).clip(CircleShape).background(Color(0xFF0866FF)).border(3.dp,Color.White,CircleShape),contentAlignment=Alignment.Center) { Icon(Icons.Rounded.Add,contentDescription=null,tint=Color.White,modifier=Modifier.size(25.dp)) }
      Text("Create story",modifier=Modifier.offset(y=(-5).dp),fontWeight=FontWeight.SemiBold,color=Color(0xFF17191C),style=MaterialTheme.typography.labelLarge)
     }
    }
   }
  }
  items(stories,key={it.id}) { story ->
   val seen=story.id in viewedIds || story.authorId==currentProfile.userId
   Box(modifier=Modifier.width(116.dp).height(210.dp).clip(RoundedCornerShape(14.dp)).clickable { onStoryClick(story) }.testTag("story_card_"+story.id)) {
    if(!story.mediaUrl.isNullOrBlank()) AsyncImage(model=story.mediaUrl,contentDescription=story.authorName,contentScale=ContentScale.Crop,modifier=Modifier.fillMaxSize()) else Box(modifier=Modifier.fillMaxSize().background(Color(0xFF314C77)))
    Box(modifier=Modifier.fillMaxSize().background(Brush.verticalGradient(listOf(Color.Black.copy(alpha=.10f),Color.Transparent,Color.Black.copy(alpha=.62f)))))
    Box(modifier=Modifier.align(Alignment.TopStart).padding(9.dp).size(48.dp).border(3.dp,if(seen) Color.LightGray else Color(0xFF0866FF),CircleShape).padding(3.dp)) { UserAvatar(fullName=story.authorName,photoUrl=story.authorPhotoUrl,size=40.dp) }
    Text(story.authorName,modifier=Modifier.align(Alignment.BottomStart).padding(10.dp),color=Color.White,fontWeight=FontWeight.Bold,style=MaterialTheme.typography.labelLarge,maxLines=2,overflow=TextOverflow.Ellipsis)
   }
  }
 }
}
'''
 return s[:a]+n+s[b:]
def home(s):
 s=s.replace("contentPadding = PaddingValues(16.dp),","contentPadding = PaddingValues(0.dp),").replace("verticalArrangement = Arrangement.spacedBy(14.dp)","verticalArrangement = Arrangement.spacedBy(0.dp)")
 a=s.find("            item {\n                Surface(\n                    modifier = Modifier.widthIn(max = 640.dp).fillMaxWidth(),")
 if a>=0:
  b=s.find("            item {\n                CreatePostComposerCard(",a)
  if b<0: raise SystemExit("home composer anchor missing")
  s=s[:a]+s[b:]
 a=s.find("            item {\n                Row(",s.find("LiveStoriesStrip("))
 if a>=0:
  b=s.find("            when (val ui = feedState)",a)
  if b>0:s=s[:a]+s[b:]
 s=s.replace("    modifier: Modifier = Modifier\n) {\n    val feedState","    modifier: Modifier = Modifier,\n    createPostRequest: Int = 0\n) {\n    val feedState",1)
 s=s.replace("    LaunchedEffect(feedMessage) {","    LaunchedEffect(createPostRequest) { if(createPostRequest>0){editingPost=null;showComposerDialog=true} }\n    LaunchedEffect(feedMessage) {",1)
 return s
def posts(s):
 s=s.replace("shape = RoundedCornerShape(22.dp),\n        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surface)\n    ,\n        elevation = CardDefaults.cardElevation(defaultElevation = 6.dp)","shape = RoundedCornerShape(0.dp),\n        colors = CardDefaults.cardColors(containerColor = Color.White),\n        elevation = CardDefaults.cardElevation(defaultElevation = 0.dp)",1)
 s=s.replace("Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {","Column(modifier = Modifier.padding(horizontal = 12.dp, vertical = 10.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {",1)
 s=s.replace(".heightIn(min = 180.dp, max = 320.dp)",".heightIn(min = 220.dp, max = 420.dp)",1)
 return s
def main(s):
 s=s.replace("import androidx.compose.runtime.getValue\n","import androidx.compose.runtime.getValue\nimport androidx.compose.runtime.setValue\n").replace("import androidx.compose.ui.graphics.vector.ImageVector\n","import androidx.compose.ui.graphics.vector.ImageVector\n").replace("import com.example.ui.components.SocialBariTopBar\n","import com.example.ui.components.SocialBariTopBar\nimport com.example.ui.components.UserAvatar\n")
 old="""    val tabs = listOf(
        MainNavTab(SocialBariRoutes.HOME, R.string.nav_home, Icons.Rounded.Home, Icons.Outlined.Home),
        MainNavTab(SocialBariRoutes.DASHBOARD, R.string.nav_dashboard, Icons.Rounded.Dashboard, Icons.Outlined.Dashboard),
        MainNavTab(SocialBariRoutes.FRIENDS, R.string.nav_friends, Icons.Rounded.People, Icons.Outlined.PeopleOutline),
        MainNavTab(SocialBariRoutes.VIDEO, R.string.nav_video, Icons.Rounded.OndemandVideo, Icons.Outlined.OndemandVideo),
        MainNavTab(SocialBariRoutes.NOTIFICATIONS, R.string.nav_notifications, Icons.Rounded.Notifications, Icons.Outlined.Notifications),
        MainNavTab(SocialBariRoutes.MENU, R.string.nav_menu, Icons.Rounded.Menu, Icons.Outlined.Menu)
    )"""
 new="""    var createPostRequest by remember { mutableStateOf(0) }
    val tabs = listOf(
        MainNavTab(SocialBariRoutes.HOME,R.string.nav_home,Icons.Rounded.Home,Icons.Outlined.Home),
        MainNavTab(SocialBariRoutes.FRIENDS,R.string.nav_friends,Icons.Rounded.People,Icons.Outlined.PeopleOutline),
        MainNavTab(SocialBariRoutes.VIDEO,R.string.nav_video,Icons.Rounded.OndemandVideo,Icons.Outlined.OndemandVideo),
        MainNavTab(SocialBariRoutes.NOTIFICATIONS,R.string.nav_notifications,Icons.Rounded.Notifications,Icons.Outlined.Notifications),
        MainNavTab(SocialBariRoutes.MENU,R.string.nav_menu,Icons.Rounded.Menu,Icons.Outlined.Menu)
    )"""
 if old not in s: raise SystemExit("nav tabs block not found")
 s=s.replace(old,new,1)
 call_start = s.index("SocialBariTopBar(")
 depth = 0
 call_end = -1
 for pos in range(call_start, len(s)):
  if s[pos] == "(":
   depth += 1
  elif s[pos] == ")":
   depth -= 1
   if depth == 0:
    call_end = pos
    break
 if call_end < 0:
  raise SystemExit("SocialBariTopBar closing call not found")
 call = s[call_start:call_end]
 if "onMenuClick =" not in call:
  profile_pattern = re.compile(r"(?m)^(\s*)onProfileClick = \{ navController\.navigate\(SocialBariRoutes\.PROFILE\) \},\s*$")
  match = profile_pattern.search(call)
  if not match:
   raise SystemExit("SocialBariTopBar profile argument not found in topBar call")
  indent = match.group(1)
  additions = (
   f"{indent}onMenuClick = {{ navigateToTab(SocialBariRoutes.MENU) }},\n"
   f"{indent}onCreatePostClick = {{ navigateToTab(SocialBariRoutes.HOME); createPostRequest++ }},\n"
   f"{indent}isHome = currentRoute == SocialBariRoutes.HOME,\n"
  )
  insert_at = call_start + match.end()
  s = s[:insert_at] + "\n" + additions.rstrip("\n") + s[insert_at:]
 lines=s.splitlines(); seen=set(); cleaned=[]
 for line in lines:
  if line.startswith("import "):
   if line in seen: continue
   seen.add(line)
  cleaned.append(line)
 s="\n".join(cleaned)+"\n"
 s=s.replace('icon = { Icon(if (selected) tab.selectedIcon else tab.unselectedIcon, contentDescription = label) },','icon = { if(tab.route==SocialBariRoutes.PROFILE) UserAvatar(fullName=profile.fullName,photoUrl=profile.photoUrl,size=30.dp) else Icon(if(selected) tab.selectedIcon else tab.unselectedIcon,contentDescription=label) },',1)
 s=s.replace("label = { Text(label) },\n                          colors = NavigationBarItemDefaults.colors(\n                              selectedIconColor = MaterialTheme.colorScheme.onSecondaryContainer,\n                              selectedTextColor = MaterialTheme.colorScheme.secondary,\n                              indicatorColor = MaterialTheme.colorScheme.secondaryContainer,\n                              unselectedIconColor = MaterialTheme.colorScheme.onSurfaceVariant,\n                              unselectedTextColor = MaterialTheme.colorScheme.onSurfaceVariant","label = { Text(label,maxLines=1) },\n                          alwaysShowLabel = true,\n                          colors = NavigationBarItemDefaults.colors(\n                              selectedIconColor = Color(0xFF0866FF),\n                              selectedTextColor = Color(0xFF0866FF),\n                              indicatorColor = Color.Transparent,\n                              unselectedIconColor = Color(0xFF606770),\n                              unselectedTextColor = Color(0xFF606770)",1)
 s=s.replace("""                            onAuthorClick = { uid ->
                                if (uid == profile.userId) navController.navigate(SocialBariRoutes.PROFILE)
                                else navController.navigate(SocialBariRoutes.userProfileRoute(uid))
                            }
                        )""","""                            onAuthorClick = { uid ->
                                if (uid == profile.userId) navController.navigate(SocialBariRoutes.PROFILE)
                                else navController.navigate(SocialBariRoutes.userProfileRoute(uid))
                            },
                            createPostRequest = createPostRequest
                        )""",1)
 # Override the earlier workflow shell pass so the final bottom bar is white.
 s=re.sub(r"NavigationBar\s*\(\s*modifier = Modifier.height\(72.dp\),\s*containerColor = Color\(0xFF062F91\),\s*windowInsets = WindowInsets.navigationBars\s*\)", "NavigationBar(\n                            modifier = Modifier.height(68.dp),\n                            containerColor = Color.White,\n                            windowInsets = WindowInsets.navigationBars\n                        )", s, count=1)
 if "alwaysShowLabel = true" not in s:
  raise SystemExit("Bottom navigation labels verification failed")
 return s
edit("ui/components/SocialBariComponents.kt",topbar); edit("ui/components/SocialBariComponents.kt",composer)
edit("ui/stories/StoriesComponents.kt",stories); edit("ui/home/HomeScreen.kt",home)
edit("ui/home/PostComposerAndCards.kt",posts); edit("MainActivity.kt",main)
def palette(s):
 pairs=[
 ("val BariBlue = Color(0xFF1746D1)","val BariBlue = Color(0xFF0866FF)"),
 ("val BariBlueDark = Color(0xFF0B1F4D)","val BariBlueDark = Color(0xFF1B365D)"),
 ("val BariBlueLight = Color(0xFFA9C4FF)","val BariBlueLight = Color(0xFF74B7FF)"),
 ("val BariBlueContainerLight = Color(0xFFE8EEFF)","val BariBlueContainerLight = Color(0xFFE7F3FF)"),
 ("val BariCoral = Color(0xFFD4AF37) // legacy name; premium metallic gold","val BariCoral = Color(0xFF42B72A) // compatibility token"),
 ("val BariCoralLight = Color(0xFFF5D76E)","val BariCoralLight = Color(0xFFB7E4A8)"),
 ("val BariCoralContainerLight = Color(0xFFFFF5D6)","val BariCoralContainerLight = Color(0xFFEAF7E5)"),
 ("val BariCoralContainerDark = Color(0xFF624400)","val BariCoralContainerDark = Color(0xFF244B1B)"),
 ("val LightBackground = Color(0xFFF5F7FF)","val LightBackground = Color(0xFFF0F2F5)"),
 ("val LightSurfaceVariant = Color(0xFFEAF0FF)","val LightSurfaceVariant = Color(0xFFF0F2F5)"),
 ("val LightOnSurface = Color(0xFF101B36)","val LightOnSurface = Color(0xFF1C1E21)"),
 ("val LightOnSurfaceVariant = Color(0xFF53627D)","val LightOnSurfaceVariant = Color(0xFF606770)"),
 ("val LightOutline = Color(0xFF91A4C5)","val LightOutline = Color(0xFFCED0D4)"),
 ("val LightOutlineVariant = Color(0xFFD4E0F5)","val LightOutlineVariant = Color(0xFFE4E6EB)")]
 for a,b in pairs:s=s.replace(a,b)
 return s
edit("core/designsystem/Color.kt",palette)
edit("ui/navigation/SocialBariRoutes.kt",lambda s:s.replace("val topLevelRoutes = setOf(HOME, DASHBOARD, FRIENDS, VIDEO, NOTIFICATIONS, MENU)","val topLevelRoutes = setOf(HOME, DASHBOARD, FRIENDS, VIDEO, NOTIFICATIONS, MENU, PROFILE)"))
print("Facebook-inspired Feed patch applied.")
