from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/example/MainActivity.kt"
routes = root / "app/src/main/java/com/example/ui/navigation/SocialBariRoutes.kt"
strings = root / "app/src/main/res/values/strings.xml"
screen = root / "app/src/main/java/com/example/ui/dashboard/DashboardScreen.kt"

for p in (main, routes, strings):
    if not p.exists():
        raise SystemExit(f"Required Android source file missing: {p}")

screen.parent.mkdir(parents=True, exist_ok=True)
screen.write_text("""package com.example.ui.dashboard

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.getValue
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.google.firebase.firestore.FirebaseFirestore

@Composable
fun DashboardScreen(onSubscribeClick: () -> Unit) {
    var price by remember { mutableStateOf("100") }
    var duration by remember { mutableStateOf("30") }

    LaunchedEffect(Unit) {
        FirebaseFirestore.getInstance()
            .collection("monetization_settings")
            .document("public")
            .get()
            .addOnSuccessListener { doc ->
                price = (doc.getLong("subscriptionPrice") ?: 100L).toString()
                duration = (doc.getLong("durationDays") ?: 30L).toString()
            }
    }

    Column(
        modifier = Modifier.fillMaxSize().padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        Text("Social Bari Dashboard", style = MaterialTheme.typography.headlineSmall)
        Text(
            "আপনার Social Bari অ্যাকাউন্ট, কমিউনিটি এবং সাবস্ক্রিপশন এক জায়গা থেকে দেখুন।",
            style = MaterialTheme.typography.bodyMedium
        )
        Card(
            modifier = Modifier.fillMaxWidth(),
            colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer)
        ) {
            Column(
                modifier = Modifier.padding(18.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                Text("Verified Subscription", style = MaterialTheme.typography.titleLarge)
                Text("৳$price • $duration দিন", style = MaterialTheme.typography.headlineMedium)
                Text("সাবস্ক্রিপশন অনুমোদিত হলে আপনার প্রোফাইলে নীল ব্যাজ সক্রিয় হবে।")
                Button(onClick = onSubscribeClick, modifier = Modifier.fillMaxWidth()) {
                    Text("সাবস্ক্রাইব করুন")
                }
            }
        }
        Text(
            "ড্যাশবোর্ডটি সকল ব্যবহারকারীর জন্য। প্রশাসনিক নিয়ন্ত্রণ ও পেমেন্ট অনুমোদনের ক্ষমতা কেবল অনুমোদিত অ্যাডমিনদের জন্য সংরক্ষিত।",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
    }
}
""", encoding="utf-8")

r = routes.read_text(encoding="utf-8")
if 'const val DASHBOARD = "dashboard"' not in r:
    r = r.replace('    const val HOME = "home"\n', '    const val HOME = "home"\n    const val DASHBOARD = "dashboard"\n', 1)
if 'val topLevelRoutes = setOf(HOME, DASHBOARD,' not in r:
    r = r.replace('val topLevelRoutes = setOf(HOME, FRIENDS, VIDEO, NOTIFICATIONS, MENU)',
                  'val topLevelRoutes = setOf(HOME, DASHBOARD, FRIENDS, VIDEO, NOTIFICATIONS, MENU)')
routes.write_text(r, encoding="utf-8")

m = main.read_text(encoding="utf-8")
if 'import androidx.compose.material.icons.rounded.Dashboard' not in m:
    m = m.replace('import androidx.compose.material.icons.rounded.Home\n',
                  'import androidx.compose.material.icons.rounded.Home\nimport androidx.compose.material.icons.rounded.Dashboard\n', 1)
if 'import androidx.compose.material.icons.outlined.Dashboard' not in m:
    m = m.replace('import androidx.compose.material.icons.outlined.Home\n',
                  'import androidx.compose.material.icons.outlined.Home\nimport androidx.compose.material.icons.outlined.Dashboard\n', 1)
if 'import com.example.ui.dashboard.DashboardScreen' not in m:
    import re
    m, count = re.subn(r'^(package\\s+[^\\n]+\\n)',
                       r'\\1\\nimport com.example.ui.dashboard.DashboardScreen\\n',
                       m, count=1, flags=re.M)
    if count != 1:
        raise SystemExit("Could not insert DashboardScreen import after Kotlin package declaration")

if 'MainNavTab(SocialBariRoutes.DASHBOARD' not in m:
    anchor = '        MainNavTab(SocialBariRoutes.HOME, R.string.nav_home, Icons.Rounded.Home, Icons.Outlined.Home),'
    if anchor not in m: raise SystemExit("Home navigation tab anchor not found")
    m = m.replace(anchor, anchor + '\n        MainNavTab(SocialBariRoutes.DASHBOARD, R.string.nav_dashboard, Icons.Rounded.Dashboard, Icons.Outlined.Dashboard),', 1)
if 'composable(SocialBariRoutes.DASHBOARD)' not in m:
    anchor = '                    composable(SocialBariRoutes.HOME) {'
    if anchor not in m: raise SystemExit("Home destination anchor not found")
    m = m.replace(anchor, '                    composable(SocialBariRoutes.DASHBOARD) {\n                        DashboardScreen(onSubscribeClick = { navController.navigate(SocialBariRoutes.SUBSCRIPTION) })\n                    }\n' + anchor, 1)
main.write_text(m, encoding="utf-8")

x = strings.read_text(encoding="utf-8")
if 'name="nav_dashboard"' not in x:
    anchor = '    <string name="nav_home">Home</string>'
    if anchor not in x: raise SystemExit("nav_home string anchor not found")
    x = x.replace(anchor, anchor + '\n    <string name="nav_dashboard">Dashboard</string>', 1)
strings.write_text(x, encoding="utf-8")

# Fail the build if any essential dashboard integration point is missing.
checks = [
    ('const val DASHBOARD = "dashboard"', routes.read_text(encoding="utf-8")),
    ('HOME, DASHBOARD, FRIENDS', routes.read_text(encoding="utf-8")),
    ('MainNavTab(SocialBariRoutes.DASHBOARD', main.read_text(encoding="utf-8")),
    ('composable(SocialBariRoutes.DASHBOARD)', main.read_text(encoding="utf-8")),
    ('DashboardScreen(onSubscribeClick', main.read_text(encoding="utf-8")),
    ('name="nav_dashboard"', strings.read_text(encoding="utf-8")),
]
for needle, content in checks:
    if needle not in content: raise SystemExit(f"Dashboard integration verification failed: {needle}")
print("Dashboard tab integrated: visible to every signed-in user; admin privileges remain separate.")
