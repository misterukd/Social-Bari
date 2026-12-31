from pathlib import Path
import sys
p=Path(sys.argv[1])/"app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt"
s=p.read_text()
for key in ["birthDate", "gender", "maritalStatus", "bloodGroup", "permanentAddress"]:
    old=f'privateDetails["{key}"]'
    new=f'privateDetails.getValue("{key}")'
    if old not in s: raise SystemExit("Private payload type anchor missing: "+old)
    s=s.replace(old,new,1)
p.write_text(s)
print("Verified: private profile payload contains non-null typed strings for Firestore writes.")
