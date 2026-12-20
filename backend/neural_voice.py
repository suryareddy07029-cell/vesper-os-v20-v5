"""Offline-First Neural Voice Engine (pyttsx3 / Kokoro-ONNX / Edge-TTS -> WAV/MP3 stream)."""

from pathlib import Path
import tempfile
from typing import Dict, Optional
import uuid

from backend.config import settings


class NeuralVoiceEngine:
    def __init__(self):
        self.audio_dir = settings.DATA_DIR / "tts_cache"
        self.audio_dir.mkdir(parents=True, exist_ok=True)

    def get_voice_profile(self) -> Dict[str, str]:
        return {
            "engine": settings.VOICE_ENGINE,
            "voice_name": settings.VOICE_NAME,
            "offline_capable": str(settings.VOICE_ENGINE in ("pyttsx3_offline", "kokoro_local", "browser")).lower(),
        }

    async def synthesize(self, text: str) -> Optional[Path]:
        """Generate spoken audio locally (offline-first). Returns path to audio file or None for browser TTS."""
        if not text.strip():
            return None

        # 1. Offline local TTS via pyttsx3 (works on Windows SAPI5, macOS NSSpeech, Linux espeak)
        if settings.VOICE_ENGINE == "pyttsx3_offline":
            try:
                import pyttsx3  # type: ignore
                out_path = self.audio_dir / f"vesper_{uuid.uuid4().hex[:8]}.wav"
                eng = pyttsx3.init()
                eng.setProperty("rate", 178)
                eng.save_to_file(text, str(out_path))
                eng.runAndWait()
                if out_path.exists() and out_path.stat().st_size > 0:
                    return out_path
            except Exception:
                return None

        # 2. Online neural fallback via edge-tts
        if settings.VOICE_ENGINE == "edge_tts":
            try:
                import edge_tts  # type: ignore
                out_path = self.audio_dir / f"vesper_{uuid.uuid4().hex[:8]}.mp3"
                comm = edge_tts.Communicate(text, settings.VOICE_NAME)
                await comm.save(str(out_path))
                return out_path
            except Exception:
                return None

        return None
