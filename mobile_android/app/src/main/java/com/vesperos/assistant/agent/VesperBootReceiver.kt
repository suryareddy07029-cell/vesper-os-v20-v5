package com.vesperos.assistant.agent

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import com.vesperos.assistant.MainActivity

/**
 * Android 14/15/16 prohibits starting a microphone foreground service directly from BOOT_COMPLETED.
 * Instead, this receiver posts a 1-tap notification after phone reboot to re-arm Always-On Voice cleanly.
 */
class VesperBootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != Intent.ACTION_BOOT_COMPLETED) return
        val channelId = "vesper_wake_channel"
        val nm = context.getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(
            NotificationChannel(channelId, "VESPER OS Background Agent", NotificationManager.IMPORTANCE_DEFAULT)
        )
        val launch = Intent(context, MainActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            putExtra("vesper_quick_mode", "arm_background")
        }
        val pi = PendingIntent.getActivity(context, 404, launch, PendingIntent.FLAG_IMMUTABLE)
        val notif = Notification.Builder(context, channelId)
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setContentTitle("VESPER OS Ready")
            .setContentText("Tap once to arm Always-On 'Vesper' voice across all screens")
            .setContentIntent(pi)
            .setAutoCancel(true)
            .build()
        runCatching { nm.notify(102, notif) }
    }
}
