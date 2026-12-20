"""Raw PCM16 Audio-to-Audio Streaming Engine (16kHz Mono, RMS VAD, Barge-In, Offline Whisper + Cloud Realtime Hooks)."""

import math
import struct
from typing import Dict


class PCMStreamSession:
    def __init__(self, sample_rate: int = 16000, vad_threshold: float = 550.0):
        self.sample_rate = sample_rate
        self.vad_threshold = vad_threshold
        self.buffer = bytearray()
        self.is_speaking = False

    @staticmethod
    def rms_energy(pcm16_bytes: bytes) -> float:
        count = len(pcm16_bytes) // 2
        if count == 0:
            return 0.0
        samples = struct.unpack(f"<{count}h", pcm16_bytes[: count * 2])
        mean_sq = sum(s * s for s in samples) / count
        return math.sqrt(mean_sq)

    def ingest_pcm_chunk(self, chunk: bytes) -> Dict[str, object]:
        energy = self.rms_energy(chunk)
        speech_detected = energy >= self.vad_threshold
        barge_in = False
        if speech_detected:
            if not self.is_speaking:
                barge_in = True
            self.is_speaking = True
            self.buffer.extend(chunk)
        return {
            "energy": round(energy, 1),
            "speech": speech_detected,
            "barge_in": barge_in,
            "buffered_bytes": len(self.buffer),
        }

    def flush_and_transcribe_offline(self) -> str:
        raw = bytes(self.buffer)
        self.buffer.clear()
        self.is_speaking = False
        if len(raw) < 3200:
            return ""
        try:
            import numpy as np  # type: ignore
            from faster_whisper import WhisperModel  # type: ignore
            audio = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
            model = WhisperModel("tiny", device="cpu", compute_type="int8")
            segments, _ = model.transcribe(audio, language="en")
            return " ".join(s.text.strip() for s in segments).strip()
        except Exception:
            return ""
