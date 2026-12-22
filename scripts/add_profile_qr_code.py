#!/usr/bin/env python3
from pathlib import Path
import sys
root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/profile/ProfileScreens.kt"
gradle = root / "app/build.gradle.kts"
s = screen.read_text(encoding="utf-8")
dependency = '  implementation("com.google.zxing:core:3.5.3")'
g = gradle.read_text(encoding="utf-8")
if dependency not in g:
    anchor = '  implementation(libs.coil.compose)'
    if anchor not in g: raise SystemExit("QR dependency insertion anchor missing")
    gradle.write_text(g.replace(anchor, anchor + "\n" + dependency, 1), encoding="utf-8")
imports = [
    "import androidx.compose.material.icons.rounded.QrCode2",
    "import androidx.compose.material3.AlertDialog",
    "import androidx.compose.material3.TextButton",
    "import androidx.compose.foundation.Image",
    "import androidx.compose.ui.graphics.asImageBitmap",
    "import com.google.zxing.BarcodeFormat",
    "import com.google.zxing.EncodeHintType",
    "import com.google.zxing.qrcode.QRCodeWriter",
]
for imp in imports:
    if imp not in s: s = s.replace("package com.example.ui.profile\n", "package com.example.ui.profile\n\n" + imp, 1)
if "var showProfileQr by remember" not in s:
    anchor = '    var commentsPost by remember { mutableStateOf<SocialPost?>(null) }\n'
    if anchor not in s: raise SystemExit("QR state insertion anchor missing")
    s = s.replace(anchor, anchor + '    var showProfileQr by remember { mutableStateOf(false) }\n', 1)
if 'modifier = Modifier.testTag("profile_qr_button")' not in s:
    anchor = '''                    IconButton(
                        onClick = onOpenSettings,
                        modifier = Modifier.testTag("profile_settings_button")
                    ) {'''
    insert = '''                    IconButton(
                        onClick = { showProfileQr = true },
                        modifier = Modifier.testTag("profile_qr_button")
                    ) {
                        Icon(Icons.Rounded.QrCode2, contentDescription = "Show profile QR code")
                    }
                    IconButton(
                        onClick = onOpenSettings,
                        modifier = Modifier.testTag("profile_settings_button")
                    ) {'''
    if anchor not in s: raise SystemExit("QR toolbar insertion anchor missing")
    s = s.replace(anchor, insert, 1)
if 'if (showProfileQr) {' not in s:
    anchor = '''    if (commentsPost != null) {
        val target = commentsPost!!'''
    dialog = '''    if (showProfileQr) {
        val qrBitmap = remember(profile.userId, profile.username, profile.fullName) {
            runCatching {
                val payload = "SOCIAL-BARI PROFILE\\\\nName: \${profile.fullName}\\\\nUsername: @\${profile.username}\\\\nProfile ID: \${stableSocialBariProfileId(profile.userId)}"
                val matrix = QRCodeWriter().encode(payload, BarcodeFormat.QR_CODE, 640, 640, mapOf(EncodeHintType.MARGIN to 2))
                android.graphics.Bitmap.createBitmap(matrix.width, matrix.height, android.graphics.Bitmap.Config.ARGB_8888).also { bitmap ->
                    for (y in 0 until matrix.height) for (x in 0 until matrix.width) {
                        bitmap.setPixel(x, y, if (matrix[x, y]) android.graphics.Color.BLACK else android.graphics.Color.WHITE)
                    }
                }
            }.getOrNull()
        }
        AlertDialog(
            onDismissRequest = { showProfileQr = false },
            title = { Text("Social-Bari profile QR") },
            text = {
                Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    if (qrBitmap != null) Image(bitmap = qrBitmap.asImageBitmap(), contentDescription = "QR code for \${profile.fullName}", modifier = Modifier.size(240.dp))
                    else Text("QR code could not be generated.")
                    Text("@\${profile.username}", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    Text("Scan to read this Social-Bari profile identity.", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
            },
            confirmButton = {
                TextButton(onClick = {
                    val text = "Social-Bari profile\\\\n\${profile.fullName}\\\\n@\${profile.username}\\\\nProfile ID: \${stableSocialBariProfileId(profile.userId)}"
                    try {
                        context.startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).apply {
                            type = "text/plain"; putExtra(Intent.EXTRA_TEXT, text)
                        }, "Share Social-Bari profile"))
                    } catch (_: Exception) { }
                }) { Text("Share profile") }
            },
            dismissButton = { TextButton(onClick = { showProfileQr = false }) { Text("Close") } }
        )
    }

'''
    if anchor not in s: raise SystemExit("QR dialog insertion anchor missing")
    s = s.replace(anchor, dialog + anchor, 1)
if 'profile_qr_button' not in s or 'QRCodeWriter()' not in s: raise SystemExit("QR feature verification failed")
screen.write_text(s, encoding="utf-8")
print("Added profile identity QR dialog and share action.")
