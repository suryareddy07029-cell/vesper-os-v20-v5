"""VESPER OS v12 — Universal Multi-Language Toolchain Detector & Build/Test Runner (Windows)."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional


class MultiLangBuildRunner:
    """Detects installed compilers/runtimes and builds/tests projects in any language."""

    TOOLCHAINS = [
        "python", "python3", "gcc", "g++", "clang", "cmake", "make",
        "rustc", "cargo", "go", "node", "npm", "npx", "tsc",
        "java", "javac", "gradle", "dotnet", "git", "pyinstaller",
        "jadx", "r2", "radare2", "analyzeHeadless",
    ]

    def detect_toolchains(self) -> Dict[str, Optional[str]]:
        return {tool: shutil.which(tool) for tool in self.TOOLCHAINS}

    def detect_project_command(self, project_dir: Path) -> Dict[str, Any]:
        """Auto-detects build & test command from project marker files."""
        if (project_dir / "Cargo.toml").exists():
            return {"language": "rust", "cmd": ["cargo", "test"]}
        if (project_dir / "go.mod").exists():
            return {"language": "go", "cmd": ["go", "test", "./..."]}
        if (project_dir / "package.json").exists():
            return {"language": "javascript/typescript", "cmd": ["npm", "test"]}
        if (project_dir / "CMakeLists.txt").exists():
            return {"language": "c/c++", "cmd": ["cmake", "-B", "build"]}
        if (project_dir / "build.gradle.kts").exists() or (project_dir / "build.gradle").exists():
            wrapper = project_dir / ("gradlew.bat" if sys.platform == "win32" else "gradlew")
            return {"language": "kotlin/android", "cmd": [str(wrapper) if wrapper.exists() else "gradle", "test"]}
        if list(project_dir.glob("*.csproj")):
            return {"language": "csharp/.net", "cmd": ["dotnet", "test"]}
        if list(project_dir.glob("*.cpp")):
            cpp = sorted(project_dir.glob("*.cpp"))[0]
            return {"language": "c++", "cmd": ["g++", "-std=c++20", "-O2", str(cpp), "-o", str(project_dir / "app_bin")]}
        if list(project_dir.glob("*.c")):
            cfile = sorted(project_dir.glob("*.c"))[0]
            return {"language": "c", "cmd": ["gcc", "-O2", str(cfile), "-o", str(project_dir / "app_bin")]}
        if list(project_dir.glob("*.java")):
            jfiles = [str(f) for f in sorted(project_dir.glob("*.java"))]
            return {"language": "java", "cmd": ["javac", *jfiles]}
        if list(project_dir.glob("test_*.py")) or list(project_dir.glob("*.py")):
            return {"language": "python", "cmd": [sys.executable, "-m", "unittest", "discover", "-s", str(project_dir), "-p", "test_*.py"]}
        return {"language": "generic", "cmd": []}

    def run_build(self, project_dir: Path, custom_cmd: Optional[List[str]] = None, timeout_sec: int = 120) -> Dict[str, Any]:
        project_dir = project_dir.resolve()
        detected = self.detect_project_command(project_dir)
        cmd = custom_cmd or detected["cmd"]
        if not cmd:
            return {"language": detected["language"], "success": True, "returncode": 0, "output": "No build command needed (static/generic project)."}

        exe = cmd[0]
        if not Path(exe).exists() and shutil.which(exe) is None:
            return {
                "language": detected["language"],
                "success": False,
                "returncode": -1,
                "command": cmd,
                "output": f"Toolchain '{exe}' is not installed on PATH. Install it on Windows to compile {detected['language']}.",
            }

        try:
            proc = subprocess.run(
                cmd,
                cwd=str(project_dir),
                capture_output=True,
                text=True,
                timeout=timeout_sec,
                check=False,
            )
            return {
                "language": detected["language"],
                "success": proc.returncode == 0,
                "returncode": proc.returncode,
                "command": cmd,
                "output": (proc.stdout + "\n" + proc.stderr).strip()[:6000],
            }
        except subprocess.TimeoutExpired:
            return {"language": detected["language"], "success": False, "returncode": -2, "command": cmd, "output": f"Build timed out after {timeout_sec}s."}
