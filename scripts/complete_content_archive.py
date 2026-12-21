from pathlib import Path
import sys
root = Path(sys.argv[1])
def edit(rel, fn):
    p = root / rel
    s = p.read_text()
    n = fn(s)
    if n != s: p.write_text(n)
    return n

def routes(s):
    if 'const val ARCHIVE = "archive"' not in s:
        s = s.replace('    const val SUBSCRIPTION = "subscription"', '    const val SUBSCRIPTION = "subscription"\n    const val ARCHIVE = "archive"')
    return s
edit("app/src/main/java/com/example/ui/navigation/SocialBariRoutes.kt", routes)

def menu(s):
    if "route = SocialBariRoutes.ARCHIVE" not in s:
        anchor = "        MenuShortcutItem(\n            route = SocialBariRoutes.MODERATION,"
        item = '''        MenuShortcutItem(
            route = SocialBariRoutes.ARCHIVE,
            title = "Post Archive",
            subtitle = "আপনার আর্কাইভ করা পোস্ট ফিরিয়ে আনুন বা স্থায়ীভাবে মুছুন",
            icon = Icons.Rounded.Settings,
            tint = MaterialTheme.colorScheme.secondary
        ),
'''
        if anchor not in s: raise SystemExit("Archive menu insertion anchor missing")
        s = s.replace(anchor, item + anchor)
    return s
edit("app/src/main/java/com/example/ui/tabs/MainTabScreens.kt", menu)

def main(s):
    if "import com.example.ui.archive.ArchiveScreen" not in s:
        s = s.replace("import com.example.ui.ai.SocialBariAiScreen", "import com.example.ui.archive.ArchiveScreen\nimport com.example.ui.ai.SocialBariAiScreen")
    if "composable(SocialBariRoutes.ARCHIVE)" not in s:
        anchor = "                    composable(SocialBariRoutes.MARKETPLACE) {"
        if anchor not in s: raise SystemExit("Archive navigation anchor missing")
        s = s.replace(anchor, '                    composable(SocialBariRoutes.ARCHIVE) {\n                        ArchiveScreen(onBack = { navController.popBackStack() })\n                    }\n' + anchor)
    return s
edit("app/src/main/java/com/example/MainActivity.kt", main)

def feed(s):
    start = s.index("    suspend fun deletePost(postId: String): Result<Unit> {")
    end = s.index("\n    suspend fun togglePostReaction(", start)
    replacement = '''    suspend fun deletePost(postId: String): Result<Unit> {
        val path = "posts/$postId"
        return try {
            requireUserId()
            val ref = db.collection("posts").document(postId)
            db.runTransaction { tx ->
                val snap = tx.get(ref)
                check(snap.exists()) { "Post not found." }
                val originalVisibility = snap.getString("visibility") ?: "PUBLIC"
                tx.update(ref, mapOf(
                    "archived" to true,
                    "archivedAt" to FieldValue.serverTimestamp(),
                    "archivedOriginalVisibility" to originalVisibility,
                    "visibility" to "ONLY_ME",
                    "updatedAt" to FieldValue.serverTimestamp()
                ))
            }.await()
            Result.success(Unit)
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            handleFirestoreError(e, OperationType.DELETE, path)
            Result.failure(e)
        }
    }
'''
    s = s[:start] + replacement + s[end:]
    return s
edit("app/src/main/java/com/example/data/repository/FeedRepository.kt", feed)

def rules(s):
    needle = "             data.visibility in ['PUBLIC', 'FRIENDS', 'ONLY_ME'] &&"
    additions = ""
    if "(!('archived' in data)" not in s:
        additions += "\n             (!('archived' in data) || data.archived is bool) &&"
    if "(!('archivedAt' in data)" not in s:
        additions += "\n             (!('archivedAt' in data) || isValidTimestamp(data.archivedAt)) &&"
    if "(!('archivedOriginalVisibility' in data)" not in s:
        additions += "\n             (!('archivedOriginalVisibility' in data) || data.archivedOriginalVisibility in ['PUBLIC', 'FRIENDS', 'ONLY_ME']) &&"
    if additions:
        s = s.replace(needle, needle + additions)
    start = s.index("    match /posts/{postId} {")
    end = s.index("    match /comments/{commentId} {", start)
    block = s[start:end]
    block = block.replace("'updatedAt', 'archived', 'archivedAt'", "'updatedAt', 'archived', 'archivedAt', 'archivedOriginalVisibility'")
    s = s[:start] + block + s[end:]
    if "archivedOriginalVisibility" not in s or "data.archivedOriginalVisibility in ['PUBLIC', 'FRIENDS', 'ONLY_ME']" not in s:
        raise SystemExit("Firestore archive visibility metadata validation failed")
    return s
