"""VESPER OS v19 — Sleep-Cycle Memory Consolidation, Deduplication & Knowledge-Graph Compression (Offline)."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any, Dict, List


class SleepCycleConsolidator:
    """
    Runs during idle or on demand to unify Second Brain, Vector Memory, Reflexion Lessons,
    and Personal LoRA exports so VESPER stays fast and sharp over decades of use.
    """

    RELATION_RE = re.compile(r"\b([A-Z][a-zA-Z0-9_]+)\s+(uses|builds|prefers|owns|controls|targets)\s+([A-Za-z0-9_\- ]{2,30})", re.IGNORECASE)

    def __init__(self, second_brain: Any, vector_memory: Any, reflexion_engine: Any, personal_trainer: Any) -> None:
        self.second_brain = second_brain
        self.vector_memory = vector_memory
        self.reflexion_engine = reflexion_engine
        self.personal_trainer = personal_trainer

    def run_sleep_cycle(self) -> Dict[str, Any]:
        # 1. Deduplicate Second Brain memories cleanly
        raw_memories = self.second_brain.load_memories()
        seen = set()
        unique_memories: List[Dict[str, Any]] = []
        duplicates_pruned = 0
        for m in raw_memories:
            fact = str(m.get("fact", "") if isinstance(m, dict) else m).strip()
            norm = re.sub(r"\s+", " ", fact.lower())
            if not norm:
                continue
            if norm in seen:
                duplicates_pruned += 1
                continue
            seen.add(norm)
            unique_memories.append(m if isinstance(m, dict) else {"fact": fact, "saved_at": datetime.now(timezone.utc).isoformat()})

        if duplicates_pruned > 0 and hasattr(self.second_brain, "memory_file"):
            self.second_brain.memory_file.write_text(json.dumps(unique_memories, indent=2), encoding="utf-8")

        # 2. Distill winning Reflexion lessons into long-term Vector Memory
        lessons = self.reflexion_engine.retrieve_lessons("", limit=10)
        lessons_distilled = 0
        for les in lessons:
            txt = les.get("lesson", "").strip()
            if txt and txt.lower() not in seen:
                self.vector_memory.add_memory(txt, category="reflexion_distilled")
                seen.add(txt.lower())
                lessons_distilled += 1

        # 3. Extract entity-relation triples into the Knowledge Graph
        triples_added = 0
        for m in unique_memories:
            fact = str(m.get("fact", ""))
            for match in self.RELATION_RE.finditer(fact):
                subj, rel, obj = match.group(1).strip(), match.group(2).lower().strip(), match.group(3).strip()
                self.vector_memory.add_relation(subj, rel, obj)
                triples_added += 1

        # 4. Refresh Personal LoRA JSONL snapshot
        lora_res = self.personal_trainer.export_lora_dataset(self.second_brain.notes, unique_memories)

        return {
            "status": "consolidated",
            "total_unique_memories": len(unique_memories),
            "duplicates_pruned": duplicates_pruned,
            "reflexion_lessons_distilled": lessons_distilled,
            "knowledge_graph_triples_linked": triples_added,
            "lora_snapshot": lora_res.get("dataset_file") or lora_res.get("file", "exported"),
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }
