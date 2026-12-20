package com.vesperos.assistant.agent

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.media.AudioAttributes
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.speech.tts.UtteranceProgressListener
import androidx.core.content.ContextCompat
import java.util.Locale
import java.util.UUID

/**
 * Native Android Voice & Wake-Word Manager for VESPER OS v20.
 * Fixes WebView's lack of Web Speech API by running Android's SpeechRecognizer + TextToSpeech
 * strictly on the Main Looper with wake-word detection, phonetic matching, barge-in, and backoff.
 */
class VesperVoiceManager(
    private val context: Context,
    private val onEvent: (type: String, payload: String) -> Unit
) {
    private val mainHandler = Handler(Looper.getMainLooper())
    private var recognizer: SpeechRecognizer? = null
    private var tts: TextToSpeech? = null
    private var ttsReady = false

    @Volatile private var wakeEnabled = true
    @Volatile private var isSpeaking = false
    @Volatile private var resumeCommandAfterTts = false
    @Volatile private var mode = MODE_IDLE
    @Volatile private var destroyed = false
    private var consecutiveErrors = 0
    private var lastPartialWakeAt = 0L

    companion object {
        private const val MODE_IDLE = 0
        private const val MODE_WAKE = 1
        private const val MODE_COMMAND = 2

        // Includes common STT phonetic variants of "Vesper" on Indian/US English models
        private val WAKE_REGEX = Regex(
            """\b(hey\s+|ok\s+|okay\s+|hi\s+)?(vesper|vespa|whisper|jasper|besper|westper|jarvis)\b[,:\s]*""",
            RegexOption.IGNORE_CASE
        )
    }

    init {
        initTts()
    }

    private fun initTts() {
        runCatching {
            tts = TextToSpeech(context.applicationContext) { status ->
                ttsReady = (status == TextToSpeech.SUCCESS)
                if (ttsReady) {
                    tts?.setAudioAttributes(
                        AudioAttributes.Builder()
                            .setUsage(AudioAttributes.USAGE_ASSISTANT)
                            .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                            .build()
                    )
                    tts?.language = Locale.getDefault()
                    tts?.setSpeechRate(1.03f)
                    tts?.setOnUtteranceProgressListener(object : UtteranceProgressListener() {
                        override fun onStart(utteranceId: String?) {
                            isSpeaking = true
                        }

                        override fun onDone(utteranceId: String?) {
                            onTtsFinished()
                        }

                        @Deprecated("Deprecated in Java")
                        override fun onError(utteranceId: String?) {
                            onTtsFinished()
                        }

                        override fun onError(utteranceId: String?, errorCode: Int) {
                            onTtsFinished()
                        }
                    })
                }
            }
        }
    }

    private fun onTtsFinished() {
        isSpeaking = false
        mainHandler.postDelayed({
            if (destroyed) return@postDelayed
            if (resumeCommandAfterTts) {
                resumeCommandAfterTts = false
                startCommandListening()
            } else if (wakeEnabled && mode != MODE_COMMAND) {
                startWakeListening()
            }
        }, 320)
    }

    fun isWakeEnabled(): Boolean = wakeEnabled

    fun setWakeEnabled(enabled: Boolean) {
        wakeEnabled = enabled
        mainHandler.post {
            if (enabled) {
                onEvent("wake_state", "on")
                if (!isSpeaking && mode == MODE_IDLE) {
                    startWakeListening()
                }
            } else {
                onEvent("wake_state", "off")
                if (mode == MODE_WAKE) {
                    stopListeningInternal()
                    onEvent("status", "WAKE PAUSED · Tap mic to talk")
                }
            }
        }
    }

    fun startWakeListening() {
        mainHandler.post {
            if (destroyed || !wakeEnabled || isSpeaking) return@post
            if (!hasMicPermission()) {
                onEvent("status", "Mic permission required for voice")
                return@post
            }
            mode = MODE_WAKE
            onEvent("wake_state", "on")
            onEvent("status", "LISTENING FOR 'VESPER'...")
            beginRecognizerSession(isCommand = false)
        }
    }

    fun startCommandListening() {
        mainHandler.post {
            if (destroyed) return@post
            if (!hasMicPermission()) {
                onEvent("status", "Grant Microphone permission to use voice")
                onEvent("error", "Microphone permission denied")
                return@post
            }
            stopSpeakingInternal()
            resumeCommandAfterTts = false
            mode = MODE_COMMAND
            onEvent("listening", "command")
            onEvent("status", "🎙️ LISTENING... SPEAK YOUR COMMAND")
            beginRecognizerSession(isCommand = true)
        }
    }

    fun stopListening() {
        mainHandler.post {
            resumeCommandAfterTts = false
            stopListeningInternal()
            onEvent("status", if (wakeEnabled) "WAKE READY" else "VOICE STOPPED")
        }
    }

    fun speak(text: String, langCode: String = "") {
        mainHandler.post {
            if (destroyed) return@post
            val clean = text
                .replace(Regex("[*`#_~]"), " ")
                .replace(Regex("\\s+"), " ")
                .trim()
                .take(700)
            if (clean.isEmpty()) return@post
            // Pause microphone while speaking so VESPER never triggers itself
            stopListeningInternal()
            if (!ttsReady || tts == null) {
                if (wakeEnabled) scheduleRestart(MODE_WAKE, 500)
                return@post
            }
            if (langCode.isNotBlank()) {
                runCatching { tts?.language = Locale.forLanguageTag(langCode) }
            }
            isSpeaking = true
            val uttId = "vesper_" + UUID.randomUUID().toString()
            tts?.speak(clean, TextToSpeech.QUEUE_FLUSH, null, uttId)
        }
    }

    fun stopSpeaking() {
        mainHandler.post {
            stopSpeakingInternal()
            if (wakeEnabled && mode == MODE_IDLE) {
                scheduleRestart(MODE_WAKE, 350)
            }
        }
    }

    private fun stopSpeakingInternal() {
        isSpeaking = false
        runCatching { tts?.stop() }
    }

    private fun hasMicPermission(): Boolean {
        return ContextCompat.checkSelfPermission(context, Manifest.permission.RECORD_AUDIO) ==
            PackageManager.PERMISSION_GRANTED
    }

    private fun ensureRecognizer(): SpeechRecognizer? {
        if (recognizer != null) return recognizer
        val available = SpeechRecognizer.isRecognitionAvailable(context)
        val created = when {
            available -> runCatching { SpeechRecognizer.createSpeechRecognizer(context) }.getOrNull()
            Build.VERSION.SDK_INT >= Build.VERSION_CODES.S &&
                SpeechRecognizer.isOnDeviceRecognitionAvailable(context) ->
                runCatching { SpeechRecognizer.createOnDeviceSpeechRecognizer(context) }.getOrNull()
            else -> null
        }
        if (created == null) {
            onEvent("status", "No Speech Service found — enable Google Speech in Android Settings")
            return null
        }
        created.setRecognitionListener(object : RecognitionListener {
            override fun onReadyForSpeech(params: Bundle?) {
                consecutiveErrors = 0
                if (mode == MODE_COMMAND) {
                    onEvent("status", "🎙️ LISTENING NOW...")
                }
            }

            override fun onBeginningOfSpeech() {
                if (mode == MODE_COMMAND) {
                    onEvent("status", "🎙️ HEARING SPEECH...")
                }
            }

            override fun onRmsChanged(rmsdB: Float) {
                if (mode == MODE_COMMAND || rmsdB > 4f) {
                    onEvent("rms", rmsdB.coerceIn(0f, 12f).toString())
                }
            }

            override fun onBufferReceived(buffer: ByteArray?) {}

            override fun onEndOfSpeech() {
                if (mode == MODE_COMMAND) {
                    onEvent("status", "⚡ PROCESSING VOICE...")
                }
            }

            override fun onPartialResults(partialResults: Bundle?) {
                val partial = partialResults
                    ?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
                    ?.firstOrNull()
                    ?.trim()
                    ?: return
                if (partial.isEmpty()) return

                if (mode == MODE_COMMAND) {
                    onEvent("partial", partial)
                } else if (mode == MODE_WAKE) {
                    // Quick wake feedback on partial match if user just called "Vesper"
                    val now = System.currentTimeMillis()
                    if (WAKE_REGEX.containsMatchIn(partial) && now - lastPartialWakeAt > 2500L) {
                        lastPartialWakeAt = now
                        onEvent("partial", "Heard: $partial")
                    }
                }
            }

            override fun onResults(results: Bundle?) {
                consecutiveErrors = 0
                val candidates = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION) ?: arrayListOf()
                val best = candidates.firstOrNull()?.trim() ?: ""

                if (mode == MODE_COMMAND) {
                    mode = MODE_IDLE
                    if (best.isNotEmpty()) {
                        val stripped = stripWakeWord(best).ifEmpty { best }
                        onEvent("command", stripped)
                    } else {
                        onEvent("status", "Didn't catch that — tap mic or say Vesper")
                        if (wakeEnabled) scheduleRestart(MODE_WAKE, 500)
                    }
                    return
                }

                if (mode == MODE_WAKE) {
                    val matched = candidates.firstOrNull { WAKE_REGEX.containsMatchIn(it) }
                    if (matched != null) {
                        val afterWake = stripWakeWord(matched)
                        mode = MODE_IDLE
                        onEvent("wake", matched)
                        if (afterWake.length >= 2) {
                            // User said "Vesper, <command>" in one sentence!
                            onEvent("command", afterWake)
                        } else {
                            // User just called "Vesper" — reply aloud & listen for command
                            resumeCommandAfterTts = true
                            onEvent("status", "⚡ VESPER AWAKE — LISTENING...")
                            speak("Yes, I'm listening.")
                        }
                    } else if (wakeEnabled) {
                        scheduleRestart(MODE_WAKE, 350)
                    }
                }
            }

            override fun onError(error: Int) {
                consecutiveErrors++
                val prevMode = mode
                if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) {
                    mode = MODE_IDLE
                    onEvent("status", "Microphone permission required")
                    return
                }
                if (error == SpeechRecognizer.ERROR_CLIENT || error == SpeechRecognizer.ERROR_RECOGNIZER_BUSY) {
                    recreateRecognizer()
                }
                if (prevMode == MODE_COMMAND) {
                    mode = MODE_IDLE
                    val msg = when (error) {
                        SpeechRecognizer.ERROR_NO_MATCH, SpeechRecognizer.ERROR_SPEECH_TIMEOUT ->
                            "No speech heard — tap mic or say Vesper"
                        SpeechRecognizer.ERROR_NETWORK, SpeechRecognizer.ERROR_NETWORK_TIMEOUT ->
                            "Voice needs internet or Google offline voice pack"
                        else -> "Voice standby (code $error) — tap mic to retry"
                    }
                    onEvent("status", msg)
                    if (wakeEnabled) scheduleRestart(MODE_WAKE, 900)
                } else if (prevMode == MODE_WAKE && wakeEnabled && !isSpeaking) {
                    val delay = (600L * consecutiveErrors.coerceAtMost(5)).coerceAtMost(3000L)
                    scheduleRestart(MODE_WAKE, delay)
                }
            }

            override fun onEvent(eventType: Int, params: Bundle?) {}
        })
        recognizer = created
        return created
    }

    private fun stripWakeWord(input: String): String {
        val m = WAKE_REGEX.find(input) ?: return input.trim()
        return input.substring(m.range.last + 1).trim()
    }

    private fun beginRecognizerSession(isCommand: Boolean) {
        mainHandler.removeCallbacksAndMessages(null)
        val rec = ensureRecognizer() ?: return
        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, context.packageName)
            putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
            putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 5)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, Locale.getDefault().toLanguageTag())
            if (isCommand) {
                putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, 1800L)
                putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_POSSIBLY_COMPLETE_SILENCE_LENGTH_MILLIS, 1500L)
            } else {
                putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, 1200L)
                putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_MINIMUM_LENGTH_MILLIS, 1500L)
            }
        }
        runCatching {
            rec.cancel()
            rec.startListening(intent)
        }.onFailure {
            recreateRecognizer()
            if (wakeEnabled && !isCommand) scheduleRestart(MODE_WAKE, 1200)
        }
    }

    private fun scheduleRestart(targetMode: Int, delayMs: Long) {
        mainHandler.removeCallbacksAndMessages(null)
        mainHandler.postDelayed({
            if (destroyed || isSpeaking) return@postDelayed
            if (targetMode == MODE_WAKE && wakeEnabled) {
                startWakeListening()
            } else if (targetMode == MODE_COMMAND) {
                startCommandListening()
            }
        }, delayMs)
    }

    private fun stopListeningInternal() {
        mainHandler.removeCallbacksAndMessages(null)
        mode = MODE_IDLE
        runCatching { recognizer?.cancel() }
    }

    private fun recreateRecognizer() {
        runCatching { recognizer?.destroy() }
        recognizer = null
    }

    fun onHostPause() {
        stopListeningInternal()
    }

    fun onHostResume() {
        if (!destroyed && wakeEnabled && !isSpeaking && hasMicPermission()) {
            scheduleRestart(MODE_WAKE, 500)
        }
    }

    fun destroy() {
        destroyed = true
        mainHandler.removeCallbacksAndMessages(null)
        runCatching { recognizer?.destroy() }
        recognizer = null
        runCatching {
            tts?.stop()
            tts?.shutdown()
        }
        tts = null
    }
}