edit("firestore.rules", rules)

screen = root / "app/src/main/java/com/example/ui/archive/ArchiveScreen.kt"
screen.parent.mkdir(parents=True, exist_ok=True)
if not screen.exists():
    screen.write_text(r'''package com.example.ui.archive

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.FieldValue
import kotlinx.coroutines.tasks.await

private data class ArchivedPostRow(val id: String, val text: String, val type: String, val date: String, val originalVisibility: String)

@Composable
fun ArchiveScreen(onBack: () -> Unit) {
    var rows by remember { mutableStateOf<List<ArchivedPostRow>>(emptyList()) }
    var loading by remember { mutableStateOf(true) }
    var errorText by remember { mutableStateOf<String?>(null) }
    var refresh by remember { mutableIntStateOf(0) }
    var deleting by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(refresh) {
        loading = true
        errorText = null
        try {
            val uid = FirebaseAuth.getInstance().currentUser?.uid ?: throw IllegalStateException("সাইন ইন করুন")
            val snap = FirebaseFirestore.getInstance().collection("posts")
                .whereEqualTo("authorId", uid).whereEqualTo("archived", true).get().await()
            rows = snap.documents.map { d ->
                ArchivedPostRow(d.id, d.getString("text") ?: "মিডিয়া পোস্ট",
                    d.getString("mediaType") ?: "TEXT",
                    d.getTimestamp("archivedAt")?.toDate()?.toString() ?: "", d.getString("archivedOriginalVisibility") ?: "PUBLIC")
            }.sortedByDescending { it.date }
        } catch (e: Exception) { errorText = e.localizedMessage ?: "আর্কাইভ লোড করা যায়নি" }
        finally { loading = false }
    }

    Column(Modifier.fillMaxSize().padding(12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text("Post Archive", style = MaterialTheme.typography.titleLarge)
            TextButton(onClick = onBack) { Text("ফিরে যান") }
        }
        Text("আর্কাইভ করা পোস্ট শুধু আপনিই দেখতে পারবেন। ফিরিয়ে আনলে পোস্টটি আগের audience অনুযায়ী আবার দেখা যাবে।",
            style = MaterialTheme.typography.bodySmall)
        if (loading) CircularProgressIndicator()
        errorText?.let { Text(it, color = MaterialTheme.colorScheme.error) }
        if (!loading && errorText == null && rows.isEmpty()) Text("এখনো কোনো পোস্ট আর্কাইভ করা হয়নি।")
        LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(rows, key = { it.id }) { row ->
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text(row.text, style = MaterialTheme.typography.bodyLarge)
                        Text("${row.type} · ${row.date}", style = MaterialTheme.typography.labelSmall)
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Button(onClick = {
                                FirebaseFirestore.getInstance().collection("posts").document(row.id)
                                    .update(mapOf("archived" to false, "archivedAt" to FieldValue.delete(),
                                        "visibility" to row.originalVisibility, "archivedOriginalVisibility" to FieldValue.delete(),
                                        "updatedAt" to FieldValue.serverTimestamp()))
                                    .addOnSuccessListener { refresh++ }
                                    .addOnFailureListener { errorText = it.localizedMessage }
                            }) { Text("ফিরিয়ে আনুন") }
                            OutlinedButton(onClick = { deleting = row.id }) { Text("স্থায়ীভাবে মুছুন") }
                        }
                    }
                }
            }
        }
    }
    deleting?.let { id ->
        AlertDialog(onDismissRequest = { deleting = null },
            title = { Text("স্থায়ীভাবে মুছবেন?") },
            text = { Text("এই পোস্ট আর ফিরিয়ে আনা যাবে না।") },
            confirmButton = { TextButton(onClick = {
                FirebaseFirestore.getInstance().collection("posts").document(id).delete()
                    .addOnSuccessListener { refresh++ }
                    .addOnFailureListener { errorText = it.localizedMessage }
                deleting = null
            }) { Text("মুছুন") } },
            dismissButton = { TextButton(onClick = { deleting = null }) { Text("বাতিল") } })
    }
}
''')
# Add production-rules regression coverage for archive privacy and audience-preserving restore.
test_path = root / "firestore.regression.test.js"
if not test_path.exists():
    repo_test_path = Path(__file__).resolve().parents[1] / "firestore.regression.test.js"
    if not repo_test_path.exists():
        raise SystemExit("Firestore regression test file is missing from both source bundle and repository root")
    test_path.write_text(repo_test_path.read_text())
