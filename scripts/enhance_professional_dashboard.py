from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/example/ui/dashboard/DashboardScreen.kt"
screen.parent.mkdir(parents=True, exist_ok=True)
screen.write_text(r"""package com.example.ui.dashboard

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.Query
import kotlinx.coroutines.tasks.await
import java.util.Date

private data class ProfessionalMetrics(
    val posts: Int = 0,
    val likes: Long = 0,
    val comments: Long = 0,
    val shares: Long = 0,
    val followers: Int = 0,
    val photos: Int = 0,
    val videos: Int = 0
) {
    val engagement: Long get() = likes + comments + shares
}

@Composable
fun DashboardScreen(onSubscribeClick: () -> Unit) {
    var days by remember { mutableStateOf(30) }
    var metrics by remember { mutableStateOf<ProfessionalMetrics?>(null) }
    var loading by remember { mutableStateOf(true) }
    var error by remember { mutableStateOf<String?>(null) }\n    var refresh by remember { mutableStateOf(0) }

    LaunchedEffect(days, refresh) {
        loading = true
        error = null
        try {
            val uid = FirebaseAuth.getInstance().currentUser?.uid
                ?: throw IllegalStateException("সাইন ইন করা অ্যাকাউন্ট পাওয়া যায়নি")
            val db = FirebaseFirestore.getInstance()
            val since = Date(System.currentTimeMillis() - days * 24L * 60L * 60L * 1000L)
            val postDocs = db.collection("posts")
                .whereEqualTo("authorId", uid)
                .whereGreaterThanOrEqualTo("createdAt", since)
                .orderBy("createdAt", Query.Direction.DESCENDING)
                .limit(500).get().await().documents
            val followerDocs = db.collection("follows")
                .whereEqualTo("targetId", uid)
                .limit(5000).get().await().documents

            metrics = ProfessionalMetrics(
                posts = postDocs.size,
                likes = postDocs.sumOf { it.getLong("likesCount") ?: 0L },
                comments = postDocs.sumOf { it.getLong("commentsCount") ?: 0L },
                shares = postDocs.sumOf { it.getLong("sharesCount") ?: 0L },
                followers = followerDocs.size,
                photos = postDocs.count { (it.getString("mediaType") ?: "").uppercase() in listOf("PHOTO", "IMAGE") },
                videos = postDocs.count { (it.getString("mediaType") ?: "").uppercase() in listOf("VIDEO", "REEL") }
            )
        } catch (e: Exception) {
            error = e.localizedMessage ?: "ডেটা লোড করা যায়নি"
        } finally {
            loading = false
        }
    }

    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(horizontal = 12.dp, vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)
    ) {
        item {
            Text("Professional Dashboard", style = MaterialTheme.typography.headlineSmall)
            Text("আপনার কনটেন্ট ও কমিউনিটির পারফরম্যান্স", style = MaterialTheme.typography.bodyMedium)
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                listOf(7, 30, 90).forEach { range ->
                    if (days == range) Button(onClick = { days = range }) {
                        Text("$range দিন")
                    } else OutlinedButton(onClick = { days = range }) {
                        Text("$range দিন")
                    }
                }
            }
        }
        if (loading) {
            item { CircularProgressIndicator() }
        } else if (error != null) {
            item {
                Card(modifier = Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text("ডেটা লোড করা যায়নি", style = MaterialTheme.typography.titleMedium)
                        Text(error ?: "")
                        OutlinedButton(onClick = { refresh++ }) { Text("আবার চেষ্টা করুন") }
                    }
                }
            }
        } else {
            val m = metrics ?: ProfessionalMetrics()
            item {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                    MetricCard("পোস্ট", m.posts.toString(), Modifier.weight(1f))
                    MetricCard("ফলোয়ার", m.followers.toString(), Modifier.weight(1f))
                }
            }
            item {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                    MetricCard("লাইক", m.likes.toString(), Modifier.weight(1f))
                    MetricCard("কমেন্ট", m.comments.toString(), Modifier.weight(1f))
                }
            }
            item {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                    MetricCard("শেয়ার", m.shares.toString(), Modifier.weight(1f))
                    MetricCard("এনগেজমেন্ট", m.engagement.toString(), Modifier.weight(1f))
                }
            }
            item {
                SectionCard("কনটেন্ট ইনসাইটস") {
                    Text("ছবি পোস্ট: ${m.photos}")
                    Text("ভিডিও / রিলস: ${m.videos}")
                    Text("নির্বাচিত সময়: শেষ $days দিন")
                }
            }
            item {
                SectionCard("স্টোরি ও অডিয়েন্স ইনসাইটস") {
                    Text("স্টোরি ভিউ ও দর্শকের বিস্তারিত তথ্যের জন্য আলাদা ইভেন্ট ট্র্যাকিং প্রয়োজন।")
                    Text("বর্তমানে অযাচাইকৃত ভিউ বা অডিয়েন্স সংখ্যা দেখানো হচ্ছে না।")
                }
            }
            item {
                SectionCard("মনিটাইজেশন") {
                    Text("আয়ের রিপোর্ট সংযুক্ত না থাকায় এখানে কোনো কাল্পনিক আয় দেখানো হচ্ছে না।")
                    Text("পেমেন্ট ও সাবস্ক্রিপশন ব্যবস্থাপনা")
                    Button(onClick = onSubscribeClick) { Text("সাবস্ক্রিপশন দেখুন") }
                }
            }
            item {
                SectionCard("অ্যাকাউন্ট স্ট্যাটাস ও ক্রিয়েটর টুলস") {
                    Text("অ্যাকাউন্ট স্ট্যাটাস: এই ড্যাশবোর্ডে নীতিমালা-সংক্রান্ত কোনো যাচাইকৃত রিপোর্ট পাওয়া যায়নি।")
                    Text("কনটেন্ট পরিকল্পনা ও পারফরম্যান্স নিয়মিত পর্যবেক্ষণ করুন।")
                }
            }
        }
    }
}

@Composable
private fun MetricCard(label: String, value: String, modifier: Modifier = Modifier) {
    Card(
        modifier = modifier,
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer)
    ) {
        Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(label, style = MaterialTheme.typography.bodyMedium)
            Text(value, style = MaterialTheme.typography.titleLarge)
        }
    }
}

@Composable
private fun SectionCard(title: String, content: @Composable () -> Unit) {
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
            Text(title, style = MaterialTheme.typography.titleMedium)
            content()
        }
    }
}
""", encoding="utf-8")
print("Professional Dashboard screen installed.")
