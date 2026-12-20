"""VESPER OS v16 — Encrypted Peer-to-Peer Multi-Hub Agent Mesh (LAN / WireGuard Selective Sharing)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from backend.p2p_sync import EncryptedP2PSync


class EncryptedAgentMesh:
    """Manages trusted peer VESPER hubs and packs encrypted selective-share packets (skills, goals, RAG summaries)."""

    def __init__(self, shared_mesh_key: str) -> None:
        self.crypto = EncryptedP2PSync(shared_mesh_key or "vesper-apex-mesh-key")
        self.peers: Dict[str, Dict[str, Any]] = {}

    def register_peer(self, peer_id: str, name: str, endpoint_url: str) -> Dict[str, Any]:
        peer = {
            "peer_id": peer_id,
            "name": name,
            "endpoint_url": endpoint_url.rstrip("/"),
            "registered_at": datetime.now(timezone.utc).isoformat(),
        }
        self.peers[peer_id] = peer
        return peer

    def list_peers(self) -> List[Dict[str, Any]]:
        return list(self.peers.values())

    def create_mesh_packet(self, sender_id: str, packet_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
        return self.crypto.encrypt_bundle(sender_id, {"packet_type": packet_type, "data": data})

    def open_mesh_packet(self, envelope: Dict[str, Any]) -> Dict[str, Any]:
        return self.crypto.decrypt_bundle(envelope)
