"""VESPER OS v10 — Offline Document & Codebase Vault (Local RAG with File & Line Citations)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

from backend.vector_memory import cosine, embed_offline


class LocalRAGVault:
    """Indexes local folders of docs, PDFs, and source code into an offline SQLite vector store."""

    TEXT_EXTS = {".txt", ".md", ".py", ".kt", ".js", ".ts", ".json", ".csv", ".html", ".css", ".urdf", ".ino"}

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS rag_chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_path TEXT NOT NULL,
                    line_start INTEGER NOT NULL,
                    line_end INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    vector_json TEXT NOT NULL
                )
                """
            )

    def _extract_file_lines(self, path: Path) -> List[str]:
        if path.suffix.lower() == ".pdf":
            try:
                from pypdf import PdfReader  # type: ignore

                reader = PdfReader(str(path))
                lines: List[str] = []
                for idx, page in enumerate(reader.pages, start=1):
                    txt = (page.extract_text() or "").strip()
                    if txt:
                        lines.append(f"[Page {idx}] {txt}")
                return lines
            except Exception:
                return []
        try:
            return path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except Exception:
            return []

    def index_directory(self, folder: Path, chunk_lines: int = 25) -> Dict[str, Any]:
        folder = folder.resolve()
        if not folder.exists():
            return {"indexed_files": 0, "indexed_chunks": 0, "folder": str(folder)}

        indexed_files = 0
        indexed_chunks = 0
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM rag_chunks WHERE file_path LIKE ?", (f"{folder}%",))
            for path in folder.rglob("*"):
                if not path.is_file():
                    continue
                if path.suffix.lower() not in self.TEXT_EXTS and path.suffix.lower() != ".pdf":
                    continue
                if any(part in (".git", "__pycache__", "node_modules", ".venv") for part in path.parts):
                    continue
                lines = self._extract_file_lines(path)
                if not lines:
                    continue
                indexed_files += 1
                for start in range(0, len(lines), chunk_lines):
                    end = min(len(lines), start + chunk_lines)
                    chunk = "\n".join(lines[start:end]).strip()
                    if not chunk:
                        continue
                    vec = embed_offline(f"{path.name} {chunk[:800]}")
                    conn.execute(
                        "INSERT INTO rag_chunks (file_path, line_start, line_end, content, vector_json) VALUES (?, ?, ?, ?, ?)",
                        (str(path), start + 1, end, chunk[:1200], json.dumps(vec)),
                    )
                    indexed_chunks += 1
        return {"indexed_files": indexed_files, "indexed_chunks": indexed_chunks, "folder": str(folder)}

    def search(self, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
        qvec = embed_offline(query)
        scored: List[Dict[str, Any]] = []
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute("SELECT file_path, line_start, line_end, content, vector_json FROM rag_chunks").fetchall()
        for fpath, ls, le, content, vjson in rows:
            score = cosine(qvec, json.loads(vjson))
            if score > 0.05:
                scored.append({
                    "file": Path(fpath).name,
                    "path": fpath,
                    "lines": f"{ls}-{le}",
                    "score": round(score, 3),
                    "snippet": content[:320],
                })
        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]
