"""VESPER OS v14 — Hardware-Aware Windows Toolchain & Ollama Model Bootstrap Planner."""

from __future__ import annotations

import shutil
from typing import Any, Dict, List

from backend.hardware_advisor import profile_hardware


class ToolchainBootstrapper:
    """Audits missing Windows compilers/RE tools and generates a one-click winget + Ollama install plan."""

    WINGET_PACKAGES = {
        "git": "Git.Git",
        "node": "OpenJS.NodeJS.LTS",
        "cargo": "Rustlang.Rustup",
        "go": "GoLang.Go",
        "cmake": "Kitware.CMake",
        "clang": "LLVM.LLVM",
        "dotnet": "Microsoft.DotNet.SDK.8",
        "arduino-cli": "ArduinoSA.CLI",
    }

    def get_bootstrap_plan(self) -> Dict[str, Any]:
        hw = profile_hardware()
        missing: List[Dict[str, str]] = []
        installed: List[str] = []
        for exe, pkg in self.WINGET_PACKAGES.items():
            if shutil.which(exe):
                installed.append(exe)
            else:
                missing.append({"tool": exe, "winget_id": pkg, "command": f"winget install -e --id {pkg}"})
        return {
            "hardware_tier": hw.get("tier", "standard"),
            "installed_tools": installed,
            "missing_tools": missing,
            "recommended_ollama_pulls": [
                f"ollama pull {hw.get('recommended_chat_model', 'llama3.2:3b')}",
                f"ollama pull {hw.get('recommended_coding_model', 'qwen2.5-coder:7b')}",
                "ollama pull qwen2.5-vl",
            ],
            "script": "install_all_toolchains_windows.bat",
        }
