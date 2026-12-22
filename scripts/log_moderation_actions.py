from pathlib import Path
import sys
p=Path(sys.argv[1])/"app/src/main/java/com/example/data/repository/EventsMarketplaceModerationRepository.kt"
s=p.read_text()
old="""            db.collection("reports").document(report.id).update(updates).await()

            if (enforceActionOnTarget && newStatus == "REMOVED") {"""
new="""            val auditRef = db.collection("admin_audit_logs").document()
            db.runBatch { batch ->
                batch.update(db.collection("reports").document(report.id), updates)
                if (enforceActionOnTarget && newStatus == "REMOVED") {
                    when (report.targetType) {
                        "POST" -> batch.delete(db.collection("posts").document(report.targetId))
                        "COMMENT" -> batch.delete(db.collection("comments").document(report.targetId))
                        "GROUP" -> batch.delete(db.collection("groups").document(report.targetId))
                        "PAGE" -> batch.delete(db.collection("pages").document(report.targetId))
                        "LISTING" -> batch.update(db.collection("marketplace_listings").document(report.targetId),
                            mapOf("status" to "REMOVED", "updatedAt" to FieldValue.serverTimestamp()))
                        "USER" -> batch.update(db.collection("users").document(report.targetId),
                            mapOf("accountStatus" to "SUSPENDED", "updatedAt" to FieldValue.serverTimestamp()))
                    }
                }
                batch.set(auditRef, mapOf(
                    "actorUid" to requireUserId(),
                    "action" to ("REPORT_" + newStatus.take(40)),
                    "targetUid" to report.targetId,
                    "details" to ("report:" + report.id + ";type:" + report.targetType).take(300),
                    "createdAt" to FieldValue.serverTimestamp()
                ))
            }.await()

            if (false) {"""
if old in s:
    s=s.replace(old,new,1)
    # Remove the now-obsolete duplicated enforcement branch.
    start=s.index("            if (false) {")
    end=s.index("\n            Result.success(Unit)",start)
    s=s[:start]+s[end:]
elif "val auditRef = db.collection(\"admin_audit_logs\").document()" not in s:
    raise SystemExit("Report moderation write anchor missing")
p.write_text(s)
print("Report status changes and target moderation actions now write an audit event in the same Firestore batch.")
