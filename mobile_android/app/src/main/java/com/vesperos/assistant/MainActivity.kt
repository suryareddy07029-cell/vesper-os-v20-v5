package com.vesperos.assistant

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.PowerManager
import android.provider.Settings
import android.view.ViewGroup
import android.view.WindowManager
import android.webkit.JavascriptInterface
import android.webkit.PermissionRequest
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import androidx.activity.OnBackPressedCallback
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import com.vesperos.assistant.agent.DeviceControlManager
import com.vesperos.assistant.agent.VesperAccessibilityService
import com.vesperos.assistant.agent.VesperForegroundService
import com.vesperos.assistant.vault.SecureApiVault
import org.json.JSONObject

class MainActivity : AppCompatActivity() {

    private lateinit var vault: SecureApiVault
    private lateinit var controls: DeviceControlManager
    private lateinit var webView: WebView
    private val localUiUrl = "file:///android_asset/vesper_ui/index.html"
    private var pageReady = false
    private var pendingVoicePrompt: String? = null

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        vault = SecureApiVault(this)
        controls = DeviceControlManager(this)
        pendingVoicePrompt = intent?.getStringExtra("vesper_voice_prompt")

        WindowCompat.setDecorFitsSystemWindows(window, false)
        val darkBg = Color.parseColor("#030712")
        @Suppress("DEPRECATION")
        run {
            window.statusBarColor = darkBg
            window.navigationBarColor = darkBg
        }
        WindowCompat.getInsetsController(window, window.decorView).apply {
            isAppearanceLightStatusBars = false
            isAppearanceLightNavigationBars = false
        }

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O_MR1) {
            setShowWhenLocked(true)
            setTurnScreenOn(true)
        } else {
            @Suppress("DEPRECATION")
            window.addFlags(
                WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED or
                    WindowManager.LayoutParams.FLAG_TURN_SCREEN_ON
            )
        }

        val perms = mutableListOf(Manifest.permission.RECORD_AUDIO, Manifest.permission.CAMERA)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            perms.add(Manifest.permission.POST_NOTIFICATIONS)
        }
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
            startAlwaysOnService(intent?.getStringExtra("vesper_quick_mode"))
        } else {
            ActivityCompat.requestPermissions(this, perms.toTypedArray(), 1001)
        }

        val savedHub = vault.getHubUrl()
        val startUrl = if (savedHub.startsWith("http")) savedHub else localUiUrl

        val rootContainer = FrameLayout(this).apply {
            setBackgroundColor(darkBg)
            layoutParams = ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
            )
        }

        webView = WebView(this).apply {
            setBackgroundColor(darkBg)
            layoutParams = FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT
            )
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.allowFileAccess = true
            settings.mediaPlaybackRequiresUserGesture = false
            settings.mixedContentMode = WebSettings.MIXED_CONTENT_ALWAYS_ALLOW
            addJavascriptInterface(NativeBridge(), "VesperNative")
            webViewClient = object : WebViewClient() {
                override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                    val uri = request.url
                    val s = uri.toString()
                    val currentHub = vault.getHubUrl()
                    if (s.startsWith("file://") || s.startsWith("about:") || (currentHub.isNotBlank() && s.startsWith(currentHub))) {
                        return false
                    }
                    runCatching { startActivity(Intent(Intent.ACTION_VIEW, uri)) }
                    return true
                }

                override fun onPageFinished(view: WebView, url: String) {
                    super.onPageFinished(view, url)
                    pageReady = true
                    attachToService()
                    val queued = pendingVoicePrompt
                    if (!queued.isNullOrBlank()) {
                        pendingVoicePrompt = null
                        dispatchVoiceEventToWeb("command", queued)
                    }
                }

                override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
                    if (request.isForMainFrame && view.url != localUiUrl) {
                        view.loadUrl(localUiUrl)
                    }
                }
            }
            webChromeClient = object : WebChromeClient() {
                override fun onPermissionRequest(request: PermissionRequest) {
                    request.grant(request.resources)
                }
            }
            loadUrl(startUrl)
        }

        rootContainer.addView(webView)

        ViewCompat.setOnApplyWindowInsetsListener(rootContainer) { view, windowInsets ->
            val insets = windowInsets.getInsets(
                WindowInsetsCompat.Type.systemBars() or
                    WindowInsetsCompat.Type.displayCutout() or
                    WindowInsetsCompat.Type.ime()
            )
            view.setPadding(insets.left, insets.top, insets.right, insets.bottom)
            WindowInsetsCompat.CONSUMED
        }

        setContentView(rootContainer)
        ViewCompat.requestApplyInsets(rootContainer)

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (webView.canGoBack()) webView.goBack() else moveTaskToBack(true)
            }
        })
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        val prompt = intent.getStringExtra("vesper_voice_prompt")
        if (!prompt.isNullOrBlank() && pageReady) {
            dispatchVoiceEventToWeb("command", prompt)
        } else if (!prompt.isNullOrBlank()) {
            pendingVoicePrompt = prompt
        }
    }

    private fun startAlwaysOnService(quickMode: String? = null) {
        val svcIntent = Intent(this, VesperForegroundService::class.java).apply {
            if (quickMode == "voice" || quickMode == "voice_and_vision") {
                action = VesperForegroundService.ACTION_LISTEN_NOW
            }
        }
        runCatching { startForegroundService(svcIntent) }
    }

    private fun attachToService() {
        VesperForegroundService.uiEventListener = { type, payload ->
            dispatchVoiceEventToWeb(type, payload)
        }
        val on = VesperForegroundService.instance?.isWakeEnabled() ?: true
        dispatchVoiceEventToWeb("wake_state", if (on) "on" else "off")
    }

    private fun dispatchVoiceEventToWeb(eventType: String, payload: String) {
        if (!pageReady) return
        val js = "window.__vesperVoiceEvent && window.__vesperVoiceEvent(${JSONObject.quote(eventType)}, ${JSONObject.quote(payload)});"
        webView.post { webView.evaluateJavascript(js, null) }
    }

    override fun onResume() {
        super.onResume()
        VesperForegroundService.isMainUiForeground = true
        if (pageReady) attachToService()
    }

    override fun onPause() {
        // Do NOT stop voice! VesperForegroundService keeps listening on Home/Lock/Any Screen!
        VesperForegroundService.isMainUiForeground = false
        super.onPause()
    }

    override fun onDestroy() {
        VesperForegroundService.isMainUiForeground = false
        VesperForegroundService.uiEventListener = null
        super.onDestroy()
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 1001 &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
        ) {
            startAlwaysOnService()
        }
    }

    inner class NativeBridge {
        @JavascriptInterface fun isAndroid(): Boolean = true
        @JavascriptInterface fun loadKeys(): String = vault.loadKeysJson()
        @JavascriptInterface fun saveKeys(json: String) = vault.saveKeysJson(json)
        @JavascriptInterface fun deleteKey(name: String) = vault.deleteKey(name)
        @JavascriptInterface fun getHubUrl(): String = vault.getHubUrl()
        @JavascriptInterface fun setHubUrl(url: String) = vault.setHubUrl(url)

        // Always-On Background Voice + TTS Bridge (delegated to Foreground Service!)
        @JavascriptInterface fun startVoiceCommand() {
            val svc = VesperForegroundService.instance
            if (svc != null) svc.startCommandListening() else startAlwaysOnService("voice")
        }
        @JavascriptInterface fun stopVoice() {
            VesperForegroundService.instance?.stopListening()
        }
        @JavascriptInterface fun setWakeWordEnabled(enabled: Boolean) {
            VesperForegroundService.instance?.setWakeEnabled(enabled)
        }
        @JavascriptInterface fun isWakeWordEnabled(): Boolean {
            return VesperForegroundService.instance?.isWakeEnabled() ?: true
        }
        @JavascriptInterface fun speak(text: String, lang: String) {
            VesperForegroundService.instance?.speak(text, lang)
        }
        @JavascriptInterface fun stopSpeaking() {
            VesperForegroundService.instance?.stopSpeaking()
        }

        // System Permissions & Navigation Gestures Setup
        @JavascriptInterface
        fun getSystemPermissionsJson(): String {
            val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
            val micOk = ContextCompat.checkSelfPermission(this@MainActivity, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
            val accOk = VesperAccessibilityService.isEnabled()
            val overlayOk = Settings.canDrawOverlays(this@MainActivity)
            val batteryOk = pm.isIgnoringBatteryOptimizations(packageName)
            val svcOk = VesperForegroundService.instance != null
            return JSONObject()
                .put("mic", micOk)
                .put("accessibility", accOk)
                .put("overlay", overlayOk)
                .put("battery", batteryOk)
                .put("service", svcOk)
                .toString()
        }

        @JavascriptInterface
        fun openAccessibilitySettings() {
            runCatching {
                startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            }
        }

        @JavascriptInterface
        fun openOverlaySettings() {
            runCatching {
                val i = Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName"))
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                startActivity(i)
            }
        }

        @JavascriptInterface
        @SuppressLint("BatteryLife")
        fun openBatterySettings() {
            runCatching {
                val i = Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:$packageName"))
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                startActivity(i)
            }.onFailure {
                runCatching {
                    startActivity(Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                }
            }
        }

        @JavascriptInterface
        fun scanScamOffline(sender: String, body: String): String {
            return ScamShieldAndSync.scanNotificationOffline(sender, body).alertMessage
        }

        @JavascriptInterface
        fun deviceAction(action: String): String {
            return try {
                when (action) {
                    "flashlight_on" -> { controls.setFlashlight(true); "Flashlight turned ON." }
                    "flashlight_off" -> { controls.setFlashlight(false); "Flashlight turned OFF." }
                    "dnd_on" -> { controls.setDoNotDisturb(true); "Do Not Disturb enabled." }
                    "dnd_off" -> { controls.setDoNotDisturb(false); "Do Not Disturb disabled." }
                    "nav_back" -> if (VesperAccessibilityService.instance?.goBack() == true) "Back" else "Enable Accessibility in Settings"
                    "nav_home" -> if (VesperAccessibilityService.instance?.goHome() == true) "Home" else "Enable Accessibility in Settings"
                    "nav_recents" -> if (VesperAccessibilityService.instance?.openRecents() == true) "Recents" else "Enable Accessibility in Settings"
                    "nav_notifications" -> if (VesperAccessibilityService.instance?.openNotifications() == true) "Notifications" else "Enable Accessibility in Settings"
                    "nav_screenshot" -> if (VesperAccessibilityService.instance?.takeScreenshotAction() == true) "Screenshot taken" else "Enable Accessibility in Settings"
                    "nav_lock" -> if (VesperAccessibilityService.instance?.lockScreen() == true) "Locked" else "Enable Accessibility in Settings"
                    else -> "Unknown device action: $action"
                }
            } catch (e: Exception) {
                "Action failed: ${e.message ?: "check permissions"}"
            }
        }

        @JavascriptInterface
        fun downloadBase64Async(reqId: String, url: String, headersJson: String) {
            Thread {
                val res = vault.downloadBase64(url, headersJson)
                val quoted = JSONObject.quote(res)
                webView.post {
                    webView.evaluateJavascript("window.__vesperNativeCb(${JSONObject.quote(reqId)}, $quoted);", null)
                }
            }.start()
        }

        @JavascriptInterface
        fun httpRequestAsync(reqId: String, url: String, method: String, headersJson: String, body: String) {
            Thread {
                val res = vault.executeHttp(url, method, headersJson, body)
                val quoted = JSONObject.quote(res)
                webView.post {
                    webView.evaluateJavascript("window.__vesperNativeCb(${JSONObject.quote(reqId)}, $quoted);", null)
                }
            }.start()
        }
    }
}
