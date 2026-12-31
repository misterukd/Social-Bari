from pathlib import Path

project = Path("source/socialbari_work")
main = project / "app/src/main/java/com/example/MainActivity.kt"
logo = project / "app/src/main/res/drawable/social_bari_logo.png"

if not main.is_file():
    raise SystemExit(f"MainActivity.kt not found: {main}")
if not logo.is_file():
    raise SystemExit(f"Existing Social Bari logo asset not found: {logo}")

source = main.read_text(encoding="utf-8")

imports = [
    "import androidx.compose.foundation.Image",
    "import androidx.compose.foundation.background",
    "import androidx.compose.foundation.layout.size",
    "import androidx.compose.ui.graphics.Color",
    "import androidx.compose.ui.layout.ContentScale",
    "import androidx.compose.ui.res.painterResource",
]
for statement in imports:
    if statement not in source:
        package_line = source.find("\\n")
        if package_line < 0:
            raise SystemExit("Could not locate Kotlin package declaration")
        source = source[:package_line + 1] + statement + "\\n" + source[package_line + 1:]

old = """        UiState.Loading -> {
            Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator()
            }
        }"""
new = """        UiState.Loading -> {
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .background(Color.White),
                contentAlignment = Alignment.Center
            ) {
                Image(
                    painter = painterResource(id = R.drawable.social_bari_logo),
                    contentDescription = "Social Bari",
                    modifier = Modifier.size(128.dp),
                    contentScale = ContentScale.Fit
                )
            }
        }"""

if source.count(old) != 1:
    raise SystemExit(f"Expected exactly one authenticated profile-loading placeholder; found {source.count(old)}")
source = source.replace(old, new, 1)

# The loading branch no longer uses the spinner.
if source.count("CircularProgressIndicator") == 1:
    source = source.replace("import androidx.compose.material3.CircularProgressIndicator\\n", "")
elif "CircularProgressIndicator" in source:
    raise SystemExit("Unexpected additional CircularProgressIndicator usage; refusing to remove imports blindly")

required = [
    "background(Color.White)",
    "painterResource(id = R.drawable.social_bari_logo)",
    "Modifier.size(128.dp)",
    "contentAlignment = Alignment.Center",
]
missing = [item for item in required if item not in source]
if missing:
    raise SystemExit("Centered logo loading screen verification failed: " + ", ".join(missing))

main.write_text(source, encoding="utf-8")
print("Verified: authenticated profile loading now shows the existing Social Bari logo centered on a pure white screen until profile loading finishes.")
