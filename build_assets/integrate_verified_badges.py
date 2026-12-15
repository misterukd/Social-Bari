from pathlib import Path
import sys

root = Path(sys.argv[1])

def replace_once(relative, old, new):
    path = root / relative
    source = path.read_text()
    if old not in source:
        raise SystemExit(f"Badge integration anchor missing in {relative}: {old[:100]!r}")
    path.write_text(source.replace(old, new, 1))

# Verified badges belong beside names, never on profile photos.
replace_once(
    "com/example/ui/components/SocialBariComponents.kt",
    """        androidx.compose.foundation.layout.Box(
            contentAlignment = androidx.compose.ui.Alignment.BottomEnd
        ) {
    val initials = fullName.trim()""",
    """    val initials = fullName.trim()"""
)
replace_once(
    "com/example/ui/components/SocialBariComponents.kt",
    """
            if (!userId.isNullOrBlank()) {
                com.example.ui.components.VerifiedBadge(userId = userId)
            }
        }
    }

@Composable
fun SocialBariTopBar""",
    """
}

@Composable
fun SocialBariTopBar"""
)

replace_once(
    "com/example/ui/profile/ProfileScreens.kt",
    """                                fontWeight = FontWeight.Bold
                            )
                            Surface(
                                shape = RoundedCornerShape(50),""",
    """                                fontWeight = FontWeight.Bold
                            )
                            com.example.ui.components.VerifiedBadge(userId = profile.userId)
                            Surface(
                                shape = RoundedCornerShape(50),"""
)

replace_once(
    "com/example/ui/home/PostComposerAndCards.kt",
    """                        Text(post.authorName, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                        if (!post.feeling.isNullOrBlank()) {""",
    """                        Text(post.authorName, style = MaterialTheme.typography.titleSmall, fontWeight = FontWeight.Bold)
                        com.example.ui.components.VerifiedBadge(userId = post.authorId)
                        if (!post.feeling.isNullOrBlank()) {"""
)
replace_once(
    "com/example/ui/home/PostComposerAndCards.kt",
    """                Text(comment.authorName, style = MaterialTheme.typography.labelMedium, fontWeight = FontWeight.Bold)
            }""",
    """                Text(comment.authorName, style = MaterialTheme.typography.labelMedium, fontWeight = FontWeight.Bold)
                com.example.ui.components.VerifiedBadge(userId = comment.authorId)
            }"""
)

replace_once(
    "com/example/ui/messenger/MessengerScreens.kt",
    """                                                fontWeight = if (hasUnread) FontWeight.ExtraBold else FontWeight.Bold
                                            )
                                            Text(
                                                text = conv.lastMessageText""",
    """                                                fontWeight = if (hasUnread) FontWeight.ExtraBold else FontWeight.Bold
                                            )
                                            if (conv.type == "DIRECT" && peerId != null) {
                                                com.example.ui.components.VerifiedBadge(userId = peerId)
                                            }
                                            Text(
                                                text = conv.lastMessageText"""
)
replace_once(
    "com/example/ui/messenger/MessengerScreens.kt",
    """                        Text(threadTitle, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        if (typingOthers.isNotEmpty()) {""",
    """                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            Text(threadTitle, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            if (conv?.type == "DIRECT" && peerId != null) {
                                com.example.ui.components.VerifiedBadge(userId = peerId)
                            }
                        }
                        if (typingOthers.isNotEmpty()) {"""
)

print("Verified badges are displayed beside names in profile, feed posts, comments and Messenger; avatar overlay removed.")
