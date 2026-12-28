from pathlib import Path
import re, sys
root=Path(sys.argv[1])
print("=== MESSENGER ICON INSPECTION ===")
for p in sorted((root/"app/src/main/res").rglob("*")):
    if p.is_file() and re.search(r"(messag|messenger|chat|inbox)",p.name,re.I):
        print("RESOURCE:",p.relative_to(root))
for p in sorted((root/"app/src/main").rglob("*.kt")):
    s=p.read_text(errors="ignore")
    hits=[(i+1,line.strip()) for i,line in enumerate(s.splitlines()) if re.search(r"(messenger|chat|message)",line,re.I) and re.search(r"(painterResource|ImageVector|Icons\\.|R\\.drawable|R\\.mipmap|icon|logo)",line,re.I)]
    if hits:
        print("SOURCE:",p.relative_to(root))
        for n,line in hits[:40]: print(f"  {n}: {line[:240]}")
print("=== END MESSENGER ICON INSPECTION ===")
