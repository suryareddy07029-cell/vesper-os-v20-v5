package com.vesperos.assistant.agent

import android.content.Context
import android.content.Intent
import android.media.AudioManager
import android.os.PowerManager
import com.vesperos.assistant.MainActivity
import com.vesperos.assistant.vault.SecureApiVault
import org.json.JSONArray
import org.json.JSONObject
import java.net.URLEncoder
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Background Command & AI Executor for VESPER OS v20.
 * Runs inside VesperForegroundService so voice commands work on Home Screen, Lock Screen,
 * and inside ANY app even when MainActivity (WebView) is closed or not in recent apps.
 */
class VesperBackgroundBrain(
    private val context: Context,
    private val vault: SecureApiVault,
    private val controls: DeviceControlManager
) {
    data class ExecResult(val reply: String, val handledLocally: Boolean = true)

    fun executeAsync(command: String, onDone: (ExecResult) -> Unit) {
        Thread {
            val res = runCatching { executeSync(command) }
                .getOrElse { ExecResult("Error executing command: ${it.message ?: "unknown"}", true) }
            onDone(res)
        }.start()
    }

    private fun wakeDisplayBriefly() {
        runCatching {
            val pm = context.getSystemService(Context.POWER_SERVICE) as PowerManager
            if (!pm.isInteractive) {
                @Suppress("DEPRECATION")
                val wl = pm.newWakeLock(
                    PowerManager.SCREEN_BRIGHT_WAKE_LOCK or PowerManager.ACQUIRE_CAUSES_WAKEUP,
                    "vesper:wake_screen"
                )
                wl.acquire(6000L)
            }
        }
    }

    private fun openVesperUi(promptExtra: String? = null) {
        wakeDisplayBriefly()
        val intent = Intent(context, MainActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
            if (!promptExtra.isNullOrBlank()) putExtra("vesper_voice_prompt", promptExtra)
        }
        runCatching { context.startActivity(intent) }
    }

    private fun requireAccessibility(action: (VesperAccessibilityService) -> Boolean, okMsg: String): ExecResult {
        val acc = VesperAccessibilityService.instance
            ?: return ExecResult("Enable VESPER Accessibility Service in Settings to control navigation gestures.")
        val ok = runCatching { action(acc) }.getOrDefault(false)
        return ExecResult(if (ok) okMsg else "Could not perform that gesture right now.")
    }

    private fun launchAppByName(spokenName: String): ExecResult {
        val target = spokenName.lowercase(Locale.ROOT).replace(Regex("[^a-z0-9 ]"), "").trim()
        if (target.isEmpty()) return ExecResult("Which app should I open?")
        if (target.contains("vesper")) {
            openVesperUi()
            return ExecResult("Opening VESPER.")
        }

        // Fast aliases for popular apps
        val aliasPkg = when {
            target.contains("whatsapp") -> "com.whatsapp"
            target.contains("youtube music") -> "com.google.android.apps.youtube.music"
            target.contains("youtube") -> "com.google.android.youtube"
            target.contains("instagram") -> "com.instagram.android"
            target.contains("telegram") -> "org.telegram.messenger"
            target.contains("chrome") -> "com.android.chrome"
            target.contains("spotify") -> "com.spotify.music"
            target.contains("maps") -> "com.google.android.apps.maps"
            target.contains("camera") -> "com.android.camera"
            target.contains("settings") -> "com.android.settings"
            target.contains("termux") -> "com.termux"
            target.contains("bgmi") || target.contains("battlegrounds") -> "com.pubg.imobile"
            else -> null
        }

        val pm = context.packageManager
        if (aliasPkg != null) {
            val launch = pm.getLaunchIntentForPackage(aliasPkg)
            if (launch != null) {
                wakeDisplayBriefly()
                launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                context.startActivity(launch)
                return ExecResult("Opening $spokenName.")
            }
        }

        // Search all launchable apps by display label
        val mainIntent = Intent(Intent.ACTION_MAIN, null).addCategory(Intent.CATEGORY_LAUNCHER)
        val apps = pm.queryIntentActivities(mainIntent, 0)
        val match = apps.firstOrNull { ri ->
            val label = ri.loadLabel(pm).toString().lowercase(Locale.ROOT)
            label == target || label.contains(target) || target.contains(label)
        }
        if (match != null) {
            val launch = pm.getLaunchIntentForPackage(match.activityInfo.packageName)
            if (launch != null) {
                wakeDisplayBriefly()
                launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                context.startActivity(launch)
                return ExecResult("Opening ${match.loadLabel(pm)}.")
            }
        }
        return ExecResult("I couldn't find an app named $spokenName.")
    }

    private fun executeSync(raw: String): ExecResult {
        val text = raw.trim()
        val low = text.lowercase(Locale.ROOT)

        // 1. Navigation Gestures (Works on ANY screen!)
        if (Regex("""^(go\s+)?back$|^navigate\s+back$|^press\s+back$""").containsMatchIn(low)) {
            return requireAccessibility({ it.goBack() }, "Going back.")
        }
        if (Regex("""^(go\s+)?home(\s+screen)?$|^navigate\s+home$""").containsMatchIn(low)) {
            return requireAccessibility({ it.goHome() }, "Going to home screen.")
        }
        if (Regex("""^(open\s+)?(recents?|recent\s+apps?|app\s+switcher)$""").containsMatchIn(low)) {
            return requireAccessibility({ it.openRecents() }, "Opening recent apps.")
        }
        if (Regex("""^(open|show|pull\s+down)\s+notifications?(\s+shade)?$""").containsMatchIn(low)) {
            return requireAccessibility({ it.openNotifications() }, "Opening notifications.")
        }
        if (Regex("""^(open|show)\s+(quick\s+settings|control\s+cent(er|re))$""").containsMatchIn(low)) {
            return requireAccessibility({ it.openQuickSettings() }, "Opening quick settings.")
        }
        if (Regex("""^lock(\s+the)?\s+(screen|phone|device)$""").containsMatchIn(low)) {
            return requireAccessibility({ it.lockScreen() }, "Locking screen.")
        }
        if (Regex("""^(take\s+a?\s*)?screenshot$""").containsMatchIn(low)) {
            return requireAccessibility({ it.takeScreenshotAction() }, "Screenshot taken.")
        }
        if (Regex("""^(open\s+)?power\s+menu$""").containsMatchIn(low)) {
            return requireAccessibility({ it.openPowerMenu() }, "Opening power menu.")
        }
        if (Regex("""^(toggle\s+|open\s+)?split\s+screen$""").containsMatchIn(low)) {
            return requireAccessibility({ it.toggleSplitScreen() }, "Toggling split screen.")
        }

        // 2. Touch, Scroll, Swipe, Tap & Type Gestures
        if (Regex("""^(scroll\s+down|swipe\s+up|next\s+(reel|short|video|post))$""").containsMatchIn(low)) {
            return requireAccessibility({ it.scrollDown() }, "Scrolling down.")
        }
        if (Regex("""^(scroll\s+up|swipe\s+down|previous\s+(reel|short|video|post))$""").containsMatchIn(low)) {
            return requireAccessibility({ it.scrollUp() }, "Scrolling up.")
        }
        if (Regex("""^swipe\s+left$""").containsMatchIn(low)) {
            return requireAccessibility({ it.swipeLeft() }, "Swiping left.")
        }
        if (Regex("""^swipe\s+right$""").containsMatchIn(low)) {
            return requireAccessibility({ it.swipeRight() }, "Swiping right.")
        }
        val mTap = Regex("""^(?:tap|click|press)\s+(?:on\s+)?(.+)$""", RegexOption.IGNORE_CASE).find(text)
        if (mTap != null) {
            val target = mTap.groupValues[1].trim()
            return requireAccessibility({ it.findAndClickByText(target) }, "Tapped $target.")
        }
        val mType = Regex("""^type\s+(.+)$""", RegexOption.IGNORE_CASE).find(text)
        if (mType != null) {
            val content = mType.groupValues[1].trim()
            return requireAccessibility({ it.typeIntoFocusedField(content) }, "Typed $content.")
        }

        // 3. Device Hardware Controls
        if (Regex("""(flashlight|torch).*on|turn\s+on.*(flashlight|torch)""").containsMatchIn(low)) {
            runCatching { controls.setFlashlight(true) }
            return ExecResult("Flashlight on.")
        }
        if (Regex("""(flashlight|torch).*off|turn\s+off.*(flashlight|torch)""").containsMatchIn(low)) {
            runCatching { controls.setFlashlight(false) }
            return ExecResult("Flashlight off.")
        }
        if (Regex("""(do\s+not\s+disturb|dnd).*on|enable.*(do\s+not\s+disturb|dnd)""").containsMatchIn(low)) {
            runCatching { controls.setDoNotDisturb(true) }
            return ExecResult("Do Not Disturb enabled.")
        }
        if (Regex("""(do\s+not\s+disturb|dnd).*off|disable.*(do\s+not\s+disturb|dnd)""").containsMatchIn(low)) {
            runCatching { controls.setDoNotDisturb(false) }
            return ExecResult("Do Not Disturb disabled.")
        }
        val mVolPct = Regex("""volume\s+(?:to\s+)?(\d{1,3})\s*%?""").find(low)
        if (mVolPct != null) {
            val pct = mVolPct.groupValues[1].toIntOrNull()?.coerceIn(0, 100) ?: 50
            runCatching { controls.setVolumePercent(pct) }
            return ExecResult("Volume set to $pct percent.")
        }
        if (Regex("""volume\s+up|increase\s+volume|louder""").containsMatchIn(low)) {
            val am = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
            am.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_RAISE, AudioManager.FLAG_SHOW_UI)
            return ExecResult("Volume increased.")
        }
        if (Regex("""volume\s+down|decrease\s+volume|lower\s+volume|quieter""").containsMatchIn(low)) {
            val am = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
            am.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_LOWER, AudioManager.FLAG_SHOW_UI)
            return ExecResult("Volume decreased.")
        }
        if (Regex("""^mute(\s+volume)?$""").containsMatchIn(low)) {
            runCatching { controls.setVolumePercent(0) }
            return ExecResult("Muted.")
        }

        // 4. Open Apps, Music, Maps, Timer, Time, 3D Studio
        val mOpen = Regex("""^(?:open|launch|start)\s+(.+)$""", RegexOption.IGNORE_CASE).find(text)
        if (mOpen != null) {
            return launchAppByName(mOpen.groupValues[1].trim())
        }
        val mPlay = Regex("""^play\s+(.+?)(?:\s+on\s+(spotify|youtube|youtube music))?$""", RegexOption.IGNORE_CASE).find(text)
        if (mPlay != null) {
            val song = mPlay.groupValues[1].trim()
            val app = mPlay.groupValues[2].ifBlank { "spotify" }
            wakeDisplayBriefly()
            runCatching { controls.playMusic(song, app) }
            return ExecResult("Playing $song on $app.")
        }
        val mNav = Regex("""^(?:navigate|directions?)\s+to\s+(.+)$""", RegexOption.IGNORE_CASE).find(text)
        if (mNav != null) {
            val dest = mNav.groupValues[1].trim()
            wakeDisplayBriefly()
            runCatching { controls.navigateTo(dest) }
            return ExecResult("Starting navigation to $dest.")
        }
        val mTimer = Regex("""set\s+(?:a\s+)?timer\s+(?:for\s+)?(\d+)\s*(second|seconds|sec|minute|minutes|min)""").find(low)
        if (mTimer != null) {
            val amt = mTimer.groupValues[1].toIntOrNull() ?: 1
            val secs = if (mTimer.groupValues[2].startsWith("min")) amt * 60 else amt
            runCatching { controls.setTimer(secs, "VESPER Timer") }
            return ExecResult("Timer set for $amt ${mTimer.groupValues[2]}.")
        }
        if (Regex("""what('?s| is)\s+the\s+time|tell\s+me\s+the\s+time|current\s+time""").containsMatchIn(low)) {
            val now = SimpleDateFormat("h:mm a", Locale.getDefault()).format(Date())
            return ExecResult("It is $now.")
        }
        if (Regex("""(open|show)\s+(trading|trade|market|charts?)|(check|analyze|analyse|signal\s+for|buy\s+or\s+sell)\s+""").containsMatchIn(low)) {
            openVesperUi(text)
            return ExecResult("Opening VESPER AI Trading Terminal.")
        }
        if (Regex("""3d\s+|original\s+realistic|explode\s+view|blueprint\s+mode""").containsMatchIn(low)) {
            openVesperUi(text)
            return ExecResult("Opening VESPER 3D Studio.")
        }
        if (Regex("""^(hi|hello|hey|good morning|good evening|good afternoon)[!.,\s]*$""").containsMatchIn(low)) {
            return ExecResult("Hello! VESPER is online and listening everywhere.")
        }

        // 5. General AI Question via Encrypted SecureApiVault (Works in background with NO app open!)
        return ExecResult(askBackgroundAi(text), handledLocally = false)
    }

    private fun askBackgroundAi(prompt: String): String {
        val keys = runCatching { JSONObject(vault.loadKeysJson()) }.getOrElse { JSONObject() }
        val sys = "You are VESPER OS v20 running always-on on Android. Give a clear, direct spoken answer in 1 to 3 concise sentences."

        val geminiKey = keys.optString("GEMINI_API_KEY", "").trim()
        if (geminiKey.isNotEmpty()) {
            val model = keys.optString("GEMINI_MODEL", "gemini-2.5-flash").ifBlank { "gemini-2.5-flash" }
            val url = "https://generativelanguage.googleapis.com/v1beta/models/${URLEncoder.encode(model, "UTF-8")}:generateContent?key=${URLEncoder.encode(geminiKey, "UTF-8")}"
            val payload = JSONObject()
                .put("systemInstruction", JSONObject().put("parts", JSONArray().put(JSONObject().put("text", sys))))
                .put("contents", JSONArray().put(JSONObject().put("role", "user").put("parts", JSONArray().put(JSONObject().put("text", prompt)))))
            val raw = vault.executeHttp(url, "POST", """{"Content-Type":"application/json"}""", payload.toString())
            val rj = JSONObject(raw)
            if (rj.optBoolean("ok")) {
                val reply = runCatching {
                    JSONObject(rj.optString("body"))
                        .getJSONArray("candidates").getJSONObject(0)
                        .getJSONObject("content").getJSONArray("parts").getJSONObject(0)
                        .getString("text")
                }.getOrNull()
                if (!reply.isNullOrBlank()) return reply.trim()
            }
        }

        val groqKey = keys.optString("GROQ_API_KEY", "").trim()
        if (groqKey.isNotEmpty()) {
            val model = keys.optString("GROQ_MODEL", "openai/gpt-oss-120b").ifBlank { "openai/gpt-oss-120b" }
            val reply = callOpenAiCompat("https://api.groq.com/openai/v1/chat/completions", groqKey, model, sys, prompt)
            if (!reply.isNullOrBlank()) return reply
        }

        val orKey = keys.optString("OPENROUTER_API_KEY", "").trim()
        if (orKey.isNotEmpty()) {
            val model = keys.optString("OPENROUTER_DEFAULT_MODEL", "openrouter/free").ifBlank { "openrouter/free" }
            val reply = callOpenAiCompat("https://openrouter.ai/api/v1/chat/completions", orKey, model, sys, prompt)
            if (!reply.isNullOrBlank()) return reply
        }

        val oaKey = keys.optString("OPENAI_API_KEY", "").trim()
        if (oaKey.isNotEmpty()) {
            val model = keys.optString("OPENAI_MODEL", "gpt-4o").ifBlank { "gpt-4o" }
            val reply = callOpenAiCompat("https://api.openai.com/v1/chat/completions", oaKey, model, sys, prompt)
            if (!reply.isNullOrBlank()) return reply
        }

        return "Add a free Gemini, Groq, or OpenRouter API key inside VESPER Settings to answer general questions from any screen."
    }

    private fun callOpenAiCompat(url: String, apiKey: String, model: String, sys: String, prompt: String): String? {
        val headers = JSONObject()
            .put("Authorization", "Bearer $apiKey")
            .put("Content-Type", "application/json")
        val body = JSONObject()
            .put("model", model)
            .put("messages", JSONArray()
                .put(JSONObject().put("role", "system").put("content", sys))
                .put(JSONObject().put("role", "user").put("content", prompt))
            )
        val raw = vault.executeHttp(url, "POST", headers.toString(), body.toString())
        val rj = JSONObject(raw)
        if (!rj.optBoolean("ok")) return null
        return runCatching {
            JSONObject(rj.optString("body"))
                .getJSONArray("choices").getJSONObject(0)
                .getJSONObject("message").getString("content").trim()
        }.getOrNull()
    }
}
