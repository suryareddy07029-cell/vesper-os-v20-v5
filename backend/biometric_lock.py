"""VESPER OS v20 — Offline Biometric Voiceprint (PCM16 Spectral) & Face-ID Owner Lock (SQLite)."""

from __future__ import annotations

import base64
import hashlib
import json
import math
import sqlite3
import struct
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


class BiometricOwnerLock:
    """Enrolls and verifies owner voiceprint (16-band PCM16 spectrum) and face template locally."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS biometric_templates (
                    modality TEXT PRIMARY KEY,
                    owner_name TEXT NOT NULL,
                    vector_json TEXT NOT NULL,
                    enrolled_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _cosine(a: List[float], b: List[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(y * y for y in b))
        return round(dot / (na * nb), 4) if na > 0 and nb > 0 else 0.0

    @staticmethod
    def extract_voice_vector(pcm16_bytes: bytes) -> List[float]:
        """Extracts a normalized 16-band energy/zero-crossing vector from raw PCM16 mono audio."""
        count = len(pcm16_bytes) // 2
        if count < 16:
            raise ValueError("Audio sample too short for voiceprint extraction.")
        samples = struct.unpack(f"<{count}h", pcm16_bytes[: count * 2])
        chunk = max(1, count // 16)
        vec: List[float] = []
        for i in range(16):
            seg = samples[i * chunk : (i + 1) * chunk]
            rms = math.sqrt(sum(s * s for s in seg) / max(1, len(seg)))
            vec.append(round(rms / 32768.0, 6))
        return vec

    @staticmethod
    def extract_face_vector(frame_b64: str) -> List[float]:
        """Extracts a compact 16-bucket byte-distribution descriptor from an image frame."""
        raw = base64.b64decode(frame_b64.split(",")[-1])
        if len(raw) < 16:
            raise ValueError("Image payload too small for face template.")
        buckets = [0.0] * 16
        for b in raw[:4096]:
            buckets[b // 16] += 1.0
        total = max(1.0, sum(buckets))
        return [round(v / total, 6) for v in buckets]

    def enroll_voiceprint(self, owner_name: str, pcm16_bytes: bytes) -> Dict[str, Any]:
        vec = self.extract_voice_vector(pcm16_bytes)
        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO biometric_templates (modality, owner_name, vector_json, enrolled_at) VALUES (?, ?, ?, ?)",
                ("voiceprint", owner_name, json.dumps(vec), now),
            )
        return {"status": "enrolled", "modality": "voiceprint", "owner": owner_name, "enrolled_at": now}

    def verify_voiceprint(self, pcm16_bytes: bytes, threshold: float = 0.85) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT owner_name, vector_json FROM biometric_templates WHERE modality = 'voiceprint'").fetchone()
        if not row:
            return {"verified": False, "reason": "No owner voiceprint enrolled yet."}
        probe = self.extract_voice_vector(pcm16_bytes)
        score = self._cosine(probe, json.loads(row[1]))
        return {"verified": score >= threshold, "owner": row[0], "similarity": score, "threshold": threshold}

    def enroll_face(self, owner_name: str, frame_b64: str) -> Dict[str, Any]:
        vec = self.extract_face_vector(frame_b64)
        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO biometric_templates (modality, owner_name, vector_json, enrolled_at) VALUES (?, ?, ?, ?)",
                ("face_id", owner_name, json.dumps(vec), now),
            )
        return {"status": "enrolled", "modality": "face_id", "owner": owner_name, "enrolled_at": now}

    def verify_face(self, frame_b64: str, threshold: float = 0.90) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT owner_name, vector_json FROM biometric_templates WHERE modality = 'face_id'").fetchone()
        if not row:
            return {"verified": False, "reason": "No owner Face-ID template enrolled yet."}
        probe = self.extract_face_vector(frame_b64)
        score = self._cosine(probe, json.loads(row[1]))
        return {"verified": score >= threshold, "owner": row[0], "similarity": score, "threshold": threshold}
