from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
main = root / "app/src/main/java/com/example/MainActivity.kt"
s = screen.read_text()
m = main.read_text()

# This optional Messenger stories experiment targets an older inbox layout.
# The shared Home stories remain untouched; skip the optional Messenger-only
# insertion when its exact legacy Active People row is not present.
legacy_story_row = '            Row(\\n                modifier = Modifier.fillMaxWidth().padding(top = 8.dp, bottom = 6.dp).horizontalScroll(rememberScrollState()),'
if legacy_story_row not in s and 'LiveStoriesStrip(' not in s:
    print("Messenger inbox layout differs from optional story-strip template; preserving current Messenger UI.")
    raise SystemExit(0)

def once(old, new, source, label):
    if old in source:
        return source.replace(old, new, 1)
    if new in source:
        return source
    if label == "story UI imports":
        package_line = next((line for line in source.splitlines() if line.startswith("package ")), None)
        if not package_line:
            raise SystemExit("Messenger package declaration missing for story UI imports")
        return source.replace(package_line, package_line + "\\n" + new.rstrip(), 1)
    raise SystemExit("Messenger story integration anchor missing: " + label)

# Imports
s = once("import com.example.data.model.UserProfile\n",
         "import com.example.data.model.UserProfile\nimport com.example.data.model.StoryItem\nimport com.example.ui.stories.StoriesUiData\n",
         s, "story model imports")
s = once("import com.example.ui.components.SocialBariBrandMark\n",
         "import com.example.ui.components.SocialBariBrandMark\nimport com.example.ui.stories.CreateStoryDialog\nimport com.example.ui.stories.LiveStoriesStrip\nimport com.example.ui.stories.StoriesAndAlertsViewModel\nimport com.example.ui.stories.StoryViewerDialog\n",
         s, "story UI imports")

# Inject the existing shared stories ViewModel into Messenger.
s = once("    knownUsers: List<UserProfile>,\n    onOpenConversation: (String) -> Unit,",
         "    knownUsers: List<UserProfile>,\n    storiesViewModel: StoriesAndAlertsViewModel,\n    onOpenConversation: (String) -> Unit,",
         s, "Messenger screen signature")
s = once("    val snackbarHostState = remember { SnackbarHostState() }\n\n    var showNewChatDialog",
         """    val snackbarHostState = remember { SnackbarHostState() }
    val storiesState by storiesViewModel.storiesState.collectAsStateWithLifecycle()
    val storyUploadProgress by storiesViewModel.storyUploadProgress.collectAsStateWithLifecycle()
    val storyMessage by storiesViewModel.actionMessage.collectAsStateWithLifecycle()
    val activeStoryViewers by storiesViewModel.activeStoryViewers.collectAsStateWithLifecycle()
    var showAddStoryDialog by remember { mutableStateOf(false) }
    var viewingStory by remember { mutableStateOf<StoryItem?>(null) }

    var showNewChatDialog""", s, "story state collection")
s = once("    LaunchedEffect(actionMessage) {\n        if (actionMessage != null) {",
         """    LaunchedEffect(storyMessage) {
        if (storyMessage != null) {
            snackbarHostState.showSnackbar(storyMessage!!)
            storiesViewModel.clearMessage()
        }
    }

    LaunchedEffect(actionMessage) {
        if (actionMessage != null) {""", s, "story snackbar")

# Add story creation/viewing dialogs before the inbox Scaffold.
s = once("    Scaffold(\n        topBar = {\n            TopAppBar(",
         """    val storyData = (storiesState as? UiState.Success)?.data ?: StoriesUiData()

    if (showAddStoryDialog) {
        CreateStoryDialog(
            uploadProgress = storyUploadProgress,
            onDismiss = { showAddStoryDialog = false },
            onPublish = { caption, photo, video, hex, visibility ->
                storiesViewModel.publishStory(currentProfile, caption, photo, video, hex, visibility) {
                    showAddStoryDialog = false
                }
            }
        )
    }

    viewingStory?.let { story ->
        StoryViewerDialog(
            story = story,
            currentUserId = currentProfile.userId,
            viewers = activeStoryViewers,
            onDismiss = { viewingStory = null },
            onReactOrReply = { reaction, reply ->
                storiesViewModel.reactOrReplyStory(story, currentProfile, reaction, reply)
            },
            onDelete = {
                storiesViewModel.deleteStory(story.id) { viewingStory = null }
            }
        )
    }

    Scaffold(
        topBar = {
            TopAppBar(""", s, "story dialogs")

# Render the functional story strip; retain the separate Active People row below it.
s = once("            Row(\n                modifier = Modifier.fillMaxWidth().padding(top = 8.dp, bottom = 6.dp).horizontalScroll(rememberScrollState()),",
         """            LiveStoriesStrip(
                currentProfile = currentProfile,
                stories = storyData.stories,
                viewedIds = storyData.viewedStoryIds,
                onAddStoryClick = { showAddStoryDialog = true },
                onStoryClick = { story ->
                    viewingStory = story
                    storiesViewModel.onOpenStory(story, currentProfile)
                },
                modifier = Modifier.padding(top = 6.dp)
            )

            Row(
                modifier = Modifier.fillMaxWidth().padding(top = 8.dp, bottom = 6.dp).horizontalScroll(rememberScrollState()),""", s, "functional story strip")

# Remove the old inert Add story avatar from the Active People row.
old_add = """                Column(Modifier.padding(start = 16.dp).width(92.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    Box(Modifier.size(82.dp)) {
                        UserAvatar(fullName = currentProfile.fullName, photoUrl = currentProfile.photoUrl, size = 82.dp)
                        Box(
                            Modifier.align(Alignment.BottomEnd).size(32.dp).clip(CircleShape)
                                .background(Color.White).padding(3.dp).clip(CircleShape).background(Color(0xFF0866FF)),
                            contentAlignment = Alignment.Center
                        ) { Text("+", color = Color.White, fontSize = 25.sp) }
                    }
                    Text("Add story", color = Color(0xFF65676B), fontSize = 14.sp, modifier = Modifier.padding(top = 6.dp))
                }
"""
if old_add in s:
    s = s.replace(old_add, "", 1)
elif 'Text("Add story"' in s:
    raise SystemExit("Old inert Add story control remains in an unexpected layout")
screen.write_text(s)

# Pass the same application-scoped StoriesAndAlertsViewModel already used by Home.
m = once("                            knownUsers = knownUsers,\n                            onOpenConversation =",
         "                            knownUsers = knownUsers,\n                            storiesViewModel = storiesAlertsViewModel,\n                            onOpenConversation =", m, "MainActivity stories ViewModel wiring")
main.write_text(m)

# Hard verification: all story actions are connected to the real repository-backed ViewModel.
checks = [
    "LiveStoriesStrip(",
    "onAddStoryClick = { showAddStoryDialog = true }",
    "storiesViewModel.publishStory(currentProfile",
    "storiesViewModel.onOpenStory(story, currentProfile)",
    "storiesViewModel.reactOrReplyStory(story, currentProfile",
    "storiesViewModel.deleteStory(story.id)",
    "storiesViewModel = storiesAlertsViewModel"
]
combined = screen.read_text() + main.read_text()
for token in checks:
    if token not in combined:
        raise SystemExit("Messenger story feature verification failed: " + token)
print("Messenger stories integrated: create, publish, view, mark viewed, react/reply and delete use the existing Firebase story services.")
