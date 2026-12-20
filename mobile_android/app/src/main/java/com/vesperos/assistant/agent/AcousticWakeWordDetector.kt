package com.vesperos.assistant.agent

import ai.onnxruntime.OnnxTensor
import ai.onnxruntime.OrtEnvironment
import ai.onnxruntime.OrtSession
import android.annotation.SuppressLint
import android.content.Context
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import java.nio.FloatBuffer
import kotlin.concurrent.thread

/**
 * Dedicated 16kHz PCM Acoustic Wake-Word Detector using ONNX Runtime on Android.
 * Drop any OpenWakeWord `.onnx` file into `app/src/main/assets/vesper_wake.onnx`.
 * Automatically falls back to OfflineWakeWordEngine if no custom .onnx asset is bundled.
 */
class AcousticWakeWordDetector(
    private val context: Context,
    private val onWakeDetected: () -> Unit
) {
    @Volatile private var running = false

    @SuppressLint("MissingPermission")
    fun start() {
        val modelBytes = runCatching { context.assets.open("vesper_wake.onnx").readBytes() }.getOrNull()
        if (modelBytes == null) {
            OfflineWakeWordEngine(context, "vesper") { onWakeDetected() }.startListening()
            return
        }
        val env = OrtEnvironment.getEnvironment()
        val session: OrtSession = env.createSession(modelBytes)
        val frameSize = 1280 // 80ms at 16kHz
        val recorder = AudioRecord(
            MediaRecorder.AudioSource.VOICE_RECOGNITION,
            16000,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT,
            frameSize * 4
        )
        running = true
        recorder.startRecording()
        thread(name = "VesperAcousticWake") {
            val pcm = ShortArray(frameSize)
            val floats = FloatArray(frameSize)
            while (running) {
                val read = recorder.read(pcm, 0, frameSize)
                if (read == frameSize) {
                    for (i in 0 until frameSize) floats[i] = pcm[i] / 32768.0f
                    val tensor = OnnxTensor.createTensor(env, FloatBuffer.wrap(floats), longArrayOf(1, frameSize.toLong()))
                    val out = session.run(mapOf(session.inputNames.first() to tensor))
                    val score = (out[0].value as? Array<FloatArray>)?.getOrNull(0)?.getOrNull(0) ?: 0f
                    tensor.close()
                    out.close()
                    if (score > 0.55f) onWakeDetected()
                }
            }
            recorder.stop()
            recorder.release()
            session.close()
        }
    }

    fun stop() { running = false }
}
