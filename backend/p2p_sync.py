"""VESPER OS v10 — Encrypted P2P Sync Engine (Windows Hub <-> Android Phone over LAN/WireGuard)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from datetime import datetime, timezone
from typing import Any, Dict


class EncryptedP2PSync:
    """Packs and verifies HMAC-SHA256 authenticated, encrypted delta bundles without any cloud server."""

    def __init__(self, secret_key: str) -> None:
        self.key = hashlib.sha256((secret_key or "vesper-local-sync-key").encode("utf-8")).digest()

    def _keystream(self, nonce: bytes, length: int) -> bytes:
        out = bytearray()
        counter = 0
        while len(out) < length:
            block = hashlib.sha256(self.key + nonce + counter.to_bytes(4, "big")).digest()
            out.extend(block)
            counter += 1
        return bytes(out[:length])

    def encrypt_bundle(self, device_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        raw = json.dumps({
            "device_id": device_id,
            "synced_at": datetime.now(timezone.utc).isoformat(),
            "payload": payload,
        }).encode("utf-8")
        nonce = os.urandom(16)
        ks = self._keystream(nonce, len(raw))
        cipher = bytes(a ^ b for a, b in zip(raw, ks))
        tag = hmac.new(self.key, nonce + cipher, hashlib.sha256).hexdigest()
        return {
            "version": "vesper-sync-v10",
            "nonce_b64": base64.b64encode(nonce).decode("ascii"),
            "ciphertext_b64": base64.b64encode(cipher).decode("ascii"),
            "hmac_sha256": tag,
        }

    def decrypt_bundle(self, envelope: Dict[str, Any]) -> Dict[str, Any]:
        nonce = base64.b64decode(envelope["nonce_b64"])
        cipher = base64.b64decode(envelope["ciphertext_b64"])
        expected_tag = hmac.new(self.key, nonce + cipher, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected_tag, envelope.get("hmac_sha256", "")):
            raise ValueError("Sync bundle HMAC verification failed — invalid pairing key or tampered payload.")
        ks = self._keystream(nonce, len(cipher))
        raw = bytes(a ^ b for a, b in zip(cipher, ks))
        return json.loads(raw.decode("utf-8"))
