from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "app/src/main/java/com/example/ui/components/VideoPlayerBox.kt"
s = p.read_text(encoding="utf-8")
original = s

if "var isPlaying by remember(videoUrl)" not in s:
    anchor = "    var muted by remember { mutableStateOf(false) }"
    if anchor not in s:
        raise SystemExit("VideoPlayerBox muted-state anchor missing")
    s = s.replace(anchor, anchor + "\n    var isPlaying by remember(videoUrl) { mutableStateOf(false) }", 1)

if "override fun onIsPlayingChanged(isPlayingNow: Boolean)" not in s:
    anchor = "    LaunchedEffect(autoPlay) {"
    listener = """    DisposableEffect(exoPlayer) {
        val listener = object : Player.Listener {
            override fun onIsPlayingChanged(isPlayingNow: Boolean) {
                isPlaying = isPlayingNow
            }
        }
        exoPlayer.addListener(listener)
        isPlaying = exoPlayer.isPlaying
        onDispose { exoPlayer.removeListener(listener) }
    }

"""
    if anchor not in s:
        raise SystemExit("VideoPlayerBox player-effect anchor missing")
    s = s.replace(anchor, listener + anchor, 1)

s = s.replace("                    player = exoPlayer\n                    useController = showControls",
              "                    player = exoPlayer\n                    keepScreenOn = exoPlayer.isPlaying\n                    useController = showControls", 1)
s = s.replace("                view.player = exoPlayer\n                view.useController = showControls",
              "                view.player = exoPlayer\n                view.keepScreenOn = isPlaying\n                view.useController = showControls", 1)

if "keepScreenOn = isPlaying" not in s or "override fun onIsPlayingChanged(isPlayingNow: Boolean)" not in s:
    raise SystemExit("Video keep-screen-on patch verification failed")
if s == original:
    print("Video keep-screen-on patch already present.")
else:
    p.write_text(s, encoding="utf-8")
    print("Verified: video PlayerView keeps the display awake only during active playback.")
