"""VESPER OS v16 — Tamper-Evident Cryptographic SHA-256 Hash-Chain Audit Ledger (SQLite Offline)."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict


class CryptographicAuditLedger:
    """Records every approved action in a verifiable SHA-256 hash chain."""

    GENESIS_HASH = "0" * 64

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_blocks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    entry_hash TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _compute_hash(ts: str, action_type: str, payload_json: str, prev_hash: str) -> str:
        raw = f"{prev_hash}|{ts}|{action_type}|{payload_json}".encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def record(self, action_type: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        ts = datetime.now(timezone.utc).isoformat()
        pjson = json.dumps(payload, sort_keys=True)
        with sqlite3.connect(self.db_path) as conn:
            last = conn.execute("SELECT entry_hash FROM audit_blocks ORDER BY id DESC LIMIT 1").fetchone()
            prev_hash = last[0] if last else self.GENESIS_HASH
            entry_hash = self._compute_hash(ts, action_type, pjson, prev_hash)
            cur = conn.execute(
                "INSERT INTO audit_blocks (timestamp, action_type, payload_json, prev_hash, entry_hash) VALUES (?, ?, ?, ?, ?)",
                (ts, action_type, pjson, prev_hash, entry_hash),
            )
            block_id = cur.lastrowid
        return {"block_id": block_id, "action_type": action_type, "entry_hash": entry_hash, "prev_hash": prev_hash}

    def verify_chain(self) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute("SELECT id, timestamp, action_type, payload_json, prev_hash, entry_hash FROM audit_blocks ORDER BY id ASC").fetchall()
        expected_prev = self.GENESIS_HASH
        for bid, ts, act, pjson, prev_h, entry_h in rows:
            if prev_h != expected_prev:
                return {"intact": False, "blocks_checked": len(rows), "tampered_block_id": bid, "reason": "Broken prev_hash link"}
            calc = self._compute_hash(ts, act, pjson, prev_h)
            if calc != entry_h:
                return {"intact": False, "blocks_checked": len(rows), "tampered_block_id": bid, "reason": "Hash mismatch"}
            expected_prev = entry_h
        return {"intact": True, "blocks_checked": len(rows), "head_hash": expected_prev}
