"""VESPER OS v13 — C-3PO Universal Script Detector & Multilingual Translation Bridge."""

from __future__ import annotations

from typing import Any, Dict


LANG_TTS_CODES = {
    "english": "en-US", "hindi": "hi-IN", "telugu": "te-IN", "tamil": "ta-IN",
    "spanish": "es-ES", "french": "fr-FR", "german": "de-DE", "japanese": "ja-JP",
    "korean": "ko-KR", "chinese": "zh-CN", "arabic": "ar-SA", "russian": "ru-RU",
    "portuguese": "pt-BR", "italian": "it-IT",
}

OFFLINE_PHRASES = {
    ("hello", "hindi"): "नमस्ते (Namaste)",
    ("hello", "telugu"): "నమస్కారం (Namaskaram)",
    ("hello", "tamil"): "வணக்கம் (Vanakkam)",
    ("hello", "spanish"): "Hola",
    ("hello", "french"): "Bonjour",
    ("hello", "japanese"): "こんにちは (Konnichiwa)",
    ("thank you", "hindi"): "धन्यवाद (Dhanyavaad)",
    ("thank you", "telugu"): "ధన్యవాదాలు (Dhanyavaadalu)",
    ("thank you", "spanish"): "Gracias",
    ("thank you", "japanese"): "ありがとうございます (Arigatou gozaimasu)",
}


class UniversalTranslator:
    """Detects Unicode scripts offline and translates via offline phrasebook or active LLM brain."""

    @staticmethod
    def detect_script(text: str) -> str:
        for ch in text:
            cp = ord(ch)
            if 0x0900 <= cp <= 0x097F:
                return "Devanagari (Hindi/Marathi/Sanskrit)"
            if 0x0C00 <= cp <= 0x0C7F:
                return "Telugu"
            if 0x0B80 <= cp <= 0x0BFF:
                return "Tamil"
            if 0x0600 <= cp <= 0x06FF:
                return "Arabic"
            if 0x3040 <= cp <= 0x30FF:
                return "Japanese (Kana)"
            if 0x4E00 <= cp <= 0x9FFF:
                return "CJK (Chinese/Japanese)"
            if 0x0400 <= cp <= 0x04FF:
                return "Cyrillic"
        return "Latin"

    async def translate(self, text: str, target_language: str, brain_engine: Any = None, brain_name: str = "ollama_local") -> Dict[str, Any]:
        tgt = target_language.lower().strip()
        script = self.detect_script(text)
        tts_code = LANG_TTS_CODES.get(tgt, "en-US")

        if (text.lower().strip(), tgt) in OFFLINE_PHRASES:
            return {
                "source_script": script,
                "target_language": target_language,
                "tts_code": tts_code,
                "translated": OFFLINE_PHRASES[(text.lower().strip(), tgt)],
                "engine": "offline_phrasebook",
            }

        if brain_engine is not None:
            try:
                resp = await brain_engine.generate(
                    brain_name,
                    f"Translate the following text accurately into {target_language}. Return ONLY the translation:\n{text}",
                    "You are a precise multilingual translator.",
                    [],
                )
                return {
                    "source_script": script,
                    "target_language": target_language,
                    "tts_code": tts_code,
                    "translated": resp.get("reply", "").strip(),
                    "engine": resp.get("provider", brain_name),
                }
            except Exception:
                pass

        return {
            "source_script": script,
            "target_language": target_language,
            "tts_code": tts_code,
            "translated": f"[{target_language} translation ready once Ollama/LLM is running] {text}",
            "engine": "offline_fallback",
        }
