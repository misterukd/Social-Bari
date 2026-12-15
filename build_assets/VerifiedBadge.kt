package com.example.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.google.firebase.firestore.FirebaseFirestore
import kotlinx.coroutines.tasks.await

private const val SOCIAL_BARI_OWNER_UID = "gQ2eobETkpPdnNtP0UU18XBMag43"

/**
 * Public verified marker. The public collection contains only badge metadata;
 * private subscription and account data remain in their own protected documents.
 */
@Composable
fun VerifiedBadge(
    userId: String,
    modifier: Modifier = Modifier,
    db: FirebaseFirestore = FirebaseFirestore.getInstance()
) {
    var verified by remember(userId) { mutableStateOf(userId == SOCIAL_BARI_OWNER_UID) }

    LaunchedEffect(userId) {
        if (userId.isBlank() || userId == SOCIAL_BARI_OWNER_UID) {
            verified = userId == SOCIAL_BARI_OWNER_UID
        } else {
            verified = try {
                val badge = db.collection("verified_badges").document(userId).get().await()
                val active = badge.getBoolean("active") == true
                val role = badge.getString("role")
                val badgeType = badge.getString("badgeType")
                val staffBadge = active && role in listOf("ADMIN", "MODERATOR") &&
                    badgeType == role
                val expiresAt = badge.getTimestamp("expiresAt")?.toDate()?.time ?: 0L
                val subscriptionBadge = active && badgeType == "SUBSCRIBER" &&
                    expiresAt > System.currentTimeMillis()
                staffBadge || subscriptionBadge
            } catch (_: Exception) {
                false
            }
        }
    }

    if (verified) {
        Box(
            modifier = modifier
                .size(18.dp)
                .background(Color(0xFF1877F2), CircleShape),
            contentAlignment = Alignment.Center
        ) {
            Text(
                text = "✓",
                color = Color.White,
                fontSize = 12.sp,
                fontWeight = FontWeight.Bold,
                lineHeight = 12.sp
            )
        }
    }
}
