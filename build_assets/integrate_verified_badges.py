from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
if not root.is_dir():
    raise SystemExit(f"Android source directory not found: {root}")

def matching_delimiter(source, start, opening, closing):
    depth = 0
    quote = None
    escaped = False
    line_comment = False
    block_comment = False
    i = start
    while i < len(source):
        ch = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if line_comment:
            if ch == "\n":
                line_comment = False
            i += 1
            continue
        if block_comment:
            if ch == "*" and nxt == "/":
                block_comment = False
                i += 2
            else:
                i += 1
            continue
        if quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            i += 1
            continue
        if ch == "/" and nxt == "/":
            line_comment = True
            i += 2
            continue
        if ch == "/" and nxt == "*":
            block_comment = True
            i += 2
            continue
        if ch in ('"', "'"):
            quote = ch
            i += 1
            continue
        if ch == opening:
            depth += 1
        elif ch == closing:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError(f"Unmatched {opening} at {start}")

# Add a badge overlay to the shared avatar composable, preserving its existing rendering.
avatar_files = []
for path in root.rglob("*.kt"):
    source = path.read_text()
    match = re.search(r"\bfun\s+UserAvatar\s*\(", source)
    if not match:
        continue
    open_paren = source.find("(", match.start())
    close_paren = matching_delimiter(source, open_paren, "(", ")")
    signature = source[open_paren + 1:close_paren]
    if "userId" not in signature:
        addition = " userId: String? = null" if signature.rstrip().endswith(",") else ", userId: String? = null"
        source = source[:close_paren] + addition + source[close_paren:]
        close_paren += len(addition)
    body_open = source.find("{", close_paren + 1)
    if body_open < 0:
        raise SystemExit(f"UserAvatar must use a block body: {path}")
    body_close = matching_delimiter(source, body_open, "{", "}")
    body = source[body_open + 1:body_close]
    if "VerifiedBadge(" not in body:
        wrapped = (
            "\n        androidx.compose.foundation.layout.Box(\n"
            "            contentAlignment = androidx.compose.ui.Alignment.BottomEnd\n"
            "        ) {"
            + body
            + "\n            if (!userId.isNullOrBlank()) {\n"
            "                com.example.ui.components.VerifiedBadge(userId = userId)\n"
            "            }\n"
            "        }\n    "
        )
        source = source[:body_open + 1] + wrapped + source[body_close:]
    path.write_text(source)
    avatar_files.append(path)

if len(avatar_files) != 1:
    raise SystemExit(f"Expected exactly one shared UserAvatar composable; found {len(avatar_files)}")

# Pass the correct author UID into shared avatars wherever the model exposes one.
property_to_id = {
    "fullName": "userId",
    "displayName": "userId",
    "authorName": "authorId",
    "senderName": "senderId",
    "creatorName": "creatorId",
    "ownerName": "ownerId",
}
counts = {"profile": 0, "home": 0, "messenger": 0, "other": 0}
patched = 0

for path in root.rglob("*.kt"):
    source = path.read_text()
    if path in avatar_files:
        # The declaration is not a call site.
        declaration = re.search(r"\bfun\s+UserAvatar\s*\(", source)
        decl_open = source.find("(", declaration.start())
        decl_close = matching_delimiter(source, decl_open, "(", ")")
        scan_from = decl_close + 1
    else:
        scan_from = 0

    cursor = scan_from
    edits = []
    while True:
        call = source.find("UserAvatar(", cursor)
        if call < 0:
            break
        open_paren = call + len("UserAvatar")
        try:
            close_paren = matching_delimiter(source, open_paren, "(", ")")
        except ValueError:
            raise SystemExit(f"Could not parse UserAvatar call in {path}")
        args = source[open_paren + 1:close_paren]
        if "userId" not in args:
            match = re.search(r"\bfullName\s*=\s*([A-Za-z_]\w*)\.(fullName|displayName|authorName|senderName|creatorName|ownerName)\b", args)
            if match:
                variable, prop = match.groups()
                id_prop = property_to_id[prop]
                insertion = f"userId = {variable}.{id_prop}"
                prefix = " " if args.rstrip().endswith(",") else ", "
                edits.append((close_paren, prefix + insertion))
                patched += 1
                rel = path.as_posix()
                if "/ui/profile/" in rel:
                    counts["profile"] += 1
                elif "/ui/home/" in rel:
                    counts["home"] += 1
                elif "/ui/messenger/" in rel:
                    counts["messenger"] += 1
                else:
                    counts["other"] += 1
        cursor = close_paren + 1

    for position, addition in reversed(edits):
        source = source[:position] + addition + source[position:]
    if edits:
        path.write_text(source)

if patched == 0:
    raise SystemExit("No UserAvatar call sites exposed a recognizable author UID; refusing a badge-only build.")
print("Verified Badge avatar integration:", { "shared_component": str(avatar_files[0]), "patched_calls": patched, **counts })
