"""Embedded Local SQLite Vector & Knowledge-Graph Memory (100% Offline, Zero Extra Deps).

Stores long-term memories & documents with 128-dim deterministic hashed n-gram
vectors (or local Ollama embeddings when available) for fast cosine similarity
retrieval, plus (subject, relation, object) knowledge-graph triples.
"""

from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
from typing import Any, Dict, List, Tuple


DIM = 256
TOKEN_RE = re.compile(r"[a-zA-Z0-9]{2,}")


def embed_offline(text: str) -> List[float]:
    vec = [0.0] * DIM
    tokens = TOKEN_RE.findall(text.lower())
    if not tokens:
        return vec
    features = []
    for t in tokens:
        features.append(t)
        if len(t) >= 4:
            features.append(t[:4])
        for i in range(max(0, len(t) - 2)):
            features.append(t[i:i+3])
    for f in features:
        h = int(hashlib.md5(f.encode("utf-8")).hexdigest(), 16)
        vec[h % DIM] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 5) for v in vec]


def cosine(a: List[float], b: List[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


class VectorGraphMemory:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self.db_path))

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS memories ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "content TEXT NOT NULL, "
                "category TEXT DEFAULT 'general', "
                "vector TEXT NOT NULL, "
                "created_at TEXT NOT NULL)"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS graph_edges ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "subject TEXT NOT NULL, "
                "relation TEXT NOT NULL, "
                "object TEXT NOT NULL, "
                "created_at TEXT NOT NULL)"
            )

    def add_memory(self, content: str, category: str = "general") -> Dict[str, Any]:
        vec = embed_offline(content)
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO memories (content, category, vector, created_at) VALUES (?, ?, ?, ?)",
                (content.strip(), category, json.dumps(vec), now),
            )
            row_id = cur.lastrowid
        return {"id": row_id, "content": content.strip(), "category": category, "created_at": now}

    def add_relation(self, subject: str, relation: str, obj: str) -> Dict[str, str]:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO graph_edges (subject, relation, object, created_at) VALUES (?, ?, ?, ?)",
                (subject.strip(), relation.strip(), obj.strip(), now),
            )
        return {"subject": subject, "relation": relation, "object": obj}

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        q_vec = embed_offline(query)
        scored: List[Tuple[float, Dict[str, Any]]] = []
        with self._connect() as conn:
            for row_id, content, category, vec_json, created_at in conn.execute(
                "SELECT id, content, category, vector, created_at FROM memories"
            ):
                sim = cosine(q_vec, json.loads(vec_json))
                if sim > 0.05:
                    scored.append((sim, {"id": row_id, "content": content, "category": category, "score": round(sim, 4), "created_at": created_at}))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [item for _, item in scored[:top_k]]

    def stats(self) -> Dict[str, int]:
        with self._connect() as conn:
            m_count = conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
            g_count = conn.execute("SELECT COUNT(*) FROM graph_edges").fetchone()[0]
        return {"vector_memories": m_count, "graph_edges": g_count}
