"""VESPER OS v11 — LAN Multi-Node Compute Offloading (Routes Heavy Tasks to Strongest Windows PC)."""

from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timezone
from typing import Any, Dict, List


class LANComputeCluster:
    """Manages local Windows PC GPU nodes on your LAN for distributed Ollama/3D/LoRA execution."""

    def __init__(self) -> None:
        self.nodes: Dict[str, Dict[str, Any]] = {
            "local_hub": {
                "node_id": "local_hub",
                "name": "This Windows Hub",
                "url": "http://127.0.0.1:11434",
                "vram_gb": 8.0,
                "priority": 1,
                "registered_at": datetime.now(timezone.utc).isoformat(),
            }
        }

    def register_node(self, node_id: str, name: str, url: str, vram_gb: float = 8.0) -> Dict[str, Any]:
        clean_url = url.rstrip("/")
        node = {
            "node_id": node_id,
            "name": name,
            "url": clean_url,
            "vram_gb": float(vram_gb),
            "priority": 2 if vram_gb >= 12.0 else 1,
            "registered_at": datetime.now(timezone.utc).isoformat(),
        }
        self.nodes[node_id] = node
        return node

    def list_nodes(self) -> List[Dict[str, Any]]:
        return sorted(self.nodes.values(), key=lambda n: (n["vram_gb"], n["priority"]), reverse=True)

    def select_best_node(self, min_vram_gb: float = 0.0) -> Dict[str, Any]:
        ranked = self.list_nodes()
        for n in ranked:
            if n["vram_gb"] >= min_vram_gb:
                return n
        return ranked[0]

    def dispatch_ollama(self, prompt: str, model: str = "llama3.2", min_vram_gb: float = 0.0) -> Dict[str, Any]:
        target = self.select_best_node(min_vram_gb)
        try:
            body = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8")
            req = urllib.request.Request(f"{target['url']}/api/generate", data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return {"status": "completed", "node": target["name"], "url": target["url"], "reply": data.get("response", "").strip()}
        except Exception as exc:
            return {
                "status": "node_offline_fallback",
                "node": target["name"],
                "url": target["url"],
                "note": f"Selected strongest node '{target['name']}' ({target['vram_gb']} GB VRAM), but Ollama endpoint is offline: {exc}",
            }