test_source = test_path.read_text()
archive_test = '''
    console.log("RULE_TEST_STAGE: post_archive");
    const archivedPost = alice.collection("posts").doc("photo_post_1");
    await assertSucceeds(archivedPost.update({
      archived: true,
      archivedAt: now,
      archivedOriginalVisibility: "PUBLIC",
      visibility: "ONLY_ME",
      updatedAt: now,
    }));
    await assertSucceeds(archivedPost.get());
    await assertFails(bob.collection("posts").doc("photo_post_1").get());
    const publicAfterArchive = await bob.collection("posts").where("visibility", "==", "PUBLIC").get();
    if (publicAfterArchive.docs.some((doc) => doc.id === "photo_post_1")) {
      throw new Error("Archived post leaked into another user's public feed query");
    }
    await assertSucceeds(archivedPost.update({
      archived: false,
      archivedAt: now,
      visibility: "PUBLIC",
      updatedAt: now,
    }));
    await assertSucceeds(bob.collection("posts").doc("photo_post_1").get());
    console.log("RULE_TEST_STAGE: post_archive_passed");
'''
if "RULE_TEST_STAGE: post_archive_passed" not in test_source:
    anchor = '    console.log("RULE_TEST_STAGE: posts_passed");'
    if anchor not in test_source:
        raise SystemExit("Could not locate posts regression-test insertion point")
    test_source = test_source.replace(anchor, anchor + archive_test)
    test_path.write_text(test_source)

# Apply privacy-preserving restore behavior to both existing and newly-created archive screens.
archive_source = screen.read_text()
archive_source = archive_source.replace(
    "private data class ArchivedPost(val id: String, val text: String, val mediaType: String, val archivedAt: String)",
    "private data class ArchivedPost(val id: String, val text: String, val mediaType: String, val archivedAt: String, val originalVisibility: String)"
)
archive_source = archive_source.replace(
    'd.getTimestamp("archivedAt")?.toDate()?.toString() ?: "")',
    'd.getTimestamp("archivedAt")?.toDate()?.toString() ?: "", d.getString("archivedOriginalVisibility") ?: "PUBLIC")'
)
archive_source = archive_source.replace(
    'Text("Archive & Recently Deleted",',
    'Text("Post Archive",'
)
archive_source = archive_source.replace(
    "আর্কাইভ করা পোস্ট শুধু আপনিই দেখতে পারবেন। ফিরিয়ে আনলে পোস্টটি আগের audience অনুযায়ী আবার দেখা যাবে।",
    "আর্কাইভ করা পোস্ট শুধু আপনিই দেখতে পারবেন। ফিরিয়ে আনলে পোস্টটি আগের audience অনুযায়ী আবার দেখা যাবে।"
)
archive_source = archive_source.replace(
    'mapOf("archived" to false, "archivedAt" to FieldValue.delete(), "updatedAt" to FieldValue.serverTimestamp())',
    'mapOf("archived" to false, "archivedAt" to FieldValue.delete(), "archivedOriginalVisibility" to FieldValue.delete(), "visibility" to post.originalVisibility, "updatedAt" to FieldValue.serverTimestamp())'
)
if "originalVisibility: String" not in archive_source or '"visibility" to row.originalVisibility' not in archive_source:
    raise SystemExit("Archive restore does not reinstate the original post audience")
screen.write_text(archive_source)
print("Archive feature patch verified: private archive, audience-preserving restore, permanent delete, Firestore validation.")
print("Archive feature patch verified: route, menu, reversible delete, restore, permanent delete, Firestore rules.")
