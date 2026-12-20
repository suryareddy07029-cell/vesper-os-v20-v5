"""Windows Hardware Auto-Profiler & Optimal Local/Cloud Model Selector.

Inspects total system RAM and optional NVIDIA GPU VRAM (via nvidia-smi) to
recommend the strongest local Ollama models your PC can run offline, and
triggers `ollama pull` on demand.
"""

import shutil
import subprocess
from typing import Any, Dict


def detect_nvidia_vram_gb() -> float:
    if not shutil.which("nvidia-smi"):
        return 0.0
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
            text=True,
            timeout=5,
        ).strip()
        mb = max(float(line.strip()) for line in out.splitlines() if line.strip())
        return round(mb / 1024.0, 1)
    except Exception:
        return 0.0


def profile_hardware() -> Dict[str, Any]:
    ram_gb = 16.0
    try:
        import psutil
        ram_gb = round(psutil.virtual_memory().total / (1024 ** 3), 1)
    except ImportError:
        pass
    vram_gb = detect_nvidia_vram_gb()
    effective = max(vram_gb, ram_gb)

    if effective >= 48:
        tier = "Workstation / Enthusiast"
        rec_text = "qwen3.5:32b"
        rec_vision = "llama3.2-vision:11b"
        rec_uncensored = "qwen3.8:27b-uncensored"
    elif effective >= 24:
        tier = "Pro Desktop"
        rec_text = "gemma4:12b"
        rec_vision = "llama3.2-vision"
        rec_uncensored = "qwen3.8:27b-uncensored"
    elif effective >= 12:
        tier = "Standard Laptop / PC"
        rec_text = "qwen3.5:9b"
        rec_vision = "llama3.2-vision"
        rec_uncensored = "dolphin-llama3:8b"
    else:
        tier = "Lightweight PC"
        rec_text = "qwen2.5:3b"
        rec_vision = "moondream"
        rec_uncensored = "dolphin-phi"

    return {
        "ram_gb": ram_gb,
        "nvidia_vram_gb": vram_gb,
        "tier": tier,
        "recommended_models": {
            "local_text": rec_text,
            "local_vision": rec_vision,
            "local_uncensored": rec_uncensored,
        },
        "pull_commands": [f"ollama pull {rec_text}", f"ollama pull {rec_vision}"],
    }
