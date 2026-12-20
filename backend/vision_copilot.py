"""VESPER OS v11 — Live Screen & Camera Vision Co-Pilot (Windows Screen + Android Camera Stream)."""

from __future__ import annotations

import base64
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, Optional


class VisionCoPilot:
    """Streams low-FPS frames to local Ollama vision models with offline change-detection fallback."""

    def __init__(self, ollama_url: str = "http://127.0.0.1:11434", vision_model: str = "qwen2.5-vl") -> None:
        self.ollama_url = ollama_url.rstrip("/")
        self.vision_model = vision_model
        self.last_frame_hash: Optional[str] = None
        self.frame_count: int = 0

    def analyze_frame(self, frame_b64: str, prompt: str = "Describe what is on screen and flag any errors.", source: str = "camera") -> Dict[str, Any]:
        raw = base64.b64decode(frame_b64.split(",")[-1]) if frame_b64 else b""
        fhash = hashlib.sha256(raw).hexdigest()[:16]
        changed = fhash != self.last_frame_hash
        self.last_frame_hash = fhash
        self.frame_count += 1

        # Try local Ollama multimodal vision model first
        try:
            payload = json.dumps({
                "model": self.vision_model,
                "prompt": prompt,
                "images": [frame_b64.split(",")[-1]],
                "stream": False,
            }).encode("utf-8")
            req = urllib.request.Request(
                f"{self.ollama_url}/api/generate",
                data=payload,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return {
                    "engine": f"ollama:{self.vision_model}",
                    "source": source,
                    "frame_number": self.frame_count,
                    "scene_changed": changed,
                    "analysis": data.get("response", "").strip(),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
        except Exception:
            return {
                "engine": "offline_frame_monitor",
                "source": source,
                "frame_number": self.frame_count,
                "frame_bytes": len(raw),
                "frame_hash": fhash,
                "scene_changed": changed,
                "analysis": (
                    f"Captured {source} frame #{self.frame_count} ({len(raw)} bytes, "
                    f"{'scene changed' if changed else 'static scene'}). "
                    f"Start Ollama with `{self.vision_model}` or `llava` for live visual reasoning."
                ),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

    def capture_windows_screen_b64(self) -> Optional[str]:
        """Captures current Windows desktop frame if Pillow ImageGrab is installed."""
        try:
            from io import BytesIO
            from PIL import ImageGrab  # type: ignore

            img = ImageGrab.grab()
            img.thumbnail((960, 540))
            buf = BytesIO()
            img.save(buf, format="JPEG", quality=65)
            return base64.b64encode(buf.getvalue()).decode("ascii")
        except Exception:
            return None
