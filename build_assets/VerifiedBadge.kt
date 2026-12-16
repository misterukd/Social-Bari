package com.example.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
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

private const val SOCIAL_BARI_OWNER_UID = "gQ2eobETkpPdnNtP0UU18XBMag43"

/**
 * Displays public verified badge metadata. A realtime listener keeps every
 * profile/feed/comment/Messenger placement in sync when Admin Control repairs
 * or revokes a subscriber entitlement.
 */
@Composable
fun VerifiedBadge(
    userId: String,
    modifier: Modifier = Modifier,
    db: FirebaseFirestore = FirebaseFirestore.getInstance()
) {
    var verified by remember(userId) { mutableStateOf(userId == SOCIAL_BARI_OWNER_UID) }

    DisposableEffect(userId, db) {
        if (userId.isBlank() || userId == SOCIAL_BARI_OWNER_UID) {
            verified = userId == SOCIAL_BARI_OWNER_UID
            onDispose { }
        } else {
            val registration = db.collection("verified_badges").document(userId)
                .addSnapshotListener { snapshot, error ->
                    verified = if (error != null || snapshot == null || !snapshot.exists()) {
                        false
                    } else {
                        val active = snapshot.getBoolean("active") == true
                        val role = snapshot.getString("role")
                        val badgeType = snapshot.getString("badgeType")
                        val staffBadge = active && role in listOf("ADMIN", "MODERATOR") &&
                            badgeType == role
                        val expiresAt = snapshot.getTimestamp("expiresAt")?.toDate()?.time ?: 0L
                        val subscriptionBadge = active && badgeType == "SUBSCRIBER" &&
                            expiresAt > System.currentTimeMillis()
                        staffBadge || subscriptionBadge
                    }
                }
            onDispose { registration.remove() }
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
