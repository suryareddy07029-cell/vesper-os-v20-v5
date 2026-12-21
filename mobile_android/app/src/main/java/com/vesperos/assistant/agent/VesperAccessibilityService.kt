package com.vesperos.assistant.agent

import android.accessibilityservice.AccessibilityService
import android.accessibilityservice.GestureDescription
import android.graphics.Path
import android.os.Build
import android.os.Bundle
import android.view.accessibility.AccessibilityEvent
import android.view.accessibility.AccessibilityNodeInfo

/**
 * VESPER OS v20 — Full-System Android Navigation & Gesture Accessibility Agent.
 * Controls Back, Home, Recents, Notifications, Quick Settings, Lock Screen, Split Screen,
 * Screenshots, Scrolling, Swiping (Reels/Shorts/Pages), Clicking by Text, and Typing.
 */
class VesperAccessibilityService : AccessibilityService() {

    companion object {
        @Volatile
        var instance: VesperAccessibilityService? = null

        fun isEnabled(): Boolean = instance != null
    }

    override fun onServiceConnected() {
        super.onServiceConnected()
        instance = this
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        // Passive observer ready for on-demand UI actions
    }

    override fun onInterrupt() {}

    override fun onDestroy() {
        instance = null
        super.onDestroy()
    }

    // --- System Navigation Gestures ---
    fun goBack(): Boolean = performGlobalAction(GLOBAL_ACTION_BACK)
    fun goHome(): Boolean = performGlobalAction(GLOBAL_ACTION_HOME)
    fun openRecents(): Boolean = performGlobalAction(GLOBAL_ACTION_RECENTS)
    fun openNotifications(): Boolean = performGlobalAction(GLOBAL_ACTION_NOTIFICATIONS)
    fun openQuickSettings(): Boolean = performGlobalAction(GLOBAL_ACTION_QUICK_SETTINGS)
    fun openPowerMenu(): Boolean = performGlobalAction(GLOBAL_ACTION_POWER_DIALOG)

    fun toggleSplitScreen(): Boolean {
        return performGlobalAction(GLOBAL_ACTION_TOGGLE_SPLIT_SCREEN)
    }

    fun lockScreen(): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            performGlobalAction(GLOBAL_ACTION_LOCK_SCREEN)
        } else {
            false
        }
    }

    fun takeScreenshotAction(): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            performGlobalAction(GLOBAL_ACTION_TAKE_SCREENSHOT)
        } else {
            false
        }
    }

    // --- Dynamic Display-Aware Touch & Swipe Gestures ---
    private fun screenWidth(): Float = resources.displayMetrics.widthPixels.toFloat().coerceAtLeast(720f)
    private fun screenHeight(): Float = resources.displayMetrics.heightPixels.toFloat().coerceAtLeast(1280f)

    fun tapAt(x: Float, y: Float): Boolean {
        val path = Path().apply { moveTo(x, y) }
        val gesture = GestureDescription.Builder()
            .addStroke(GestureDescription.StrokeDescription(path, 0, 80))
            .build()
        return dispatchGesture(gesture, null, null)
    }

    fun swipe(x1: Float, y1: Float, x2: Float, y2: Float, durationMs: Long = 280L): Boolean {
        val path = Path().apply {
            moveTo(x1, y1)
            lineTo(x2, y2)
        }
        val gesture = GestureDescription.Builder()
            .addStroke(GestureDescription.StrokeDescription(path, 0, durationMs))
            .build()
        return dispatchGesture(gesture, null, null)
    }

    /** Scroll down / next item (swipe finger UP) */
    fun scrollDown(): Boolean {
        val cx = screenWidth() * 0.5f
        val h = screenHeight()
        return swipe(cx, h * 0.76f, cx, h * 0.24f, 300L)
    }

    /** Scroll up / previous item (swipe finger DOWN) */
    fun scrollUp(): Boolean {
        val cx = screenWidth() * 0.5f
        val h = screenHeight()
        return swipe(cx, h * 0.28f, cx, h * 0.78f, 300L)
    }

    /** Swipe left (next page / carousel) */
    fun swipeLeft(): Boolean {
        val w = screenWidth()
        val cy = screenHeight() * 0.5f
        return swipe(w * 0.84f, cy, w * 0.16f, cy, 260L)
    }

    /** Swipe right (previous page / drawer) */
    fun swipeRight(): Boolean {
        val w = screenWidth()
        val cy = screenHeight() * 0.5f
        return swipe(w * 0.16f, cy, w * 0.84f, cy, 260L)
    }

    fun findAndClickByText(text: String): Boolean {
        val root = rootInActiveWindow ?: return false
        val matches = root.findAccessibilityNodeInfosByText(text)
        for (node in matches) {
            if (node.isClickable) {
                return node.performAction(AccessibilityNodeInfo.ACTION_CLICK)
            }
            var parent = node.parent
            while (parent != null) {
                if (parent.isClickable) {
                    return parent.performAction(AccessibilityNodeInfo.ACTION_CLICK)
                }
                parent = parent.parent
            }
        }
        return false
    }

    fun typeIntoFocusedField(text: String): Boolean {
        val root = rootInActiveWindow ?: return false
        val focused = root.findFocus(AccessibilityNodeInfo.FOCUS_INPUT) ?: return false
        val args = Bundle().apply {
            putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE, text)
        }
        return focused.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT, args)
    }
}
