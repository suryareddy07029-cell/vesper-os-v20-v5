package com.vesperos.assistant.agent

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import android.os.PowerManager
import com.vesperos.assistant.MainActivity
import com.vesperos.assistant.vault.SecureApiVault
import okhttp3.*
import org.json.JSONObject

/**
 * Always-On Background Foreground Service for VESPER OS v20.
 * Keeps 'Vesper' wake-word listening alive on Home Screen, Lock Screen, and inside ANY app,
 * even when MainActivity is closed or swiped away from Recent Apps.
 */
class VesperForegroundService : Service() {

    companion object {
        const val ACTION_LISTEN_NOW = "com.vesperos.assistant.ACTION_LISTEN_NOW"
        const val ACTION_TOGGLE_WAKE = "com.vesperos.assistant.ACTION_TOGGLE_WAKE"
        private const val CHANNEL_ID = "vesper_wake_channel"
        private const val NOTIF_ID = 101

        @Volatile
        var instance: VesperForegroundService? = null

        @Volatile
        var uiEventListener: ((type: String, payload: String) -> Unit)? = null

        @Volatile
        var isMainUiForeground: Boolean = false
    }

    private val client = OkHttpClient()
    private var webSocket: WebSocket? = null
    private lateinit var vault: SecureApiVault
    private lateinit var controls: DeviceControlManager
    private lateinit var voiceManager: VesperVoiceManager
    private lateinit var bgBrain: VesperBackgroundBrain
    private lateinit var overlayHud: VesperOverlayHud
    private var partialWakeLock: PowerManager.WakeLock? = null

    override fun onCreate() {
        super.onCreate()
        instance = this
        vault = SecureApiVault(this)
        controls = DeviceControlManager(this)
        bgBrain = VesperBackgroundBrain(this, vault, controls)
        overlayHud = VesperOverlayHud(this)

        voiceManager = VesperVoiceManager(this) { eventType, payload ->
            handleVoiceEvent(eventType, payload)
        }
        acquireCpuWakeLock()
    }

    private fun acquireCpuWakeLock() {
        runCatching {
            val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
            partialWakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "vesper:always_on_voice").apply {
                setReferenceCounted(false)
                acquire(12 * 60 * 60 * 1000L) // 12h renewable partial wake lock for lockscreen listening
            }
        }
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val nm = getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(
            NotificationChannel(CHANNEL_ID, "VESPER OS Always-On Voice", NotificationManager.IMPORTANCE_LOW)
        )
        try {
            val notif = buildNotification(
                if (voiceManager.isWakeEnabled()) "Listening for 'Vesper' everywhere (Home · Lock · Apps)"
                else "Always-on wake paused · Tap Speak to talk"
            )
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                startForeground(NOTIF_ID, notif, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
            } else {
                startForeground(NOTIF_ID, notif)
            }
        } catch (_: SecurityException) {
            stopSelf()
            return START_NOT_STICKY
        }

        when (intent?.action) {
            ACTION_LISTEN_NOW -> {
                overlayHud.show("Listening... Speak now", 6000L)
                voiceManager.startCommandListening()
            }
            ACTION_TOGGLE_WAKE -> {
                val next = !voiceManager.isWakeEnabled()
                voiceManager.setWakeEnabled(next)
                updateNotification(
                    if (next) "Listening for 'Vesper' everywhere (Home · Lock · Apps)"
                    else "Wake paused · Tap notification to resume"
                )
            }
            else -> {
                if (voiceManager.isWakeEnabled()) {
                    voiceManager.startWakeListening()
                }
            }
        }

