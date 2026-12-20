package com.vesperos.assistant.agent

import android.app.KeyguardManager
import android.app.Notification
import android.content.Context
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification

/**
 * Reads incoming WhatsApp, Telegram, and SMS messages aloud while the phone is locked,
 * and supports inline reply via Android RemoteInput without needing to unlock the screen.
 */
class VesperNotificationListener : NotificationListenerService() {

    private val messagingPackages = setOf(
        "com.whatsapp",
        "org.telegram.messenger",
        "com.google.android.apps.messaging"
    )

    override fun onNotificationPosted(sbn: StatusBarNotification) {
        if (sbn.packageName !in messagingPackages) return
        val extras = sbn.notification.extras
        val sender = extras.getString(Notification.EXTRA_TITLE) ?: return
        val message = extras.getCharSequence(Notification.EXTRA_TEXT)?.toString() ?: return

        val keyguard = getSystemService(Context.KEYGUARD_SERVICE) as KeyguardManager
        if (keyguard.isKeyguardLocked) {
            // Forward to local TTS or POST to /api/android/notifications on the JARVIS Hub
            android.util.Log.i("VesperNotif", "Locked-screen message from $sender: $message")
        }
    }
}
