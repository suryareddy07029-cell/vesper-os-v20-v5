"""VESPER OS v15 — Long-Horizon Goal DAG & Persistent Multi-Agent Planner (SQLite Offline)."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


class GoalDAGPlanner:
    """Stores multi-week objectives and dependent milestones in SQLite and computes next ready actions."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS goal_dags (
                    goal_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    nodes_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def create_goal(self, title: str, milestones: List[Dict[str, Any]] | None = None) -> Dict[str, Any]:
        gid = f"goal_{uuid.uuid4().hex[:8]}"
        nodes = milestones or [
            {"id": "m1", "task": f"Research & architecture spec for: {title}", "depends_on": [], "status": "pending"},
            {"id": "m2", "task": f"Prototype & 3D/code build for: {title}", "depends_on": ["m1"], "status": "pending"},
            {"id": "m3", "task": f"Verification, testing & deployment for: {title}", "depends_on": ["m2"], "status": "pending"},
        ]
        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO goal_dags (goal_id, title, nodes_json, created_at) VALUES (?, ?, ?, ?)",
                (gid, title, json.dumps(nodes), now),
            )
        return self.get_goal(gid)

    def get_goal(self, goal_id: str) -> Dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT goal_id, title, nodes_json, created_at FROM goal_dags WHERE goal_id = ?", (goal_id,)).fetchone()
        if not row:
            raise KeyError(f"Goal '{goal_id}' not found")
        nodes = json.loads(row[2])
        done_ids = {n["id"] for n in nodes if n.get("status") == "done"}
        ready = [n for n in nodes if n.get("status") != "done" and all(d in done_ids for d in n.get("depends_on", []))]
        pct = round((len(done_ids) / max(1, len(nodes))) * 100.0, 1)
        return {"goal_id": row[0], "title": row[1], "progress_pct": pct, "ready_next": ready, "nodes": nodes, "created_at": row[3]}

    def complete_milestone(self, goal_id: str, milestone_id: str) -> Dict[str, Any]:
        g = self.get_goal(goal_id)
        for n in g["nodes"]:
            if n["id"] == milestone_id:
                n["status"] = "done"
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE goal_dags SET nodes_json = ? WHERE goal_id = ?", (json.dumps(g["nodes"]), goal_id))
        return self.get_goal(goal_id)

    def list_goals(self) -> List[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute("SELECT goal_id FROM goal_dags ORDER BY created_at DESC").fetchall()
        return [self.get_goal(r[0]) for r in rows]
