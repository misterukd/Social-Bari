from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
out = Path("profile-source-diagnostic")
out.mkdir(exist_ok=True)
java = root / "app/src/main/java"
targets = set()
for p in java.rglob("*.kt"):
    try:
        s = p.read_text(encoding="utf-8")
    except Exception:
        continue
    rel = p.relative_to(root).as_posix()
    if rel.endswith("/ui/profile/ProfileScreens.kt"):
        targets.add(p)
    if re.search(r"\b(data\s+class|class|interface)\s+UserProfile\b", s):
        targets.add(p)
    if "class AuthAndProfileRepository" in s or "interface AuthAndProfileRepository" in s:
        targets.add(p)
    if "fun updateProfile" in s and ("UserProfile" in s or "profile" in s.lower()):
        targets.add(p)
for p in sorted(targets):
    dest = out / p.relative_to(root)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
    print(f"Collected {p.relative_to(root)}")
if not any(p.name == "ProfileScreens.kt" for p in targets):
    raise SystemExit("ProfileScreens.kt not found in extracted project")
if not any(re.search(r"\b(data\s+class|class)\s+UserProfile\b", p.read_text(encoding="utf-8")) for p in targets):
    raise SystemExit("UserProfile model not found; refusing to guess profile schema")
