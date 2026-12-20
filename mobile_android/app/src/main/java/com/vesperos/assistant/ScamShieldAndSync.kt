package com.vesperos.assistant

import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject

/**
 * VESPER OS v10 — On-Device Offline Scam/Phishing Notification Triage & Encrypted LAN P2P Sync.
 * Pure Android Accessibility / NotificationListener / OkHttp — no root or privileged bridges required.
 */
object ScamShieldAndSync {

    private val client = OkHttpClient()
    private val highRiskPatterns = listOf(
        Regex("\\b(otp|verification code)\\b.*\\b(share|send|enter)\\b", RegexOption.IGNORE_CASE),
        Regex("\\b(upi pin|cvv|seed phrase|recovery phrase)\\b", RegexOption.IGNORE_CASE),
        Regex("\\b(kyc|account suspended|blocked|urgent)\\b", RegexOption.IGNORE_CASE),
        Regex("(bit\\.ly|tinyurl\\.com|shorturl\\.at)", RegexOption.IGNORE_CASE)
    )

    data class ScamResult(val riskScore: Int, val threatLevel: String, val alertMessage: String)

    fun scanNotificationOffline(sender: String, body: String): ScamResult {
        var score = 0
        for (regex in highRiskPatterns) {
            if (regex.containsMatchIn(body)) score += 35
        }
        val capped = score.coerceAtMost(100)
        val level = when {
            capped >= 50 -> "HIGH_RISK"
            capped >= 25 -> "CAUTION"
            else -> "SAFE"
        }
        val msg = if (level == "HIGH_RISK") {
            "VESPER Scam Shield: High-risk message from $sender. Do not click links or share OTP/PIN."
        } else {
            "VESPER Scam Shield: $level ($capped/100)"
        }
        return ScamResult(capped, level, msg)
    }

    fun pullEncryptedSyncBundle(hubBaseUrl: String, pairingPin: String): JSONObject? {
        return try {
            val emptyBody = "{}".toRequestBody("application/json".toMediaType())
            val req = Request.Builder()
                .url("$hubBaseUrl/api/sync/export")
                .addHeader("X-Vesper-Pin", pairingPin)
                .post(emptyBody)
                .build()
            client.newCall(req).execute().use { resp ->
                if (!resp.isSuccessful) return null
                JSONObject(resp.body?.string() ?: "{}")
            }
        } catch (_: Exception) {
            null
        }
    }
}
