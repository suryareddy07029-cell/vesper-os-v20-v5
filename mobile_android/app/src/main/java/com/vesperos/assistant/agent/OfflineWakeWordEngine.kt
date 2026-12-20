package com.vesperos.assistant.agent

import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer

/**
 * Main-Looper safe Android Wake-Word Listener with automatic backoff.
 */
class OfflineWakeWordEngine(
    private val context: Context,
    private val wakeWord: String = "vesper",
    private val onCommandHeard: (String) -> Unit
) {
    private val handler = Handler(Looper.getMainLooper())
    private var recognizer: SpeechRecognizer? = null
    @Volatile private var active = false

    fun startListening() {
        active = true
        handler.post {
            if (!SpeechRecognizer.isRecognitionAvailable(context)) return@post
            recognizer = SpeechRecognizer.createSpeechRecognizer(context)
            val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, context.packageName)
                putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true)
            }
            recognizer?.setRecognitionListener(object : RecognitionListener {
                override fun onResults(results: Bundle?) {
                    val spoken = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()
                    if (spoken != null && spoken.lowercase().contains(wakeWord)) {
                        onCommandHeard(spoken)
                    }
                    if (active) handler.postDelayed({ runCatching { recognizer?.startListening(intent) } }, 450)
                }
                override fun onError(error: Int) {
                    if (active) handler.postDelayed({ runCatching { recognizer?.startListening(intent) } }, 1000)
                }
                override fun onReadyForSpeech(params: Bundle?) {}
                override fun onBeginningOfSpeech() {}
                override fun onRmsChanged(rmsdB: Float) {}
                override fun onBufferReceived(buffer: ByteArray?) {}
                override fun onEndOfSpeech() {}
                override fun onPartialResults(partialResults: Bundle?) {}
                override fun onEvent(eventType: Int, params: Bundle?) {}
            })
            runCatching { recognizer?.startListening(intent) }
        }
    }

    fun stop() {
        active = false
        handler.removeCallbacksAndMessages(null)
        handler.post {
            runCatching { recognizer?.destroy() }
            recognizer = null
        }
    }
}