        connectHubWebSocket()
        return START_STICKY
    }

    private fun buildNotification(subtitle: String): Notification {
        val openApp = PendingIntent.getActivity(
            this, 10,
            Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
            PendingIntent.FLAG_IMMUTABLE
        )
        val listenPi = PendingIntent.getService(
            this, 11,
            Intent(this, VesperForegroundService::class.java).setAction(ACTION_LISTEN_NOW),
            PendingIntent.FLAG_IMMUTABLE
        )
        val togglePi = PendingIntent.getService(
            this, 12,
            Intent(this, VesperForegroundService::class.java).setAction(ACTION_TOGGLE_WAKE),
            PendingIntent.FLAG_IMMUTABLE
        )
        return Notification.Builder(this, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .setContentTitle("VESPER OS v20 Always-On")
            .setContentText(subtitle)
            .setContentIntent(openApp)
            .setOngoing(true)
            .addAction(Notification.Action.Builder(null, "🎙️ Speak", listenPi).build())
            .addAction(
                Notification.Action.Builder(
                    null,
                    if (voiceManager.isWakeEnabled()) "⏸️ Pause Wake" else "▶️ Resume Wake",
                    togglePi
                ).build()
            )
            .build()
    }

    private fun updateNotification(subtitle: String) {
        runCatching {
            val nm = getSystemService(NotificationManager::class.java)
            nm.notify(NOTIF_ID, buildNotification(subtitle))
        }
    }

    private fun handleVoiceEvent(eventType: String, payload: String) {
        // Always mirror live events to MainActivity WebView if it is currently visible
        uiEventListener?.invoke(eventType, payload)

        when (eventType) {
            "wake" -> {
                if (!isMainUiForeground) {
                    overlayHud.show("Awake — Listening...", 4500L)
                }
            }
            "partial" -> {
                if (!isMainUiForeground && payload.isNotBlank() && !payload.startsWith("Heard:")) {
                    overlayHud.show(payload, 3500L)
                }
            }
            "command" -> {
                if (payload.isBlank()) return
                val isNavOrDevice = isSystemControlCommand(payload)
                if (isMainUiForeground && !isNavOrDevice) {
                    // MainActivity WebView is open and handles AI chat & 3D Studio directly
                    return
                }
                if (!isMainUiForeground) {
                    overlayHud.show("Running: $payload", 4000L)
                }
                bgBrain.executeAsync(payload) { res ->
                    if (!isMainUiForeground) {
                        overlayHud.show(res.reply, 5500L)
                    }
                    uiEventListener?.invoke("bg_reply", JSONObject().put("user", payload).put("reply", res.reply).toString())
                    voiceManager.speak(res.reply)
                }
            }
        }
    }

    private fun isSystemControlCommand(text: String): Boolean {
        val low = text.trim().lowercase()
        return Regex(
            """^(go\s+)?(back|home)(\s+screen)?$|^(open\s+)?(recents?|recent\s+apps?|notifications?|quick\s+settings|control\s+cent(er|re)|power\s+menu|split\s+screen)|^lock(\s+the)?\s+(screen|phone|device)$|^(take\s+a?\s*)?screenshot$|^(scroll\s+(down|up)|swipe\s+(up|down|left|right)|next\s+(reel|short|video)|previous\s+(reel|short|video))|^(tap|click|press|type)\s+|^(open|launch|start)\s+|(flashlight|torch|do\s+not\s+disturb|dnd|volume|mute)|^play\s+|^navigate\s+to\s+|^set\s+(a\s+)?timer"""
        ).containsMatchIn(low)
    }

    // Public control methods called by MainActivity NativeBridge
    fun startCommandListening() = voiceManager.startCommandListening()
    fun stopListening() = voiceManager.stopListening()
    fun setWakeEnabled(enabled: Boolean) {
        voiceManager.setWakeEnabled(enabled)
        updateNotification(
            if (enabled) "Listening for 'Vesper' everywhere (Home · Lock · Apps)"
            else "Wake paused · Tap notification to resume"
        )
    }
    fun isWakeEnabled(): Boolean = voiceManager.isWakeEnabled()
    fun speak(text: String, lang: String = "") = voiceManager.speak(text, lang)
    fun stopSpeaking() = voiceManager.stopSpeaking()

    fun executeSystemCommand(cmd: String, onReply: (String) -> Unit) {
        bgBrain.executeAsync(cmd) { res -> onReply(res.reply) }
    }

    private fun connectHubWebSocket() {
        val hub = vault.getHubUrl()
        if (hub.isBlank() || webSocket != null) return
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
            override fun onFailure(ws: WebSocket, t: Throwable, response: Response?) {
                webSocket = null
            }
        })
    }

    private fun dispatchCommand(cmd: JSONObject) {
        when (cmd.optString("cmd", cmd.optString("type"))) {
            "flashlight" -> controls.setFlashlight(cmd.optBoolean("value", true))
            "dnd" -> controls.setDoNotDisturb(cmd.optBoolean("value", true))
            "screenshot" -> VesperAccessibilityService.instance?.takeScreenshotAction()
            "back" -> VesperAccessibilityService.instance?.goBack()
            "home" -> VesperAccessibilityService.instance?.goHome()
            "recents" -> VesperAccessibilityService.instance?.openRecents()
            "scroll_down" -> VesperAccessibilityService.instance?.scrollDown()
            "scroll_up" -> VesperAccessibilityService.instance?.scrollUp()
            "play_music" -> controls.playMusic(cmd.optString("query"), cmd.optString("app", "spotify"))
            "clear_cache", "accessibility_clear_cache" -> {
                controls.openStorageSettings()
                VesperAccessibilityService.instance?.findAndClickByText("Clear cache")
            }
            "open_app", "locked_app_action" -> controls.launchAppWhileLocked(cmd.optString("app"))
        }
    }

    override fun onTaskRemoved(rootIntent: Intent?) {
        // Keep running even when the user swipes VESPER away from Recent Apps!
        super.onTaskRemoved(rootIntent)
    }

    override fun onDestroy() {
        instance = null
        uiEventListener = null
        webSocket?.close(1000, "Service stopped")
        voiceManager.destroy()
        overlayHud.destroy()
        runCatching {
            if (partialWakeLock?.isHeld == true) partialWakeLock?.release()
        }
        super.onDestroy()
    }

    override fun onBind(intent: Intent?): IBinder? = null
}
