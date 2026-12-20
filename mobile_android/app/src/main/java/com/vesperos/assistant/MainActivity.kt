package com.vesperos.assistant

import android.Manifest
import android.annotation.SuppressLint
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.os.Build
import android.os.Bundle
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
import com.vesperos.assistant.agent.VesperForegroundService
import com.vesperos.assistant.agent.VesperVoiceManager
import com.vesperos.assistant.vault.SecureApiVault
import org.json.JSONObject

class MainActivity : AppCompatActivity() {

    private lateinit var vault: SecureApiVault
    private lateinit var controls: DeviceControlManager
    private lateinit var voiceManager: VesperVoiceManager
    private lateinit var webView: WebView
    private val localUiUrl = "file:///android_asset/vesper_ui/index.html"
    private var pageReady = false

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        vault = SecureApiVault(this)
        controls = DeviceControlManager(this)
        voiceManager = VesperVoiceManager(this) { eventType, payload ->
            dispatchVoiceEventToWeb(eventType, payload)
        }

        // Draw dark background behind system bars & keep status/nav bar icons white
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
            runCatching { startForegroundService(Intent(this, VesperForegroundService::class.java)) }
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
                    if (ContextCompat.checkSelfPermission(this@MainActivity, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                        val quickMode = intent?.getStringExtra("vesper_quick_mode")
                        if (!quickMode.isNullOrBlank()) {
                            voiceManager.startCommandListening()
                        } else if (voiceManager.isWakeEnabled()) {
                            voiceManager.startWakeListening()
                        }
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

        // Push entire WebView cleanly below the notch/status bar and above the nav bar & keyboard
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
                if (webView.canGoBack()) webView.goBack() else finish()
            }
        })
    }

    private fun dispatchVoiceEventToWeb(eventType: String, payload: String) {
        if (!pageReady) return
        val js = "window.__vesperVoiceEvent && window.__vesperVoiceEvent(${JSONObject.quote(eventType)}, ${JSONObject.quote(payload)});"
        webView.post { webView.evaluateJavascript(js, null) }
    }

    override fun onPause() {
        super.onPause()
        voiceManager.onHostPause()
    }

    override fun onResume() {
        super.onResume()
        if (pageReady) voiceManager.onHostResume()
    }

    override fun onDestroy() {
        voiceManager.destroy()
        super.onDestroy()
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 1001 &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
        ) {
            runCatching { startForegroundService(Intent(this, VesperForegroundService::class.java)) }
            if (pageReady) voiceManager.startWakeListening()
        }
    }

    inner class NativeBridge {
        @JavascriptInterface fun isAndroid(): Boolean = true
        @JavascriptInterface fun loadKeys(): String = vault.loadKeysJson()
        @JavascriptInterface fun saveKeys(json: String) = vault.saveKeysJson(json)
        @JavascriptInterface fun deleteKey(name: String) = vault.deleteKey(name)
        @JavascriptInterface fun getHubUrl(): String = vault.getHubUrl()
        @JavascriptInterface fun setHubUrl(url: String) = vault.setHubUrl(url)

        // Native Voice + Wake Word + TTS Bridge
        @JavascriptInterface fun startVoiceCommand() = voiceManager.startCommandListening()
        @JavascriptInterface fun stopVoice() = voiceManager.stopListening()
        @JavascriptInterface fun setWakeWordEnabled(enabled: Boolean) = voiceManager.setWakeEnabled(enabled)
        @JavascriptInterface fun isWakeWordEnabled(): Boolean = voiceManager.isWakeEnabled()
        @JavascriptInterface fun speak(text: String, lang: String) = voiceManager.speak(text, lang)
        @JavascriptInterface fun stopSpeaking() = voiceManager.stopSpeaking()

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
