from pathlib import Path
import sys

root=Path(sys.argv[1])
model=root/"app/src/main/java/com/example/data/model/CommunityAndCommerceModels.kt"
routes=root/"app/src/main/java/com/example/ui/navigation/SocialBariRoutes.kt"
main=root/"app/src/main/java/com/example/MainActivity.kt"

s=model.read_text(encoding="utf-8")
bad='''    val membershipApprovalRequired: Boolean = false,
    val membersCount: Long = 1L
    @ServerTimestamp val createdAt: Timestamp? = null,'''
good='''    val membershipApprovalRequired: Boolean = false,
    val membersCount: Long = 1L,
    @ServerTimestamp val createdAt: Timestamp? = null,'''
if good not in s:
    if bad not in s: raise SystemExit("Group model compile-fix anchor missing")
    model.write_text(s.replace(bad,good,1),encoding="utf-8")

s=routes.read_text(encoding="utf-8")
if 'const val ARCHIVE = "archive"' not in s:
    anchor='    const val EVENTS = "events"\n'
    if anchor not in s: raise SystemExit("Archive route insertion anchor missing")
    routes.write_text(s.replace(anchor,anchor+'    const val ARCHIVE = "archive"\n',1),encoding="utf-8")

s=main.read_text(encoding="utf-8")
if "import com.example.ui.archive.ArchiveScreen" not in s:
    anchor="import com.example.ui.dashboard.DashboardScreen\n"
    if anchor not in s: raise SystemExit("Archive screen import anchor missing")
    s=s.replace(anchor,anchor+"import com.example.ui.archive.ArchiveScreen\n",1)
    main.write_text(s,encoding="utf-8")

if "const val ARCHIVE" not in routes.read_text(encoding="utf-8") or "import com.example.ui.archive.ArchiveScreen" not in main.read_text(encoding="utf-8") or "val membersCount: Long = 1L," not in model.read_text(encoding="utf-8"):
    raise SystemExit("Archive/group compile fix verification failed")
print("Verified Archive route/import and Group model syntax fixes.")
