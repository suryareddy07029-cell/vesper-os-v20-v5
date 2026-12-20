"""VESPER OS v20 — Zero-Internet Off-Grid Mesh Relay (LoRa 220B MTU, Bluetooth & Wi-Fi Direct Store-and-Forward)."""

from __future__ import annotations

import hashlib
import hmac
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Set


class OffGridMeshRelay:
    """Packs compact HMAC-signed off-grid packets with hop-limit TTL for router-free PC <-> Android sync."""

    LORA_MAX_BYTES = 220

    def __init__(self, mesh_secret: str) -> None:
        self.key = hashlib.sha256((mesh_secret or "vesper-offgrid-v20").encode("utf-8")).digest()
        self.seen_ids: Set[str] = set()
        self.inbox: List[Dict[str, Any]] = []

    def _sign(self, pid: str, sender: str, text: str) -> str:
        return hmac.new(self.key, f"{pid}|{sender}|{text}".encode("utf-8"), hashlib.sha256).hexdigest()[:16]

    def create_packet(self, sender: str, message: str, transport: str = "lora", ttl_hops: int = 3) -> Dict[str, Any]:
        pid = uuid.uuid4().hex[:8]
        msg = message[:120] if transport == "lora" else message[:1024]
        sig = self._sign(pid, sender, msg)
        packet = {
            "id": pid,
            "from": sender,
            "t": transport,
            "ttl": max(1, min(7, int(ttl_hops))),
            "msg": msg,
            "sig": sig,
        }
        wire = json.dumps(packet, separators=(",", ":")).encode("utf-8")
        return {
            "packet": packet,
            "wire_bytes": len(wire),
            "lora_mtu_ok": len(wire) <= self.LORA_MAX_BYTES,
        }

    def receive_packet(self, packet: Dict[str, Any]) -> Dict[str, Any]:
        pid = str(packet.get("id", ""))
        sender = str(packet.get("from", ""))
        msg = str(packet.get("msg", ""))
        sig = str(packet.get("sig", ""))
        if not hmac.compare_digest(self._sign(pid, sender, msg), sig):
            return {"accepted": False, "reason": "Invalid HMAC signature"}
        if pid in self.seen_ids:
            return {"accepted": False, "reason": "Duplicate packet ignored"}
        self.seen_ids.add(pid)
        entry = {**packet, "received_at": datetime.now(timezone.utc).isoformat()}
        self.inbox.append(entry)
        should_forward = int(packet.get("ttl", 0)) > 1
        return {"accepted": True, "forward": should_forward, "next_ttl": max(0, int(packet.get("ttl", 1)) - 1), "entry": entry}
