from pathlib import Path
import re, sys

root = Path(sys.argv[1])
app = root / "app"
base = app / "src/main/java/com/example"
repo = base / "data/repository/ReelsGroupsPagesRepository.kt"
vm = base / "ui/community/CommunityViewModel.kt"
ui = base / "ui/community/ReelsScreen.kt"
model = base / "data/model/CommunityAndCommerceModels.kt"
gradle = app / "build.gradle.kts"

# WorkManager is the free, on-device persistent scheduler.
g = gradle.read_text()
if "androidx.work:work-runtime-ktx" not in g:
    m = re.search(r"dependencies\s*\{", g)
    if not m: raise SystemExit("app dependencies block not found")
    g = g[:m.end()] + '\n    implementation("androidx.work:work-runtime-ktx:2.10.1")' + g[m.end():]
gradle.write_text(g)

# Persist scheduling metadata on the private draft.
s = model.read_text()
if "val scheduledAtMillis: Long? = null" not in s:
    a = '    val isDraft: Boolean = false,'
    if a not in s: raise SystemExit("ReelItem draft model anchor missing")
    s = s.replace(a, a + '\n    val scheduledAtMillis: Long? = null,\n    val isScheduled: Boolean = false,', 1)
model.write_text(s)

# Repository writes scheduling metadata only to the owner's private draft.
s = repo.read_text()
if "suspend fun scheduleReelDraft(" not in s:
    a = "    suspend fun deleteReelDraft("
    method = '''    suspend fun scheduleReelDraft(reelId: String, scheduledAtMillis: Long): Result<Unit> {
        return try {
            val uid = requireUserId()
            require(scheduledAtMillis > System.currentTimeMillis()) { "Choose a future publish time." }
            val ref = db.collection("reel_drafts").document(reelId)
            val snap = ref.get().await()
            check(snap.exists() && snap.getString("creatorId") == uid && snap.getBoolean("isDraft") == true) {
                "Draft not found."
            }
            ref.update(mapOf(
                "scheduledAtMillis" to scheduledAtMillis,
                "isScheduled" to true,
                "updatedAt" to FieldValue.serverTimestamp()
            )).await()
            Result.success(Unit)
        } catch (e: CancellationException) { throw e }
        catch (e: Exception) { handleFirestoreError(e, OperationType.UPDATE, "reel_drafts/$reelId"); Result.failure(e) }
    }

'''
    if a not in s: raise SystemExit("deleteReelDraft anchor missing")
    s = s.replace(a, method + a, 1)
repo.write_text(s)

# Persistent WorkManager scheduling is registered only after Firestore confirms the schedule.
s = vm.read_text()
if "fun scheduleReelDraft(" not in s:
    a = "    fun deleteReelDraft("
    method = '''    fun scheduleReelDraft(context: android.content.Context, reelId: String, creatorId: String, scheduledAtMillis: Long) {
        viewModelScope.launch {
            repository.scheduleReelDraft(reelId, scheduledAtMillis).onSuccess {
                ReelPublishScheduler.enqueue(context, reelId, creatorId, scheduledAtMillis)
                _actionMessage.value = "Reel scheduled for automatic publishing"
            }.onFailure { _actionMessage.value = it.localizedMessage ?: "Could not schedule Reel" }
        }
    }

'''
    if a not in s: raise SystemExit("ViewModel deleteReelDraft anchor missing")
    s = s.replace(a, method + a, 1)
vm.write_text(s)

# Worker and scheduler. The worker verifies owner + due time, publishes atomically, then removes the private draft.
worker = base / "ui/community/ReelPublishWorker.kt"
worker.write_text('''package com.example.ui.community

import android.content.Context
import androidx.work.Constraints
import androidx.work.NetworkType
import androidx.work.CoroutineWorker
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import androidx.work.workDataOf
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.firestore.FieldValue
import com.google.firebase.firestore.FirebaseFirestore
import kotlinx.coroutines.tasks.await
import java.util.concurrent.TimeUnit

class ReelPublishWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val draftId = inputData.getString(KEY_DRAFT_ID) ?: return Result.failure()
        val creatorId = inputData.getString(KEY_CREATOR_ID) ?: return Result.failure()
        if (FirebaseAuth.getInstance().currentUser?.uid != creatorId) return Result.retry()
        return try {
            val db = FirebaseFirestore.getInstance()
            val draftRef = db.collection("reel_drafts").document(draftId)
            val snapshot = draftRef.get().await()
            if (!snapshot.exists() || snapshot.getString("creatorId") != creatorId) return Result.success()
            val dueAt = snapshot.getLong("scheduledAtMillis") ?: return Result.failure()
            val remaining = dueAt - System.currentTimeMillis()
            if (remaining > 0L) return Result.retry()
            val payload = snapshot.data?.toMutableMap() ?: return Result.failure()
            if (payload["isDraft"] != true || payload["isScheduled"] != true) return Result.success()
            payload.remove("isDraft")
            payload.remove("isScheduled")
            payload.remove("scheduledAtMillis")
            payload["createdAt"] = FieldValue.serverTimestamp()
            payload["updatedAt"] = FieldValue.serverTimestamp()
            // Deterministic ID prevents duplicate publication if a worker retries after an uncertain commit.
            val publishedRef = db.collection("reels").document(draftId)
            db.runBatch { batch ->
                batch.set(publishedRef, payload)
                batch.delete(draftRef)
            }.await()
            Result.success()
        } catch (e: kotlinx.coroutines.CancellationException) {
            throw e
        } catch (_: Exception) {
            Result.retry()
        }
    }

    companion object {
        const val KEY_DRAFT_ID = "draft_id"
        const val KEY_CREATOR_ID = "creator_id"
    }
}

object ReelPublishScheduler {
    fun enqueue(context: Context, draftId: String, creatorId: String, scheduledAtMillis: Long) {
        val delay = (scheduledAtMillis - System.currentTimeMillis()).coerceAtLeast(0L)
        val request = OneTimeWorkRequestBuilder<ReelPublishWorker>()
            .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
            .setInputData(workDataOf(
                ReelPublishWorker.KEY_DRAFT_ID to draftId,
                ReelPublishWorker.KEY_CREATOR_ID to creatorId
            ))
            .setInitialDelay(delay, TimeUnit.MILLISECONDS)
            .build()
        WorkManager.getInstance(context.applicationContext)
            .enqueueUniqueWork("reel_publish_$draftId", androidx.work.ExistingWorkPolicy.REPLACE, request)
    }
}
''')

