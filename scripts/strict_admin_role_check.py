from pathlib import Path
import sys
p=Path(sys.argv[1])/"app/src/main/java/com/example/data/repository/EventsMarketplaceModerationRepository.kt"
s=p.read_text()
old="""    suspend fun checkIsTrustedAdmin(): Boolean {
        val user = auth.currentUser ?: return false
        if (user.isEmailVerified && user.email.equals("mister.ukd@gmail.com", ignoreCase = true)) {
            return true
        }
        return try {
            db.collection("admins").document(user.uid).get().await().exists()
        } catch (_: Exception) {
            false
        }
    }"""
new="""    suspend fun checkIsTrustedAdmin(): Boolean {
        val user = auth.currentUser ?: return false
        if (user.uid == "gQ2eobETkpPdnNtP0UU18XBMag43") return true
        return try {
            val role = db.collection("admins").document(user.uid).get().await()
            role.exists() &&
                role.getBoolean("active") == true &&
                role.getString("role") in listOf("ADMIN", "MODERATOR")
        } catch (_: Exception) {
            false
        }
    }"""
if old in s: s=s.replace(old,new,1)
elif new not in s: raise SystemExit("Admin validation source anchor missing")
p.write_text(s)
print("Updated trusted admin validation to require the fixed Owner UID or an active approved staff role.")
