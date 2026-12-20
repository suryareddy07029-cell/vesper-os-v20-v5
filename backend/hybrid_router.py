"""VESPER OS v14 — Smart Hybrid Auto-Escalator (Matches Task Complexity to Local GPU, LAN Cluster, or Cloud)."""

from __future__ import annotations

import os
from typing import Any, Dict

from backend.hardware_advisor import profile_hardware


class HybridBrainRouter:
    """Automatically selects the strongest available local, LAN, or cloud model for any task complexity."""

    HEAVY_KEYWORDS = (
        "architecture", "compiler", "kernel", "multi-file", "refactor", "reverse engineer",
        "c++", "rust", "monte carlo", "optimize", "proof", "algorithm", "distributed",
    )

    def estimate_complexity(self, prompt: str, has_image: bool = False) -> str:
        low = prompt.lower()
        if has_image:
            return "vision"
        if len(prompt) > 280 or any(k in low for k in self.HEAVY_KEYWORDS):
            return "heavy_reasoning"
        return "fast_local"

    def recommend_route(self, prompt: str, has_image: bool = False, lan_nodes: list | None = None) -> Dict[str, Any]:
        hw = profile_hardware()
        tier = self.estimate_complexity(prompt, has_image=has_image)
        has_cloud = any(os.getenv(k) for k in ("OPENROUTER_API_KEY", "GROQ_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY"))

        # Check if a stronger LAN GPU PC is registered
        best_lan = None
        if lan_nodes:
            ranked = sorted(lan_nodes, key=lambda n: n.get("vram_gb", 0), reverse=True)
            if ranked and ranked[0].get("vram_gb", 0) >= 12.0:
                best_lan = ranked[0]

        if tier == "vision":
            return {"complexity": tier, "target": "ollama_local", "recommended_model": "qwen2.5-vl", "reason": "Local multimodal vision model selected."}

        if tier == "heavy_reasoning":
            if best_lan:
                return {"complexity": tier, "target": f"lan_node:{best_lan['node_id']}", "recommended_model": "qwen2.5-coder:32b", "reason": f"Escalated to LAN GPU node '{best_lan['name']}' ({best_lan['vram_gb']} GB VRAM)."}
            if has_cloud:
                return {"complexity": tier, "target": "deepseek", "recommended_model": "deepseek/deepseek-r1", "reason": "Auto-escalated heavy engineering task to cloud frontier model."}
            return {"complexity": tier, "target": "ollama_local", "recommended_model": hw.get("recommended_coding_model", "qwen2.5-coder:7b"), "reason": "Running offline on strongest local coding model matched to your hardware."}

        return {"complexity": tier, "target": "ollama_local", "recommended_model": hw.get("recommended_chat_model", "llama3.2:3b"), "reason": "Fast offline local model selected for instant response."}
