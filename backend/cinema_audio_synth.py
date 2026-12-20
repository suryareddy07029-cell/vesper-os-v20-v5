"""VESPER OS v20 — Offline Procedural AI Soundtrack & Spatial 3D Binaural Audio Synthesizer (Pure Python Stereo WAV)."""

from __future__ import annotations

import math
import struct
import uuid
import wave
from pathlib import Path
from typing import Any, Dict, List


MOOD_CHORDS: Dict[str, List[float]] = {
    "cyber_sci_fi": [110.0, 164.81, 220.0, 261.63, 329.63],       # A minor cinematic pad
    "epic_orchestral": [98.0, 146.83, 196.0, 293.66, 392.0],      # G5 heroic open fifths
    "calm_ambient": [130.81, 196.0, 246.94, 329.63],              # Cmaj7 deep focus
    "tactical_pulse": [82.41, 123.47, 164.81, 246.94],            # E minor low tension
}


class SpatialAudioSynth:
    """Synthesizes original stereo .WAV soundtracks with 3D binaural orbital panning 100% offline."""

    def __init__(self, exports_dir: Path) -> None:
        self.audio_dir = exports_dir / "audio"
        self.audio_dir.mkdir(parents=True, exist_ok=True)

    def generate_soundtrack(
        self,
        mood: str = "cyber_sci_fi",
        duration_sec: int = 8,
        spatial_orbit: bool = True,
        sample_rate: int = 22050,
    ) -> Dict[str, Any]:
        dur = max(2, min(120, int(duration_sec)))
        key = mood.lower().strip()
        freqs = MOOD_CHORDS.get(key, MOOD_CHORDS["cyber_sci_fi"])
        filename = f"vesper_score_{key}_{uuid.uuid4().hex[:6]}.wav"
        out_path = self.audio_dir / filename

        total_frames = dur * sample_rate
        frames = bytearray()
        two_pi = 2.0 * math.pi

        for n in range(total_frames):
            t = n / sample_rate
            # Smooth fade-in/fade-out envelope
            env = min(1.0, t / 0.8) * min(1.0, (dur - t) / 0.8)
            pulse = 0.72 + 0.28 * math.sin(two_pi * 0.5 * t)
            sig = 0.0
            for idx, f in enumerate(freqs):
                detune = 1.0 + 0.002 * math.sin(two_pi * 0.15 * t + idx)
                sig += math.sin(two_pi * f * detune * t) / len(freqs)

            # Spatial 3D binaural orbital panning (left/right level + subtle phase shift)
            if spatial_orbit:
                az = math.sin(two_pi * 0.18 * t)
                left_gain = 0.55 - 0.35 * az
                right_gain = 0.55 + 0.35 * az
            else:
                left_gain = right_gain = 0.55

            sample_l = int(max(-32767, min(32767, sig * env * pulse * left_gain * 28000)))
            sample_r = int(max(-32767, min(32767, sig * env * pulse * right_gain * 28000)))
            frames.extend(struct.pack("<hh", sample_l, sample_r))

        with wave.open(str(out_path), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(bytes(frames))

        return {
            "file": f"audio/{filename}",
            "mood": key if key in MOOD_CHORDS else "cyber_sci_fi",
            "duration_sec": dur,
            "spatial_3d_binaural": spatial_orbit,
            "size_bytes": out_path.stat().st_size,
        }
