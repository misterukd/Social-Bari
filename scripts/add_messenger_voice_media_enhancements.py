from pathlib import Path
import sys

root = Path(sys.argv[1])
ui = root / "app/src/main/java/com/example/ui/messenger/MessengerScreens.kt"
s = ui.read_text(encoding="utf-8")

if "ActivityResultContracts.PickMultipleVisualMedia()" not in s:
    anchor = """    val videoPicker = rememberLauncherForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        val conv = activeConv ?: return@rememberLauncherForActivityResult
        if (uri != null) {
            viewModel.sendMediaMessage(conv, currentProfile, uri, isVideo = true, replyTo = replyingTo)
            replyingTo = null
        }
    }
"""
    if s.count(anchor) != 1:
        raise SystemExit("Video picker insertion anchor mismatch")
    s = s.replace(anchor, anchor + """    val multiMediaPicker = rememberLauncherForActivityResult(ActivityResultContracts.PickMultipleVisualMedia()) { uris ->
        val conv = activeConv ?: return@rememberLauncherForActivityResult
        if (uris.isNotEmpty()) {
            val reply = replyingTo
            uris.take(10).forEach { uri ->
                val isVideo = context.contentResolver.getType(uri)?.startsWith("video/") == true
                viewModel.sendMediaMessage(conv, currentProfile, uri, isVideo = isVideo, replyTo = reply)
            }
            replyingTo = null
        }
    }
""", 1)

new_gallery = "multiMediaPicker.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageAndVideo))"
if new_gallery not in s:
    candidates = [line for line in s.splitlines() if "photoPicker.launch" in line and "ImageAndVideo" in line]
    if not candidates:
        raise SystemExit("Gallery picker launch anchor missing")
    target = candidates[-1]
    s = s.replace(target, target.replace("photoPicker.launch", "multiMediaPicker.launch", 1), 1)

start = s.index("private fun VoiceBubblePlayer(audioUrl: String, isMine: Boolean) {")
end = s.index("\n}\n", start) + 3
player = """private fun VoiceBubblePlayer(audioUrl: String, isMine: Boolean) {
    var playing by remember(audioUrl) { mutableStateOf(false) }
    var player by remember(audioUrl) { mutableStateOf<MediaPlayer?>(null) }
    var speed by remember(audioUrl) { mutableStateOf(1f) }
    val foreground = if (isMine) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurface
    val accent = if (isMine) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.primary

    DisposableEffect(audioUrl) {
        onDispose {
            runCatching { player?.release() }
            player = null
        }
    }

    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(7.dp)) {
        IconButton(
            onClick = {
                if (playing) {
                    runCatching { player?.pause() }
                    playing = false
                } else {
                    val existing = player
                    if (existing != null) {
                        runCatching {
                            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) existing.playbackParams = existing.playbackParams.setSpeed(speed)
                            existing.start()
                            playing = true
                        }.onFailure {
                            runCatching { existing.release() }
                            player = null
                            playing = false
                        }
                    } else {
                        val mp = MediaPlayer()
                        player = mp
                        runCatching {
                            mp.setDataSource(audioUrl)
                            mp.setOnPreparedListener { prepared ->
                                runCatching {
                                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) prepared.playbackParams = prepared.playbackParams.setSpeed(speed)
                                    prepared.start()
                                    playing = true
                                }.onFailure {
                                    playing = false
                                    runCatching { prepared.release() }
                                    player = null
                                }
                            }
                            mp.setOnCompletionListener { completed ->
                                playing = false
                                runCatching { completed.seekTo(0) }
                            }
                            mp.setOnErrorListener { failed, _, _ ->
                                playing = false
                                runCatching { failed.release() }
                                player = null
                                true
                            }
                            mp.prepareAsync()
                        }.onFailure {
                            runCatching { mp.release() }
                            player = null
                            playing = false
                        }
                    }
                }
            },
            modifier = Modifier.size(34.dp)
        ) {
            Icon(
                imageVector = if (playing) Icons.Rounded.Pause else Icons.Rounded.PlayArrow,
                contentDescription = if (playing) "Pause voice message" else "Play voice message",
                tint = accent
            )
        }
        Row(
            modifier = Modifier.weight(1f),
            horizontalArrangement = Arrangement.spacedBy(2.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            val bars = listOf(8, 15, 11, 19, 13, 22, 10, 17, 24, 12, 18, 9, 21, 14, 10, 17, 23, 12, 8, 16)
            bars.forEachIndexed { index, barHeight ->
                Box(
                    modifier = Modifier
                        .width(3.dp)
                        .height((barHeight * 0.8f).dp)
                        .background(accent.copy(alpha = if (playing && index < 9) 1f else 0.55f), RoundedCornerShape(3.dp))
                )
            }
        }
        Text(
            text = "${speed}x",
            modifier = Modifier
                .clip(RoundedCornerShape(8.dp))
                .clickable {
                    speed = when (speed) { 1f -> 1.5f; 1.5f -> 2f; else -> 1f }
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                        runCatching { player?.playbackParams = player!!.playbackParams.setSpeed(speed) }
                    }
                }
                .padding(horizontal = 6.dp, vertical = 5.dp),
            style = MaterialTheme.typography.labelSmall,
            color = foreground
        )
    }
}
"""
s = s[:start] + player + s[end:]

import re
package_match = re.search(r"(?m)^package [^\\n]+$", s)
if not package_match:
    raise SystemExit("Messenger package declaration not found")
import_block = [
    "import androidx.compose.foundation.background",
    "import androidx.compose.foundation.clickable",
    "import androidx.compose.foundation.layout.width",
    "import androidx.compose.ui.draw.clip",
    "import androidx.compose.foundation.shape.RoundedCornerShape",
    "import androidx.compose.material.icons.rounded.Pause",
]
missing = [imp for imp in import_block if imp not in s]
if missing:
    insert_at = package_match.end()
    s = s[:insert_at] + "\\n" + "\\n".join(missing) + s[insert_at:]

if "PickMultipleVisualMedia()" not in s or 'text = "${speed}x"' not in s or "prepared.playbackParams.setSpeed(speed)" not in s:
    raise SystemExit("Voice/media enhancement verification failed")
ui.write_text(s, encoding="utf-8")
print("PASS: voice pause/resume, 1x/1.5x/2x playback, waveform UI and multi-select media send.")
