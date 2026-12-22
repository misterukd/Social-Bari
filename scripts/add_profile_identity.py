#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/profile/ProfileScreens.kt"
source = screen.read_text(encoding="utf-8")

helper = """private fun stableSocialBariProfileId(userId: String): String {
    val digest = java.security.MessageDigest.getInstance("SHA-256")
        .digest(userId.toByteArray(Charsets.UTF_8))
    val token = digest.take(8).joinToString("") { "%02X".format(it) }
    return "SB-$token"
}

"""
if "private fun stableSocialBariProfileId(" not in source:
    anchor = "@Composable\\nprivate fun AboutRow(label: String, value: String) {"
    if source.count(anchor) != 1:
        raise SystemExit("Profile ID insertion anchor missing or ambiguous")
    source = source.replace(anchor, helper + anchor, 1)

old = 'AboutRow("Username", "@${profile.username}")'
new = old + '\n                            AboutRow("Profile ID", stableSocialBariProfileId(profile.userId))'
if 'AboutRow("Profile ID", stableSocialBariProfileId(profile.userId))' not in source:
    if source.count(old) != 1:
        raise SystemExit("Username AboutRow anchor missing or ambiguous")
    source = source.replace(old, new, 1)

if source.count("private fun stableSocialBariProfileId(") != 1:
    raise SystemExit("Profile ID helper validation failed")
if 'AboutRow("Profile ID", stableSocialBariProfileId(profile.userId))' not in source:
    raise SystemExit("Profile ID UI validation failed")
screen.write_text(source, encoding="utf-8")
print("Stable, deterministic Social-Bari Profile ID added to About section.")
