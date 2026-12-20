"""VESPER OS v19 — Self-Healing Watchdog, SQLite Integrity Checker & Safe Self-Upgrader (Offline)."""

from __future__ import annotations

import py_compile
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


class SelfHealingWatchdog:
    """Continuously audits VESPER's own backend modules, SQLite databases, directories, and audit chain."""

    def __init__(self, root_dir: Path, data_dir: Path, audit_ledger: Any = None) -> None:
        self.root_dir = root_dir.resolve()
        self.data_dir = data_dir.resolve()
        self.audit_ledger = audit_ledger

    def run_full_diagnostics(self) -> Dict[str, Any]:
        backend_dir = self.root_dir / "backend"
        py_checked = 0
        syntax_errors: List[Dict[str, str]] = []
        for f in sorted(backend_dir.glob("*.py")):
            py_checked += 1
            try:
                py_compile.compile(str(f), doraise=True)
            except Exception as exc:
                syntax_errors.append({"file": f.name, "error": str(exc)})

        db_reports: List[Dict[str, Any]] = []
        if self.data_dir.exists():
            for db_file in sorted(self.data_dir.glob("*.db")):
                try:
                    with sqlite3.connect(db_file) as conn:
                        res = conn.execute("PRAGMA integrity_check").fetchone()
                        ok = bool(res and str(res[0]).lower() == "ok")
                    db_reports.append({"db": db_file.name, "integrity": "ok" if ok else str(res)})
                except Exception as exc:
                    db_reports.append({"db": db_file.name, "integrity": f"error: {exc}"})

        ledger_ok = True
        if self.audit_ledger is not None:
            try:
                ledger_ok = bool(self.audit_ledger.verify_chain().get("intact", False))
            except Exception:
                ledger_ok = False

        usage = shutil.disk_usage(self.root_dir)
        free_gb = round(usage.free / (1024**3), 2)
        healthy = (not syntax_errors) and all(d["integrity"] == "ok" for d in db_reports) and ledger_ok

        return {
            "status": "HEALTHY" if healthy else "NEEDS_HEALING",
            "modules_verified": py_checked,
            "syntax_errors": syntax_errors,
            "databases": db_reports,
            "audit_ledger_intact": ledger_ok,
            "disk_free_gb": free_gb,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }

    def auto_heal_safe(self) -> Dict[str, Any]:
        """Performs safe, non-destructive self-healing: restores missing dirs and compacts SQLite databases."""
        repaired: List[str] = []
        for rel in ("vault", "data", "exports", "workspace_files", "plugins"):
            d = self.root_dir / rel
            if not d.exists():
                d.mkdir(parents=True, exist_ok=True)
                repaired.append(f"Restored missing directory: {rel}/")

        vacuumed = 0
        if self.data_dir.exists():
            for db_file in sorted(self.data_dir.glob("*.db")):
                try:
                    with sqlite3.connect(db_file) as conn:
                        conn.execute("VACUUM")
                    vacuumed += 1
                except Exception:
                    continue

        if self.audit_ledger is not None:
            try:
                self.audit_ledger.record("self_heal_cycle", {"repaired": repaired, "vacuumed_dbs": vacuumed})
            except Exception:
                pass

        diag = self.run_full_diagnostics()
        return {
            "status": diag["status"],
            "repaired_items": repaired,
            "databases_compacted": vacuumed,
            "diagnostics": diag,
        }
