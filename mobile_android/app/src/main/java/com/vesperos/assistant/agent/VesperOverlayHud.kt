package com.vesperos.assistant.agent

import android.content.Context
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.view.Gravity
import android.view.WindowManager
import android.widget.TextView

/**
 * Lightweight floating VESPER voice HUD pill shown over any app or home screen
 * whenever VESPER wakes up or speaks (requires optional SYSTEM_ALERT_WINDOW permission).
 */
class VesperOverlayHud(private val context: Context) {
    private val mainHandler = Handler(Looper.getMainLooper())
    private val wm = context.getSystemService(Context.WINDOW_SERVICE) as WindowManager
    private var pillView: TextView? = null
    private val hideRunnable = Runnable { hideNow() }

    fun show(message: String, autoHideMs: Long = 4200L) {
        if (!Settings.canDrawOverlays(context)) return
        mainHandler.post {
            mainHandler.removeCallbacks(hideRunnable)
            if (pillView == null) {
                val tv = TextView(context).apply {
                    textSize = 13f
                    setTextColor(Color.parseColor("#EAF6FF"))
                    setPadding(36, 20, 36, 20)
                    maxLines = 2
                    background = GradientDrawable().apply {
                        setColor(Color.parseColor("#E6071226"))
                        cornerRadius = 60f
                        setStroke(3, Color.parseColor("#00E5FF"))
                    }
                    elevation = 14f
                }
                val type = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
                } else {
                    @Suppress("DEPRECATION")
                    WindowManager.LayoutParams.TYPE_PHONE
                }
                val lp = WindowManager.LayoutParams(
                    WindowManager.LayoutParams.WRAP_CONTENT,
                    WindowManager.LayoutParams.WRAP_CONTENT,
                    type,
                    WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                        WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL or
                        WindowManager.LayoutParams.FLAG_SHOW_WHEN_LOCKED,
                    PixelFormat.TRANSLUCENT
                ).apply {
                    gravity = Gravity.TOP or Gravity.CENTER_HORIZONTAL
                    y = 110
                }
                runCatching {
                    wm.addView(tv, lp)
                    pillView = tv
                }
            }
            pillView?.text = "◈ VESPER: $message"
            if (autoHideMs > 0) mainHandler.postDelayed(hideRunnable, autoHideMs)
        }
    }

    private fun hideNow() {
        pillView?.let { v ->
            runCatching { wm.removeView(v) }
        }
        pillView = null
    }

    fun destroy() {
        mainHandler.removeCallbacks(hideRunnable)
        mainHandler.post { hideNow() }
    }
}
