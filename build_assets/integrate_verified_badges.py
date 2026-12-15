from pathlib import Path
import sys

root = Path(sys.argv[1])

def patch(path, old, new, label):
    p = root / path
    s = p.read_text()
    if old not in s:
        raise SystemExit(f"Badge integration anchor missing ({label}) in {path}")
    p.write_text(s.replace(old, new, 1))

# Avatar component intentionally remains badge-free. Place the marker beside display names.
patch(
    "com/example/ui/profile/ProfileScreens.kt",
    'title = { Text(profile.fullName, fontWeight = FontWeight.Bold) },',
    '''title = {
                    Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically, horizontalArrangement = androidx.compose.foundation.layout.Arrangement.spacedBy(4.dp)) {
                        Text(profile.fullName, fontWeight = FontWeight.Bold)
                        com.example.ui.components.VerifiedBadge(userId = profile.userId)
                    }
                },''',
    "profile title"
)

patch(
    "com/example/ui/profile/ProfileScreens.kt",
    """                            Text(
                                text = profile.fullName,
                                style = MaterialTheme.typography.headlineSmall,
                                fontWeight = FontWeight.Bold
                            )
                            Surface(
                                shape = RoundedCornerShape(50),
                                color = MaterialTheme.colorScheme.primaryContainer
                            ) {
                                Text(
                                    text = profile.profileVisibility,
                                    style = MaterialTheme.typography.labelSmall,
                                    color = MaterialTheme.colorScheme.onPrimaryContainer,
                                    modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp)
                                )
                            }""",
    """                            Text(
                                text = profile.fullName,
                                style = MaterialTheme.typography.headlineSmall,
                                fontWeight = FontWeight.Bold
                            )
                            com.example.ui.components.VerifiedBadge(userId = profile.userId)""",
    "profile display name badge and hide visibility chip"
)

patch(
    "com/example/ui/home/PostComposerAndCards.kt",
    'Text(post.authorName, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)',
    '''Text(post.authorName, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                        com.example.ui.components.VerifiedBadge(userId = post.authorId)''',
    "post author name"
)
patch(
    "com/example/ui/home/PostComposerAndCards.kt",
    'Text(comment.authorName, style = MaterialTheme.typography.labelMedium, fontWeight = FontWeight.Bold)',
    '''Text(comment.authorName, style = MaterialTheme.typography.labelMedium, fontWeight = FontWeight.Bold)
                com.example.ui.components.VerifiedBadge(userId = comment.authorId)''',
    "comment author name"
)

patch(
    "com/example/ui/messenger/MessengerScreens.kt",
    'Text(threadTitle, maxLines = 1, overflow = TextOverflow.Ellipsis)',
    '''Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            Text(threadTitle, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            if (conv?.type == "DIRECT" && peerId != null) {
                                com.example.ui.components.VerifiedBadge(userId = peerId)
                            }
                        }''',
    "messenger conversation title"
)

print("Verified badges placed beside names in profile, posts, comments and direct Messenger header; avatars remain badge-free.")
