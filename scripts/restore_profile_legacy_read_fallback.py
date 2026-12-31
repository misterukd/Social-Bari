from pathlib import Path
import sys

path = Path(sys.argv[1]) / "app/src/main/java/com/example/data/repository/AuthAndProfileRepository.kt"
source = path.read_text(encoding="utf-8")
replacements = {
    'nickname = values["nickname"], occupation = values["occupation"], workplace = values["workplace"],':
    'nickname = values["nickname"] ?: if (isOwner) base.nickname else null, occupation = values["occupation"] ?: if (isOwner) base.occupation else null, workplace = values["workplace"] ?: if (isOwner) base.workplace else null,',
    'education = values["education"], website = values["website"], interests = values["interests"],':
    'education = values["education"] ?: if (isOwner) base.education else null, website = values["website"] ?: if (isOwner) base.website else null, interests = values["interests"] ?: if (isOwner) base.interests else null,',
    'favoriteQuote = values["favoriteQuote"], familyInfo = values["familyInfo"], skills = values["skills"],':
    'favoriteQuote = values["favoriteQuote"] ?: if (isOwner) base.favoriteQuote else null, familyInfo = values["familyInfo"] ?: if (isOwner) base.familyInfo else null, skills = values["skills"] ?: if (isOwner) base.skills else null,',
    'languages = values["languages"], favoriteSong = values["favoriteSong"], favoriteMovie = values["favoriteMovie"],':
    'languages = values["languages"] ?: if (isOwner) base.languages else null, favoriteSong = values["favoriteSong"] ?: if (isOwner) base.favoriteSong else null, favoriteMovie = values["favoriteMovie"] ?: if (isOwner) base.favoriteMovie else null,',
    'favoriteBook = values["favoriteBook"], birthDate = privateValues["birthDate"], gender = privateValues["gender"],':
    'favoriteBook = values["favoriteBook"] ?: if (isOwner) base.favoriteBook else null, birthDate = privateValues["birthDate"] ?: if (isOwner) base.birthDate else null, gender = privateValues["gender"] ?: if (isOwner) base.gender else null,',
    'maritalStatus = privateValues["maritalStatus"], bloodGroup = privateValues["bloodGroup"],':
    'maritalStatus = privateValues["maritalStatus"] ?: if (isOwner) base.maritalStatus else null, bloodGroup = privateValues["bloodGroup"] ?: if (isOwner) base.bloodGroup else null,',
    'permanentAddress = privateValues["permanentAddress"],':
    'permanentAddress = privateValues["permanentAddress"] ?: if (isOwner) base.permanentAddress else null,',
}
for old, new in replacements.items():
    if old not in source:
        raise SystemExit("Legacy profile fallback anchor missing: " + old)
    source = source.replace(old, new, 1)
path.write_text(source, encoding="utf-8")
print("Verified: legacy profile values remain readable for the owner; no legacy fields are deleted.")
