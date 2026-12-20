package com.example.ui.ai

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.AutoAwesome
import androidx.compose.material.icons.rounded.Refresh
import androidx.compose.material3.AssistChip
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.google.firebase.auth.FirebaseAuth
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

private const val SOCIAL_BARI_AI_ENDPOINT = "https://social-bari-ai.mister-ukd.workers.dev/chat"
private data class AiChatMessage(val role: String, val content: String)

@Composable
fun SocialBariAiScreen() {
    val messages = remember { mutableStateListOf<AiChatMessage>() }
    var input by remember { mutableStateOf("") }
    var loading by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()
    val listState = rememberLazyListState()

    suspend fun send(raw: String) {
        val prompt = raw.trim().take(4000)
        if (prompt.isBlank() || loading) return
        messages.add(AiChatMessage("user", prompt))
        val history = messages.takeLast(12).toList()
        input = ""
        error = null
        loading = true
        try {
            val answer = withContext(Dispatchers.IO) {
                val user = FirebaseAuth.getInstance().currentUser
                    ?: throw IllegalStateException("প্রথমে Social-Bari-তে লগইন করুন।")
                val token = user.getIdToken(false).await().token
                    ?: throw IllegalStateException("Firebase পরিচয় যাচাই হয়নি।")
                val body = JSONObject().put("messages", JSONArray().apply {
                    history.forEach { put(JSONObject().put("role", it.role).put("content", it.content)) }
                }).toString()
                val connection = (URL(SOCIAL_BARI_AI_ENDPOINT).openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"
                    connectTimeout = 15000
                    readTimeout = 60000
                    doOutput = true
                    setRequestProperty("Authorization", "Bearer " + token)
                    setRequestProperty("Content-Type", "application/json; charset=utf-8")
                }
                try {
                    connection.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
                    val code = connection.responseCode
                    val stream = if (code in 200..299) connection.inputStream else connection.errorStream
                    val json = JSONObject(stream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty().ifBlank { "{}" })
                    if (code !in 200..299) throw IllegalStateException(json.optString("error").ifBlank { "AI সার্ভিসে সংযোগ করা যায়নি (" + code + ")।" })
                    json.optString("reply").takeIf { it.isNotBlank() }
                        ?: throw IllegalStateException("AI থেকে উত্তর পাওয়া যায়নি।")
                } finally { connection.disconnect() }
            }
            messages.add(AiChatMessage("assistant", answer))
        } catch (e: Exception) {
            error = e.localizedMessage ?: "এখন AI-এর সঙ্গে সংযোগ করা যাচ্ছে না।"
        } finally { loading = false }
    }

    LaunchedEffect(messages.size, loading) {
        if (messages.isNotEmpty()) listState.animateScrollToItem(messages.lastIndex)
    }

    Column(Modifier.fillMaxSize().padding(14.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Icon(Icons.Rounded.AutoAwesome, contentDescription = null, tint = MaterialTheme.colorScheme.primary)
            Column(Modifier.weight(1f)) {
                Text("Social Bari AI", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
                Text("আপনার AI সহকারী • বাংলা ও English", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            IconButton(onClick = { messages.clear(); error = null }) {
                Icon(Icons.Rounded.Refresh, contentDescription = "নতুন চ্যাট")
            }
        }
        Spacer(Modifier.height(10.dp))
        if (messages.isEmpty()) {
            Card(colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.primaryContainer)) {
                Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("কীভাবে সাহায্য করতে পারি?", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
                    Text("প্রশ্ন করুন, পোস্ট বা ক্যাপশন লিখুন, অনুবাদ করুন অথবা Social-Bari ব্যবহার সম্পর্কে সাহায্য চান।")
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        AssistChip(onClick = { input = "আমার জন্য একটি সুন্দর বাংলা পোস্ট লিখে দাও।" }, label = { Text("পোস্ট লিখুন") })
                        AssistChip(onClick = { input = "Social-Bari Messenger কীভাবে ব্যবহার করব?" }, label = { Text("অ্যাপ সহায়তা") })
                    }
                }
            }
        }
        LazyColumn(Modifier.weight(1f).fillMaxWidth(), state = listState, verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(messages) { item ->
                Row(Modifier.fillMaxWidth(), horizontalArrangement = if (item.role == "user") Arrangement.End else Arrangement.Start) {
                    Card(Modifier.fillMaxWidth(0.9f), shape = RoundedCornerShape(16.dp), colors = CardDefaults.cardColors(
                        containerColor = if (item.role == "user") MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surfaceVariant
                    )) {
                        Text(item.content, Modifier.padding(12.dp), style = MaterialTheme.typography.bodyMedium)
                    }
                }
            }
            if (loading) item {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    CircularProgressIndicator()
                    Text("Social Bari AI উত্তর তৈরি করছে…")
                }
            }
        }
        error?.let { Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall) }
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            OutlinedTextField(input, { input = it.take(4000) }, Modifier.weight(1f), placeholder = { Text("কিছু জিজ্ঞেস করুন…") }, maxLines = 4)
            Button(onClick = { val value = input; scope.launch { send(value) } }, enabled = input.isNotBlank() && !loading) {
                Text("পাঠান")
            }
        }
        Text("আপনার প্রশ্ন AI প্রদানকারীর কাছে পাঠানো হয়। পাসওয়ার্ড, OTP বা গোপন তথ্য দেবেন না।", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Text("AI-এর উত্তর ভুল হতে পারে; গুরুত্বপূর্ণ তথ্য যাচাই করুন।", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}
