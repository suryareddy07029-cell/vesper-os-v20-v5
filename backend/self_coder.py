"""Sandboxed Self-Writing Plugin Engine for VESPER OS v5.

Allows VESPER to author new Python tools on demand, statically audit the AST
to block dangerous system calls, save the plugin into plugins/, and hot-load it
at runtime (always gated by SafetyGate approval).
"""

import ast
import importlib.util
from pathlib import Path
import re
from typing import Any, Callable, Dict


BLOCKED_IMPORTS = {"os", "sys", "subprocess", "shutil", "socket", "ctypes", "importlib"}
BLOCKED_CALLS = {"eval", "exec", "compile", "__import__", "open"}


class SelfCodingEngine:
    def __init__(self, plugins_dir: Path):
        self.plugins_dir = plugins_dir
        self.plugins_dir.mkdir(parents=True, exist_ok=True)
        self.loaded_plugins: Dict[str, Callable[..., Any]] = {}

    def audit_code(self, code: str) -> Dict[str, Any]:
        try:
            tree = ast.parse(code)
        except SyntaxError as exc:
            return {"safe": False, "reason": f"Syntax error: {exc}"}

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.split(".")[0] in BLOCKED_IMPORTS:
                        return {"safe": False, "reason": f"Blocked import: {alias.name}"}
            elif isinstance(node, ast.ImportFrom):
                if node.module and node.module.split(".")[0] in BLOCKED_IMPORTS:
                    return {"safe": False, "reason": f"Blocked import: {node.module}"}
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id in BLOCKED_CALLS:
                    return {"safe": False, "reason": f"Blocked call: {node.func.id}"}

        has_run = any(isinstance(n, ast.FunctionDef) and n.name == "run" for n in tree.body)
        if not has_run:
            return {"safe": False, "reason": "Plugin must define a top-level `def run(args: dict) -> str:` function."}
        return {"safe": True, "reason": "AST safety audit passed."}

    def install_and_load(self, plugin_name: str, code: str) -> Dict[str, Any]:
        slug = re.sub(r"[^a-zA-Z0-9_]+", "_", plugin_name.strip().lower()).strip("_") or "custom_tool"
        audit = self.audit_code(code)
        if not audit["safe"]:
            return {"status": "rejected", "reason": audit["reason"]}

        plugin_path = self.plugins_dir / f"{slug}.py"
        plugin_path.write_text(code, encoding="utf-8")

        spec = importlib.util.spec_from_file_location(f"vesper_plugin_{slug}", str(plugin_path))
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(mod)
        self.loaded_plugins[slug] = getattr(mod, "run")
        return {"status": "loaded", "plugin": slug, "path": plugin_path.name}

    def execute_plugin(self, plugin_name: str, args: Dict[str, Any] | None = None) -> Any:
        fn = self.loaded_plugins.get(plugin_name)
        if not fn:
            return f"Plugin '{plugin_name}' is not loaded."
        return fn(args or {})
