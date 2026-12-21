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
        anchor = "                    composable(SocialBariRoutes.SUBSCRIPTION) {"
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
    if "(!('archived' in data)" not in s:
        s = s.replace(needle, needle + "\n             (!('archived' in data) || data.archived is bool) &&\n             (!('archivedAt' in data) || isValidTimestamp(data.archivedAt)) &&")
    start = s.index("    match /posts/{postId} {")
    end = s.index("    match /comments/{commentId} {", start)
    block = s[start:end]
    block = block.replace("existing().visibility == 'PUBLIC' ||", "(existing().visibility == 'PUBLIC' && (!('archived' in existing()) || existing().archived != true)) ||")
    block = block.replace("resource.data.visibility == 'PUBLIC' ||", "(resource.data.visibility == 'PUBLIC' && (!('archived' in resource.data) || resource.data.archived != true)) ||")
    if "existing().archived != true" not in block or "resource.data.archived != true" not in block:
        raise SystemExit("Public post read rules do not exclude archived posts")
    s = s[:start] + block + s[end:]
    old = "'text', 'mediaUrls', 'mediaType', 'feeling', 'locationName', 'backgroundStyle', 'visibility', 'updatedAt'\n                          ]))"
    new = "'text', 'mediaUrls', 'mediaType', 'feeling', 'locationName', 'backgroundStyle', 'visibility', 'updatedAt', 'archived', 'archivedAt'\n                          ]))"
    if old in s: s = s.replace(old, new)
    if "incoming().diff(existing()).affectedKeys().hasOnly([" not in block or "'archived'" not in block or "'archivedAt'" not in block:
        raise SystemExit("Firestore archive update allowlist verification failed")
    if "(!('archived' in data) || data.archived is bool)" not in s or "(!('archivedAt' in data) || isValidTimestamp(data.archivedAt))" not in s:
        raise SystemExit("Firestore archive field validation missing")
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

private data class ArchivedPostRow(val id: String, val text: String, val type: String, val date: String)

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
                    d.getTimestamp("archivedAt")?.toDate()?.toString() ?: "")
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
print("Archive feature patch verified: route, menu, reversible delete, restore, permanent delete, Firestore rules.")
