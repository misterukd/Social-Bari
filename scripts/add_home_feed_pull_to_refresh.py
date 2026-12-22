from pathlib import Path
import sys

root = Path(sys.argv[1])
home = root / "app/src/main/java/com/example/ui/home/HomeScreen.kt"
view_model = root / "app/src/main/java/com/example/ui/home/FeedViewModel.kt"
repository = root / "app/src/main/java/com/example/data/repository/FeedRepository.kt"

for path in (home, view_model, repository):
    if not path.is_file():
        raise SystemExit(f"Required feed source is missing: {path}")

# Repository: force a server read for both visible feed streams on user refresh.
s = repository.read_text(encoding="utf-8")
if "import com.google.firebase.firestore.Source" not in s:
    s = s.replace(
        "import com.google.firebase.firestore.Query\n",
        "import com.google.firebase.firestore.Query\nimport com.google.firebase.firestore.Source\n",
        1,
    )
method_anchor = "    suspend fun fetchNextPublicFeedPage(\n"
method = """    /** Force the latest feed queries through the server when the user pulls to refresh. */
    suspend fun refreshFeedFromServer(): Result<Unit> = try {
        val uid = requireUserId()
        db.collection("posts")
            .whereEqualTo("visibility", PostVisibility.PUBLIC.name)
            .orderBy("createdAt", Query.Direction.DESCENDING)
            .limit(20L)
            .get(Source.SERVER)
            .await()
        db.collection("posts")
            .whereEqualTo("authorId", uid)
            .orderBy("createdAt", Query.Direction.DESCENDING)
            .limit(30L)
            .get(Source.SERVER)
            .await()
        Result.success(Unit)
    } catch (e: CancellationException) {
        throw e
    } catch (e: Exception) {
        handleFirestoreError(e, OperationType.LIST, "posts")
        Result.failure(e)
    }

"""
if "suspend fun refreshFeedFromServer()" not in s:
    if method_anchor not in s:
        raise SystemExit("FeedRepository insertion anchor not found")
    s = s.replace(method_anchor, method + method_anchor, 1)
repository.write_text(s, encoding="utf-8")

# ViewModel: reset pagination and expose a refresh state for the Material 3 indicator.
s = view_model.read_text(encoding="utf-8")
state_anchor = "    private val _isLoadingMore = MutableStateFlow(false)\n"
state_block = """    private val _isRefreshing = MutableStateFlow(false)
    val isRefreshing: StateFlow<Boolean> = _isRefreshing.asStateFlow()

"""
if "val isRefreshing: StateFlow<Boolean>" not in s:
    if state_anchor not in s:
        raise SystemExit("FeedViewModel refresh-state anchor not found")
    s = s.replace(state_anchor, state_block + state_anchor, 1)
method_anchor = "    fun loadMoreFeed() {\n"
refresh_method = """    fun refreshFeed() {
        if (_isRefreshing.value) return
        viewModelScope.launch {
            _isRefreshing.value = true
            lastCursor = null
            _extraPagedPosts.value = emptyList()
            _hasMorePages.value = true
            try {
                feedRepository.refreshFeedFromServer()
                    .onFailure { error ->
                        _actionMessage.value = error.localizedMessage ?: "Could not refresh feed"
                    }
            } finally {
                _isRefreshing.value = false
            }
        }
    }

"""
if "fun refreshFeed()" not in s:
    if method_anchor not in s:
        raise SystemExit("FeedViewModel refresh-method anchor not found")
    s = s.replace(method_anchor, refresh_method + method_anchor, 1)
view_model.write_text(s, encoding="utf-8")

# Home screen: wrap the existing LazyColumn, preserving every feed item and action.
s = home.read_text(encoding="utf-8")
pull_import = "import androidx.compose.material3.pulltorefresh.PullToRefreshBox"
if pull_import not in s:
    anchor = "import androidx.compose.material3.Text\n"
    if anchor not in s:
        raise SystemExit("HomeScreen Material 3 import anchor not found")
    s = s.replace(anchor, anchor + "import androidx.compose.material3.ExperimentalMaterial3Api\n" + pull_import + "\n", 1)
if "import androidx.compose.material3.ExperimentalMaterial3Api" not in s:
    raise SystemExit("ExperimentalMaterial3Api import verification failed")
if "@OptIn(ExperimentalMaterial3Api::class)\n@Composable\nfun HomeScreen(" not in s:
    anchor = "@Composable\nfun HomeScreen("
    if anchor not in s:
        raise SystemExit("HomeScreen composable annotation anchor not found")
    s = s.replace(anchor, "@OptIn(ExperimentalMaterial3Api::class)\n" + anchor, 1)
state_line = "    val isLoadingMore by feedViewModel.isLoadingMore.collectAsStateWithLifecycle()\n"
if "val isRefreshing by feedViewModel.isRefreshing.collectAsStateWithLifecycle()" not in s:
    if state_line not in s:
        raise SystemExit("HomeScreen refresh-state anchor not found")
    s = s.replace(
        state_line,
        state_line + "    val isRefreshing by feedViewModel.isRefreshing.collectAsStateWithLifecycle()\n",
        1,
    )
old = """        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding),
            contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(2.dp)
        ) {"""
new = """        PullToRefreshBox(
            isRefreshing = isRefreshing,
            onRefresh = feedViewModel::refreshFeed,
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding),
            contentAlignment = Alignment.TopCenter
        ) {
            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(2.dp)
            ) {"""
if "PullToRefreshBox(" not in s:
    if old not in s:
        raise SystemExit("HomeScreen LazyColumn wrapper anchor not found")
    s = s.replace(old, new, 1)
    old_end = """            }
        }
    }

    if (showComposerDialog) {"""
    new_end = """            }
        }
        }
    }

    if (showComposerDialog) {"""
    if old_end not in s:
        raise SystemExit("HomeScreen LazyColumn closing anchor not found")
    s = s.replace(old_end, new_end, 1)

if "PullToRefreshBox(" not in s or "onRefresh = feedViewModel::refreshFeed" not in s:
    raise SystemExit("Pull-to-refresh UI verification failed")
if s.count("LazyColumn(") != 1:
    raise SystemExit("Unexpected HomeScreen list structure; refusing unsafe rewrite")
home.write_text(s, encoding="utf-8")

print("Verified Home Feed pull-to-refresh UI, server refresh, refresh indicator, and pagination reset.")
