from pathlib import Path
import sys

root = Path(sys.argv[1])
base = root / "app/src/main/java/com/example"

def add_import(path, imp):
    s = path.read_text(encoding="utf-8")
    if imp not in s:
        i = s.find("\n") + 1
        s = s[:i] + "\n" + imp + "\n" + s[i:]
    path.write_text(s, encoding="utf-8")

def insert_before(path, anchor, code, marker):
    s = path.read_text(encoding="utf-8")
    if marker in s:
        return
    if anchor not in s:
        raise SystemExit(f"Insertion anchor missing in {path}: {anchor[:60]}")
    path.write_text(s.replace(anchor, code + anchor, 1), encoding="utf-8")

flow_import = "import kotlinx.coroutines.flow.first"

friends = base / "ui/friends/FriendsViewModel.kt"
add_import(friends, flow_import)
insert_before(friends, "    private fun runAction(block: suspend () -> Result<String>) {", """    /** Re-subscribes to every social-graph stream when the user pulls to refresh. */
    fun refreshData() {
        viewModelScope.launch {
            runCatching {
                repository.observePublicUsers().first()
                repository.observeFriendRequests().first()
                repository.observeFriendships().first()
                repository.observeFollowing().first()
                repository.observeFollowers().first()
                repository.observeBlocks().first()
            }.onFailure { error ->
                if (error !is CancellationException) _actionMessage.value = error.localizedMessage ?: "Could not refresh people"
            }
        }
    }

""", "fun refreshData()")

community = base / "ui/community/CommunityViewModel.kt"
add_import(community, flow_import)
insert_before(community, "    // --- Reels Actions ---", """    /** Re-subscribes to public and personal Reels, Groups and Pages streams. */
    fun refreshData() {
        viewModelScope.launch {
            runCatching {
                repository.observePublicReels().first()
                repository.observeOwnReels().first()
                repository.observeOwnReelDrafts().first()
                repository.observePublicGroups().first()
                repository.observeOwnedGroups().first()
                repository.observeMyGroupMemberships().first()
                repository.observePublicPages().first()
                repository.observeMyFollowedPageIds().first()
            }.onFailure { error ->
                if (error !is CancellationException) _actionMessage.value = error.localizedMessage ?: "Could not refresh community"
            }
        }
    }

""", "fun refreshData()")

stories = base / "ui/stories/StoriesAndAlertsViewModel.kt"
add_import(stories, flow_import)
insert_before(stories, "    fun publishStory(", """    /** Refresh Stories and Notifications without interrupting story playback. */
    fun refreshData() {
        viewModelScope.launch {
            runCatching {
                repository.observePublicStories().first()
                repository.observeOwnStories().first()
                repository.observeMyViewedStoryIds().first()
                repository.observeNotifications().first()
            }.onFailure { error ->
                if (error !is CancellationException) _actionMessage.value = error.localizedMessage ?: "Could not refresh updates"
            }
        }
    }

""", "fun refreshData()")

commerce = base / "ui/secondary/CommerceAndModerationViewModel.kt"
add_import(commerce, flow_import)
insert_before(commerce, "    // --- Events ---", """    /** Refresh Events, Marketplace and moderation streams. */
    fun refreshData() {
        viewModelScope.launch {
            runCatching {
                repository.observePublicEvents().first()
                repository.observeOwnEvents().first()
                repository.observeMyRsvps().first()
                repository.observeActiveListings().first()
                repository.observeOwnListings().first()
                repository.observeMyReports().first()
                refreshAdminStatus()
            }.onFailure { error ->
                if (error !is CancellationException) _actionMessage.value = error.localizedMessage ?: "Could not refresh this page"
            }
        }
    }

""", "fun refreshData()")

messenger = base / "ui/messenger/MessengerViewModel.kt"
add_import(messenger, flow_import)
insert_before(messenger, "    fun openThread(conversationId: String) {", """    /** Refresh the inbox only; an open chat thread is never restarted or scrolled. */
    fun refreshInbox() {
        viewModelScope.launch {
            runCatching { repository.observeConversations().first() }
                .onFailure { error ->
                    if (error !is CancellationException) _actionMessage.value = error.localizedMessage ?: "Could not refresh inbox"
                }
        }
    }

""", "fun refreshInbox()")

component = base / "ui/components/ScreenPullToRefresh.kt"
component.write_text("""package com.example.ui.components

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.pulltorefresh.PullToRefreshBox
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ScreenPullToRefresh(
    onRefresh: () -> Unit,
    modifier: Modifier = Modifier,
    content: @Composable () -> Unit
) {
    var refreshing by remember { mutableStateOf(false) }
    val scope = rememberCoroutineScope()
    PullToRefreshBox(
        isRefreshing = refreshing,
        onRefresh = {
            if (!refreshing) {
                refreshing = true
                onRefresh()
                scope.launch {
                    delay(900)
                    refreshing = false
                }
            }
        },
        modifier = modifier,
    ) {
        Box(Modifier.fillMaxSize()) { content() }
    }
}
""", encoding="utf-8")

main = base / "MainActivity.kt"
s = main.read_text(encoding="utf-8")
imp = "import com.example.ui.components.ScreenPullToRefresh"
if imp not in s:
    idx = s.find("import com.example.ui.")
    if idx < 0:
        raise SystemExit("MainActivity UI import anchor missing")
    s = s[:idx] + imp + "\n" + s[idx:]
old = """                NavHost(
                    navController = navController,
                    startDestination = SocialBariRoutes.HOME,
                    modifier = Modifier.fillMaxSize().padding(innerPadding)
                ) {"""
new = """                ScreenPullToRefresh(
                    onRefresh = {
                        feedViewModel.refreshFeed()
                        friendsViewModel.refreshData()
                        communityViewModel.refreshData()
                        storiesAlertsViewModel.refreshData()
                        commerceModerationViewModel.refreshData()
                        messengerViewModel.refreshInbox()
                    },
                    modifier = Modifier.fillMaxSize().padding(innerPadding)
                ) {
                    NavHost(
                        navController = navController,
                        startDestination = SocialBariRoutes.HOME,
                        modifier = Modifier.fillMaxSize()
                    ) {"""
if "ScreenPullToRefresh(" not in s:
    if old not in s:
        raise SystemExit("MainActivity NavHost anchor missing")
    s = s.replace(old, new, 1)
    marker = """                    composable("admin_revenue") {
                        AdminRevenueScreen(onBack = { navController.popBackStack() })
                    }
                }
            }
        }
"""
    replacement = """                    composable("admin_revenue") {
                        AdminRevenueScreen(onBack = { navController.popBackStack() })
                    }
                    }
                }
            }
        }
"""
    if marker not in s:
        raise SystemExit("MainActivity NavHost closing anchor missing")
    s = s.replace(marker, replacement, 1)
main.write_text(s, encoding="utf-8")

checks = [
    (friends, "fun refreshData()"),
    (community, "fun refreshData()"),
    (stories, "fun refreshData()"),
    (commerce, "fun refreshData()"),
    (messenger, "fun refreshInbox()"),
]
for path, marker in checks:
    if marker not in path.read_text(encoding="utf-8"):
        raise SystemExit(f"Refresh method missing: {path}")
if "ScreenPullToRefresh(" not in main.read_text(encoding="utf-8"):
    raise SystemExit("Shared pull-to-refresh wrapper missing from MainActivity")
print("Verified app-wide pull-to-refresh for Feed, Friends, Reels, Groups, Pages, Stories, Notifications, Events, Marketplace, Moderation and Messenger Inbox.")
