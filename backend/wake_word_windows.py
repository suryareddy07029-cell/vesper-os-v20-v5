"""Windows 10/11 Always-On Offline Acoustic Wake-Word Listener (OpenWakeWord + SoundDevice).

Run alongside the VESPER Hub on Windows:
    python -m backend.wake_word_windows
Listens to your Windows microphone 100% offline and triggers VESPER when the wake word fires.
"""

import httpx


def run_windows_wake_listener(hub_url: str = "http://127.0.0.1:8765", threshold: float = 0.55) -> None:
    try:
        import numpy as np  # type: ignore
        import sounddevice as sd  # type: ignore
        from openwakeword.model import Model  # type: ignore
    except ImportError:
        print("Install offline wake-word deps on Windows: pip install openwakeword sounddevice numpy")
        return

    oww = Model()
    print("VESPER Windows Offline Acoustic Wake-Word Listener active (16kHz PCM)...")

    def audio_callback(indata, frames, time_info, status):
        pcm = (indata[:, 0] * 32767).astype(np.int16)
        preds = oww.predict(pcm)
        for name, score in preds.items():
            if score >= threshold:
                print(f"[WAKE DETECTED] {name} ({score:.2f}) -> Waking VESPER Hub")
                try:
                    httpx.post(f"{hub_url}/api/chat", json={"message": "Vesper, turn on"}, timeout=3.0)
                except Exception:
                    pass

    with sd.InputStream(samplerate=16000, channels=1, blocksize=1280, callback=audio_callback):
        input("Press Enter to stop Windows wake-word listener...\n")


if __name__ == "__main__":
    run_windows_wake_listener()
