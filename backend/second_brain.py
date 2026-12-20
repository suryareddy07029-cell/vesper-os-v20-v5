"""3D Knowledge Galaxy & Persistent Episodic Memory Engine."""

from collections import Counter
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
from typing import Dict, List, Tuple


TOKEN_RE = re.compile(r"[a-zA-Z0-9]{2,}")
WIKILINK_RE = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]")
TAG_RE = re.compile(r"(?:^|\s)#([a-zA-Z0-9_-]+)")
STOPWORDS = {
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
    "have", "has", "had", "not", "but", "you", "your", "can", "will", "into",
    "about", "what", "when", "where", "how", "why", "all", "any", "use", "using",
}


class SecondBrain:
    def __init__(self, vault_dir: Path, memory_file: Path):
        self.vault_dir = vault_dir
        self.memory_file = memory_file
        self.vault_dir.mkdir(parents=True, exist_ok=True)
        self.memory_file.parent.mkdir(parents=True, exist_ok=True)
        self.notes: Dict[str, Dict] = {}
        self.edges: List[Dict] = []
        self.idf: Dict[str, float] = {}
        self.refresh()

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS]

    def refresh(self) -> None:
        self.notes = {}
        md_files = sorted(self.vault_dir.rglob("*.md"))
        doc_freq: Counter = Counter()

        for idx, path in enumerate(md_files):
            rel = path.relative_to(self.vault_dir).as_posix()
            note_id = path.stem.lower().replace(" ", "-")
            content = path.read_text(encoding="utf-8", errors="replace")
            title = path.stem.replace("-", " ").replace("_", " ").title()
            for line in content.splitlines():
                if line.startswith("# "):
                    title = line[2:].strip()
                    break

            links = [m.strip().lower().replace(" ", "-") for m in WIKILINK_RE.findall(content)]
            tags = sorted(set(TAG_RE.findall(content)))
            tokens = Counter(self._tokenize(title + " " + content))
            for tok in tokens:
                doc_freq[tok] += 1

            n = max(len(md_files), 1)
            phi = math.acos(1 - 2 * (idx + 0.5) / n)
            theta = math.pi * (1 + 5 ** 0.5) * idx
            radius = 120 + (len(content) % 60)
            self.notes[note_id] = {
                "id": note_id,
                "title": title,
                "path": rel,
                "tags": tags,
                "links": links,
                "content": content,
                "excerpt": content[:240].replace("\n", " ").strip(),
                "pos": {
                    "x": round(radius * math.sin(phi) * math.cos(theta), 2),
                    "y": round(radius * math.sin(phi) * math.sin(theta), 2),
                    "z": round(radius * math.cos(phi), 2),
                },
                "tokens": tokens,
            }

        total_docs = max(len(self.notes), 1)
        self.idf = {tok: math.log((1 + total_docs) / (1 + df)) + 1.0 for tok, df in doc_freq.items()}

        edges, seen = [], set()
        note_ids = list(self.notes.keys())
        for nid, note in self.notes.items():
            for target in note["links"]:
                if target in self.notes and target != nid:
                    key = tuple(sorted((nid, target)))
                    if key not in seen:
                        seen.add(key)
                        edges.append({"source": nid, "target": target, "kind": "wikilink"})
        for i in range(len(note_ids)):
            for j in range(i + 1, len(note_ids)):
                a, b = self.notes[note_ids[i]], self.notes[note_ids[j]]
                if set(a["tags"]).intersection(b["tags"]):
                    key = tuple(sorted((a["id"], b["id"])))
                    if key not in seen:
                        seen.add(key)
                        edges.append({"source": a["id"], "target": b["id"], "kind": "tag"})
        self.edges = edges

    def search(self, query: str, top_k: int = 3) -> List[Dict]:
        q_tokens = Counter(self._tokenize(query))
        if not q_tokens:
            return []
        scored: List[Tuple[float, Dict]] = []
        for note in self.notes.values():
            score = sum((1 + math.log(note["tokens"][t])) * self.idf.get(t, 1.0) * qf for t, qf in q_tokens.items() if note["tokens"].get(t))
            if score > 0:
                scored.append((score, note))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [
            {"id": n["id"], "title": n["title"], "path": n["path"], "tags": n["tags"], "excerpt": n["excerpt"], "content": n["content"][:1400], "score": round(s, 3)}
            for s, n in scored[:top_k]
        ]

    def get_galaxy_payload(self) -> Dict:
        return {
            "nodes": [{"id": n["id"], "title": n["title"], "path": n["path"], "tags": n["tags"], "excerpt": n["excerpt"], "pos": n["pos"]} for n in self.notes.values()],
            "edges": self.edges,
            "count": len(self.notes),
        }

    def load_memories(self) -> List[Dict]:
        if not self.memory_file.exists():
            return []
        try:
            return json.loads(self.memory_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []

    def add_memory(self, fact: str, source: str = "voice") -> Dict:
        memories = self.load_memories()
        entry = {"id": f"mem_{len(memories) + 1}", "fact": fact.strip(), "source": source, "timestamp": datetime.now(timezone.utc).isoformat()}
        memories.append(entry)
        self.memory_file.write_text(json.dumps(memories, indent=2), encoding="utf-8")
        return entry
