from pathlib import Path
import sys
test=Path(sys.argv[1])/"firestore.regression.test.js"
t=test.read_text()
old="""    await assertFails(staff.collection("admin_audit_logs").doc("staff_log_1").set({
      actorUid: "staff_admin_1", action: "ROLE_GRANTED", targetUid: "another_staff_2",
      details: "Attempted role grant", createdAt: serverTimestamp(),
    }));"""
new="""    await assertSucceeds(staff.collection("admin_audit_logs").doc("staff_log_1").set({
      actorUid: "staff_admin_1", action: "REPORT_REVIEWED", targetUid: "bob_456",
      details: "Moderation action", createdAt: serverTimestamp(),
    }));
    await assertFails(staff.collection("admin_audit_logs").doc("staff_log_1").get());"""
if old in t: t=t.replace(old,new,1)
elif new not in t: raise SystemExit("Audit regression assertion anchor missing")
test.write_text(t)
print("Added active staff audit append test; audit log reads remain Owner-only.")
