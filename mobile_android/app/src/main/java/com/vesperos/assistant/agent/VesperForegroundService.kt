package com.vesperos.assistant.agent

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import com.vesperos.assistant.vault.SecureApiVault
import okhttp3.*
import org.json.JSONObject

class VesperForegroundService : Service() {
    private val client = OkHttpClient()
    private var webSocket: WebSocket? = null
    private lateinit var controls: DeviceControlManager

    override fun onCreate() {
        super.onCreate()
        controls = DeviceControlManager(this)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val channelId = "vesper_wake_channel"
        val nm = getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(NotificationChannel(channelId, "VESPER OS Background Agent", NotificationManager.IMPORTANCE_LOW))
        val notif = Notification.Builder(this, channelId)
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setContentTitle("VESPER OS v20 Active")
            .setContentText("Ready for commands & optional hub sync")
            .build()
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                startForeground(101, notif, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
            } else {
                startForeground(101, notif)
            }
        } catch (_: SecurityException) {
            stopSelf()
            return START_NOT_STICKY
        }
        connectHubWebSocket()
        return START_STICKY
    }

    private fun connectHubWebSocket() {
        val hub = SecureApiVault(this).getHubUrl()
        if (hub.isBlank()) return
        val wsUrl = hub.replaceFirst("^https://".toRegex(), "wss://")
            .replaceFirst("^http://".toRegex(), "ws://") + "/ws"
        val req = Request.Builder().url(wsUrl).build()
        webSocket = client.newWebSocket(req, object : WebSocketListener() {
            override fun onMessage(ws: WebSocket, text: String) {
                runCatching {
                    val json = JSONObject(text)
                    if (json.optString("type") == "android_command") {
                        dispatchCommand(json.getJSONObject("command"))
                    }
                }
            }
        })
    }

    private fun dispatchCommand(cmd: JSONObject) {
        when (cmd.optString("cmd", cmd.optString("type"))) {
            "flashlight" -> controls.setFlashlight(cmd.optBoolean("value", true))
            "dnd" -> controls.setDoNotDisturb(cmd.optBoolean("value", true))
            "screenshot" -> VesperAccessibilityService.instance?.takeScreenshotAction()
            "play_music" -> controls.playMusic(cmd.optString("query"), cmd.optString("app", "spotify"))
            "clear_cache", "accessibility_clear_cache" -> {
                controls.openStorageSettings()
                VesperAccessibilityService.instance?.findAndClickByText("Clear cache")
            }
            "open_app", "locked_app_action" -> controls.launchAppWhileLocked(cmd.optString("app"))
        }
    }

    override fun onDestroy() {
        webSocket?.close(1000, "Service stopped")
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null
}
