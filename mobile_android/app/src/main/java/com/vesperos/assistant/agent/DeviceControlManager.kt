package com.vesperos.assistant.agent

import android.app.NotificationManager
import android.content.Context
import android.content.Intent
import android.hardware.camera2.CameraManager
import android.media.AudioManager
import android.net.Uri
import android.provider.AlarmClock
import android.provider.Settings

/**
 * Handles native Android phone controls: flashlight, volume, DND, alarms/timers,
 * navigation, Spotify/YouTube Music deep links, and Accessibility storage settings.
 */
class DeviceControlManager(private val context: Context) {

    fun setFlashlight(enabled: Boolean) {
        val cam = context.getSystemService(Context.CAMERA_SERVICE) as CameraManager
        val cameraId = cam.cameraIdList.firstOrNull() ?: return
        cam.setTorchMode(cameraId, enabled)
    }

    fun setVolumePercent(percent: Int) {
        val audio = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
        val max = audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
        val target = ((percent.coerceIn(0, 100) / 100.0) * max).toInt()
        audio.setStreamVolume(AudioManager.STREAM_MUSIC, target, 0)
    }

    fun setDoNotDisturb(enabled: Boolean) {
        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (nm.isNotificationPolicyAccessGranted) {
            nm.setInterruptionFilter(
                if (enabled) NotificationManager.INTERRUPTION_FILTER_PRIORITY
                else NotificationManager.INTERRUPTION_FILTER_ALL
            )
        } else {
            val intent = Intent(Settings.ACTION_NOTIFICATION_POLICY_ACCESS_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            context.startActivity(intent)
        }
    }

    fun setTimer(seconds: Int, label: String = "JARVIS Timer") {
        val intent = Intent(AlarmClock.ACTION_SET_TIMER).apply {
            putExtra(AlarmClock.EXTRA_LENGTH, seconds)
            putExtra(AlarmClock.EXTRA_MESSAGE, label)
            putExtra(AlarmClock.EXTRA_SKIP_UI, true)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        context.startActivity(intent)
    }

    fun navigateTo(destination: String) {
        val uri = Uri.parse("google.navigation:q=${Uri.encode(destination)}")
        val intent = Intent(Intent.ACTION_VIEW, uri).apply {
            setPackage("com.google.android.apps.maps")
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        context.startActivity(intent)
    }

    fun playMusic(query: String, app: String = "spotify") {
        val uri = if (app.contains("youtube")) {
            Uri.parse("https://music.youtube.com/search?q=${Uri.encode(query)}")
        } else {
            Uri.parse("spotify:search:${Uri.encode(query)}")
        }
        context.startActivity(Intent(Intent.ACTION_VIEW, uri).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    }

    fun launchAppWhileLocked(packageName: String) {
        // Requires WakeLock + showWhenLocked Activity trampoline + Accessibility permission
        val launch = context.packageManager.getLaunchIntentForPackage(packageName) ?: return
        launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        context.startActivity(launch)
    }

    fun openStorageSettings() {
        val intent = Intent(Settings.ACTION_INTERNAL_STORAGE_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        context.startActivity(intent)
    }
}
