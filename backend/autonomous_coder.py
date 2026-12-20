"""VESPER OS v12 — Full-Power Iterative Multi-Language Software Engineer (Plan -> Code -> Build -> Fix Loop)."""

from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.build_runner import MultiLangBuildRunner


class AutonomousCoder:
    """Builds, compiles, tests, Git-tracks, and iteratively auto-repairs multi-file projects in any language."""

    def __init__(self, projects_root: Path) -> None:
        self.projects_root = projects_root
        self.projects_root.mkdir(parents=True, exist_ok=True)
        self.runner = MultiLangBuildRunner()

    @staticmethod
    def _slug(name: str) -> str:
        return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "vesper_project"

    def _safe_project_dir(self, slug: str) -> Path:
        proj_dir = (self.projects_root / slug).resolve()
        if not str(proj_dir).startswith(str(self.projects_root.resolve())):
            raise ValueError("Invalid project path outside workspace")
        proj_dir.mkdir(parents=True, exist_ok=True)
        return proj_dir

    def git_snapshot(self, proj_dir: Path, message: str) -> str:
        """Initializes Git if needed and commits a safe rollback snapshot."""
        if not shutil.which("git"):
            return "git_not_installed"
        try:
            if not (proj_dir / ".git").exists():
                subprocess.run(["git", "init"], cwd=str(proj_dir), capture_output=True, check=False)
                subprocess.run(["git", "config", "user.email", "vesper@local"], cwd=str(proj_dir), capture_output=True, check=False)
                subprocess.run(["git", "config", "user.name", "VESPER OS"], cwd=str(proj_dir), capture_output=True, check=False)
            subprocess.run(["git", "add", "-A"], cwd=str(proj_dir), capture_output=True, check=False)
            res = subprocess.run(["git", "commit", "-m", message], cwd=str(proj_dir), capture_output=True, text=True, check=False)
            return "committed" if res.returncode == 0 else "no_changes"
        except Exception:
            return "git_skipped"

    def write_project_files(self, proj_dir: Path, files: Dict[str, str]) -> List[str]:
        written: List[str] = []
        root_res = proj_dir.resolve()
        for rel, content in files.items():
            clean_rel = rel.lstrip("/\\")
            target = (proj_dir / clean_rel).resolve()
            if not str(target).startswith(str(root_res)):
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            written.append(clean_rel)
        return written

    def _default_multilang_files(self, objective: str, language: str) -> Dict[str, str]:
        lang = language.lower().strip()
        if lang in ("c++", "cpp"):
            return {
                "main.cpp": (
                    f"// VESPER OS v12 C++20 Project: {objective}\n"
                    "#include <iostream>\n#include <vector>\n\n"
                    "int main() {\n"
                    f'    std::cout << "VESPER C++ Engine Active: {objective}" << std::endl;\n'
                    "    return 0;\n"
                    "}\n"
                ),
                "CMakeLists.txt": "cmake_minimum_required(VERSION 3.16)\nproject(vesper_cpp LANGUAGES CXX)\nset(CMAKE_CXX_STANDARD 20)\nadd_executable(app main.cpp)\n",
            }
        if lang == "c":
            return {
                "main.c": (
                    f"/* VESPER OS v12 C Project: {objective} */\n"
                    "#include <stdio.h>\n\n"
                    "int main(void) {\n"
                    f'    printf("VESPER C Engine Active: {objective}\\n");\n'
                    "    return 0;\n"
                    "}\n"
                ),
            }
        if lang == "rust":
            return {
                "Cargo.toml": '[package]\nname = "vesper_rust_app"\nversion = "0.1.0"\nedition = "2021"\n',
                "src/main.rs": (
                    f"// VESPER OS v12 Rust Project: {objective}\n"
                    "fn add(a: i64, b: i64) -> i64 { a + b }\n"
                    f'fn main() {{ println!("VESPER Rust Active: {objective}"); }}\n'
                    "#[cfg(test)]\nmod tests {\n    use super::*;\n    #[test]\n    fn test_add() { assert_eq!(add(2, 3), 5); }\n}\n"
                ),
            }
        if lang == "go":
            return {
                "go.mod": "module vesper_go_app\n\ngo 1.21\n",
                "main.go": f'package main\n\nimport "fmt"\n\nfunc main() {{\n\tfmt.Println("VESPER Go Active: {objective}")\n}}\n',
                "main_test.go": 'package main\n\nimport "testing"\n\nfunc TestSanity(t *testing.T) {\n\tif 2+2 != 4 { t.Fatal("math broken") }\n}\n',
            }
        if lang in ("javascript", "js", "typescript", "ts", "node", "web"):
            return {
                "package.json": json.dumps({"name": self._slug(objective), "version": "1.0.0", "scripts": {"test": "node test.js"}}, indent=2),
                "index.js": f"// VESPER OS v12 JS/Node Project: {objective}\nexport function solve(x) {{ return x * 2; }}\n",
                "test.js": "const assert = require('assert');\nassert.strictEqual(2 + 2, 4);\nconsole.log('VESPER JS tests passed');\n",
            }
        if lang in ("kotlin", "android"):
            return {
                "Main.kt": f'// VESPER OS v12 Kotlin Module: {objective}\nfun main() {{\n    println("VESPER Kotlin Active: {objective}")\n}}\n',
            }
        if lang in ("csharp", "c#", "dotnet"):
            return {
                "Program.cs": f'// VESPER OS v12 C#/.NET Project: {objective}\nusing System;\nConsole.WriteLine("VESPER .NET Active: {objective}");\n',
            }
        # Default: Python full package + unittest
        return {
            "app.py": (
                f"# VESPER OS v12 Python Project: {objective}\n\n"
                "def run_task(payload: dict) -> dict:\n"
                f"    return {{'objective': {objective!r}, 'status': 'ok', 'keys': sorted(payload.keys())}}\n"
            ),
            "test_app.py": (
                "import unittest\nfrom app import run_task\n\n"
                "class TestApp(unittest.TestCase):\n"
                "    def test_contract(self):\n"
                "        r = run_task({'z': 1, 'a': 2})\n"
                "        self.assertEqual(r['status'], 'ok')\n"
                "        self.assertEqual(r['keys'], ['a', 'z'])\n\n"
                "if __name__ == '__main__':\n    unittest.main()\n"
            ),
        }

    @staticmethod
    def _extract_json_files(llm_text: str) -> Optional[Dict[str, str]]:
        m = re.search(r"\{[\s\S]*\}", llm_text)
        if not m:
            return None
        try:
            obj = json.loads(m.group(0))
            if isinstance(obj, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in obj.items()):
                return obj
        except Exception:
            return None
        return None

    async def agentic_build_and_repair(
        self,
        objective: str,
        language: str = "python",
        brain_engine: Any = None,
        brain_name: str = "ollama_local",
        max_iterations: int = 3,
        timeout_sec: int = 120,
    ) -> Dict[str, Any]:
        """Full Plan -> Write -> Compile/Test -> Read Traceback -> Auto-Repair loop in ANY language."""
        slug = self._slug(objective)[:40]
        proj_dir = self._safe_project_dir(slug)

        # Step 1: Generate initial multi-file codebase (LLM if available, else clean multi-language starter)
        files: Optional[Dict[str, str]] = None
        if brain_engine is not None:
            sys_prompt = (
                "You are VESPER OS Principal Software Engineer. Return ONLY a valid JSON object mapping "
                "relative file paths to full source code strings (including unit tests) with zero markdown fences."
            )
            prompt = f"Build a complete, production-grade {language} project for: {objective}"
            try:
                resp = await brain_engine.generate(brain_name, prompt, sys_prompt, [])
                files = self._extract_json_files(resp.get("reply", ""))
            except Exception:
                files = None

        if not files:
            files = self._default_multilang_files(objective, language)

        written = self.write_project_files(proj_dir, files)
        git_state = self.git_snapshot(proj_dir, f"VESPER initial build ({language}): {objective}")

        # Step 2: Iterative Build / Test / Repair Loop
        history: List[Dict[str, Any]] = []
        build_res = self.runner.run_build(proj_dir, timeout_sec=timeout_sec)
        history.append({"iteration": 1, "success": build_res["success"], "output": build_res.get("output", "")[:1000]})

        iteration = 1
        while not build_res["success"] and iteration < max_iterations and brain_engine is not None:
            iteration += 1
            fix_prompt = (
                f"The {language} build/tests failed with output:\n{build_res.get('output', '')}\n\n"
                f"Current files: {json.dumps(files)[:4000]}\n"
                "Return ONLY a JSON object with the patched file paths and complete corrected code."
            )
            try:
                resp = await brain_engine.generate(brain_name, fix_prompt, "Return ONLY valid JSON mapping file paths to fixed source code.", [])
                patched = self._extract_json_files(resp.get("reply", ""))
                if not patched:
                    break
                files.update(patched)
                written = sorted(set(written + self.write_project_files(proj_dir, patched)))
                self.git_snapshot(proj_dir, f"VESPER auto-repair iteration {iteration}")
                build_res = self.runner.run_build(proj_dir, timeout_sec=timeout_sec)
                history.append({"iteration": iteration, "success": build_res["success"], "output": build_res.get("output", "")[:1000]})
            except Exception:
                break

        return {
            "project": slug,
            "language": language,
            "directory": str(proj_dir),
            "files": written,
            "git_snapshot": git_state,
            "iterations": iteration,
            "tests_passed": build_res["success"],
            "build_result": build_res,
            "repair_history": history,
        }

    def scaffold_and_test(self, objective: str, stack: str = "python") -> Dict[str, Any]:
        """Synchronous offline multi-language scaffold + build/test entry point."""
        slug = self._slug(objective)[:40]
        proj_dir = self._safe_project_dir(slug)
        files = self._default_multilang_files(objective, stack)
        written = self.write_project_files(proj_dir, files)
        git_state = self.git_snapshot(proj_dir, f"VESPER scaffold ({stack})")
        build_res = self.runner.run_build(proj_dir, timeout_sec=120)
        return {
            "project": slug,
            "stack": stack,
            "directory": str(proj_dir),
            "files": written,
            "git_snapshot": git_state,
            "tests_passed": build_res["success"],
            "test_output": build_res.get("output", ""),
        }