# Add date/time selection to the existing draft manager.
s = ui.read_text()
for imp, anchor in [
    ("import android.app.DatePickerDialog", "import android.net.Uri"),
    ("import android.app.TimePickerDialog", "import android.net.Uri"),
    ("import androidx.compose.ui.platform.LocalContext", "import androidx.compose.ui.Modifier")
]:
    if imp not in s:
        if anchor not in s: raise SystemExit("ReelsScreen import anchor missing: " + anchor)
        s = s.replace(anchor, imp + "\n" + anchor, 1)
if "val scheduleContext = LocalContext.current" not in s:
    a = "    val reelsState by communityViewModel.reelsState.collectAsStateWithLifecycle()"
    if a not in s: raise SystemExit("ReelsScreen state anchor missing")
    s = s.replace(a, a + "\n    val scheduleContext = LocalContext.current", 1)

old = '''                            Button(onClick = { communityViewModel.publishReelDraft(draft.id) }) { Text("Publish") }
                            TextButton(onClick = { communityViewModel.deleteReelDraft(draft.id) }) { Text("Delete") }'''
new = '''                            if (draft.isScheduled && draft.scheduledAtMillis != null) {
                                Text(
                                    "Scheduled: " + java.text.SimpleDateFormat(
                                        "MMM d, yyyy h:mm a", java.util.Locale.getDefault()
                                    ).format(java.util.Date(draft.scheduledAtMillis)),
                                    color = MaterialTheme.colorScheme.primary
                                )
                            }
                            Button(onClick = { communityViewModel.publishReelDraft(draft.id) }) { Text("Publish now") }
                            TextButton(onClick = {
                                val now = java.util.Calendar.getInstance()
                                DatePickerDialog(
                                    scheduleContext,
                                    { _, year, month, day ->
                                        val chosen = java.util.Calendar.getInstance().apply {
                                            set(year, month, day, 9, 0, 0)
                                            set(java.util.Calendar.MILLISECOND, 0)
                                        }
                                        TimePickerDialog(
                                            scheduleContext,
                                            { _, hour, minute ->
                                                chosen.set(java.util.Calendar.HOUR_OF_DAY, hour)
                                                chosen.set(java.util.Calendar.MINUTE, minute)
                                                val whenMillis = chosen.timeInMillis
                                                if (whenMillis > System.currentTimeMillis()) {
                                                    communityViewModel.scheduleReelDraft(
                                                        scheduleContext, draft.id, currentProfile.userId, whenMillis
                                                    )
                                                }
                                            },
                                            now.get(java.util.Calendar.HOUR_OF_DAY),
                                            now.get(java.util.Calendar.MINUTE),
                                            true
                                        ).show()
                                    },
                                    now.get(java.util.Calendar.YEAR),
                                    now.get(java.util.Calendar.MONTH),
                                    now.get(java.util.Calendar.DAY_OF_MONTH)
                                ).apply { datePicker.minDate = System.currentTimeMillis() }.show()
                            }) { Text(if (draft.isScheduled) "Reschedule" else "Schedule") }
                            TextButton(onClick = { communityViewModel.deleteReelDraft(draft.id) }) { Text("Delete") }'''
if old in s:
    s = s.replace(old, new, 1)
elif "communityViewModel.scheduleReelDraft(" not in s:
    raise SystemExit("Reel draft action row anchor missing")
ui.write_text(s)

# Add strict owner-only rules for schedule metadata and permit these optional fields.
rules = root / "firestore.rules"
r = rules.read_text()
r = r.replace("'sourceReelId','likesCount'", "'sourceReelId','scheduledAtMillis','isScheduled','likesCount'")
r = r.replace("['caption','hashtags','visibility','updatedAt']", "['caption','hashtags','visibility','scheduledAtMillis','isScheduled','updatedAt']", 1)
# Permit only the owner to set or change scheduling metadata on private drafts.
r = r.replace("['caption','hashtags','visibility','updatedAt'])", "['caption','hashtags','visibility','scheduledAtMillis','isScheduled','updatedAt'])", 1)
reel_start = r.index("function isValidReel(data)")
reel_end = r.index("function isValidEvent", reel_start)
reel_block = r[reel_start:reel_end]
if "(!('scheduledAtMillis' in data) || data.scheduledAtMillis is int)" not in reel_block:
    marker = "(!('isDraft' in data) || data.isDraft is bool) &&"
    if marker not in reel_block: raise SystemExit("isValidReel draft validator anchor missing")
    reel_block = reel_block.replace(
        marker,
        marker + "\\n             (!('scheduledAtMillis' in data) || data.scheduledAtMillis is int) &&\\n             (!('isScheduled' in data) || data.isScheduled is bool)",
        1
    )
    r = r[:reel_start] + reel_block + r[reel_end:]
rules.write_text(r)
print("Reel scheduling integration prepared: WorkManager dependency, persisted schedule, owner draft UI, worker and Firestore validation.")
