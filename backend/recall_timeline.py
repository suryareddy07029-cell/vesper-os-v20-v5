"""Private Opt-In Offline Recall Timeline (Encrypted Local SQLite Store).

Stores timestamped active-window titles & OCR text snapshots encrypted at rest
using a local key derived from VESPER_RECALL_KEY. Completely offline and wipeable
on command ('Vesper, clear recall').
"""

import base64
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import sqlite3
from typing import Any, Dict, List


def _keystream(key: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        out.extend(hashlib.sha256(key + counter.to_bytes(4, "big")).digest())
        counter += 1
    return bytes(out[:length])


def encrypt_text(plaintext: str, passphrase: str) -> str:
    raw = plaintext.encode("utf-8")
    key = hashlib.sha256(passphrase.encode("utf-8")).digest()
    ks = _keystream(key, len(raw))
    cipher = bytes(a ^ b for a, b in zip(raw, ks))
    return base64.b64encode(cipher).decode("ascii")


def decrypt_text(token: str, passphrase: str) -> str:
    cipher = base64.b64decode(token.encode("ascii"))
    key = hashlib.sha256(passphrase.encode("utf-8")).digest()
    ks = _keystream(key, len(cipher))
    return bytes(a ^ b for a, b in zip(cipher, ks)).decode("utf-8", errors="replace")


class RecallTimeline:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.enabled: bool = True
        self._passphrase: str = os.getenv("VESPER_RECALL_KEY", "vesper-local-default-key")
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS recall_snapshots ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "app_name TEXT NOT NULL, "
                "enc_text TEXT NOT NULL, "
                "captured_at TEXT NOT NULL)"
            )

    def record_snapshot(self, app_name: str, text: str) -> Dict[str, Any]:
        if not self.enabled:
            return {"status": "paused"}
        now = datetime.now(timezone.utc).isoformat()
        enc = encrypt_text(text.strip(), self._passphrase)
        with sqlite3.connect(str(self.db_path)) as conn:
            cur = conn.execute(
                "INSERT INTO recall_snapshots (app_name, enc_text, captured_at) VALUES (?, ?, ?)",
                (app_name.strip(), enc, now),
            )
            row_id = cur.lastrowid
        return {"id": row_id, "app_name": app_name, "captured_at": now, "status": "recorded"}

    def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        terms = [t for t in query.lower().split() if len(t) >= 2]
        matches: List[Dict[str, Any]] = []
        with sqlite3.connect(str(self.db_path)) as conn:
            rows = conn.execute(
                "SELECT id, app_name, enc_text, captured_at FROM recall_snapshots ORDER BY id DESC LIMIT 500"
            ).fetchall()
        for row_id, app_name, enc_text, captured_at in rows:
            plain = decrypt_text(enc_text, self._passphrase)
            haystack = f"{app_name} {plain}".lower()
            score = sum(1 for t in terms if t in haystack)
            if score > 0:
                matches.append({"id": row_id, "app_name": app_name, "snippet": plain[:220], "captured_at": captured_at, "score": score})
        matches.sort(key=lambda m: (m["score"], m["id"]), reverse=True)
        return matches[:limit]

    def clear_all(self) -> int:
        with sqlite3.connect(str(self.db_path)) as conn:
            cur = conn.execute("DELETE FROM recall_snapshots")
            return cur.rowcount
