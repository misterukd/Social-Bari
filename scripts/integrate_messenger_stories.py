from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
main = root / "app/src/main/java/com/example/MainActivity.kt"
s = screen.read_text()
m = main.read_text()

def once(old, new, source, label):
    if old in source:
        return source.replace(old, new, 1)
    if new in source:
        return source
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

# Remove the legacy inert Add story Column, allowing harmless formatting differences.
needle = 'Text("Add story"'
if needle in s:
    text_pos = s.index(needle)
    column_pos = s.rfind("Column(", 0, text_pos)
    if column_pos < 0:
        raise SystemExit("Cannot locate legacy Add story container")
    open_brace = s.find("{", column_pos, text_pos)
    if open_brace < 0:
        raise SystemExit("Cannot locate legacy Add story container body")
    depth = 0
    close_brace = -1
    for i in range(open_brace, len(s)):
        if s[i] == "{":
            depth += 1
        elif s[i] == "}":
            depth -= 1
            if depth == 0:
                close_brace = i + 1
                break
    if close_brace < 0:
        raise SystemExit("Cannot safely remove legacy Add story container: unbalanced braces")
    s = s[:column_pos] + s[close_brace:]
if needle in s:
    raise SystemExit("Old inert Add story control remains after removal")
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
