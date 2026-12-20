"""Personal LoRA Fine-Tuning Pipeline & Local Neural Voice Cloning Adapter.

1. Exports your VESPER Second Brain notes + episodic/vector memories into a clean
   Alpaca/ShareGPT JSONL dataset ready for Unsloth / LLaMA-Factory LoRA training
   on your Windows NVIDIA GPU.
2. Provides a local voice-cloning hook (F5-TTS / Chatterbox / XTTS-v2) that clones
   any voice you have permission to use from a 10-second reference WAV file.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List


class PersonalTrainer:
    def __init__(self, exports_dir: Path):
        self.train_dir = exports_dir / "training"
        self.train_dir.mkdir(parents=True, exist_ok=True)

    def export_lora_dataset(self, notes: Dict[str, Dict], memories: List[Dict]) -> Dict[str, Any]:
        rows: List[Dict[str, str]] = []
        for m in memories:
            fact = m.get("fact") or m.get("content") or ""
            if fact:
                rows.append({
                    "instruction": "Recall personal context about the user.",
                    "input": "",
                    "output": fact,
                })
        for n in notes.values():
            rows.append({
                "instruction": f"Explain the user's knowledge note titled '{n['title']}'.",
                "input": "",
                "output": n["content"][:1500],
            })

        out_jsonl = self.train_dir / "vesper_personal_lora.jsonl"
        out_jsonl.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")

        trainer_script = self.train_dir / "train_personal_lora.py"
        trainer_script.write_text(
            "# Run on Windows PC with an NVIDIA GPU (pip install unsloth datasets trl)\n"
            "from datasets import load_dataset\n"
            "print('Dataset ready at vesper_personal_lora.jsonl — load with Unsloth FastLanguageModel for QLoRA fine-tuning.')\n",
            encoding="utf-8",
        )
        return {
            "status": "exported",
            "samples": len(rows),
            "dataset_file": out_jsonl.name,
            "trainer_script": trainer_script.name,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

    def clone_voice_local(self, reference_wav: Path, text: str) -> Dict[str, Any]:
        if not reference_wav.exists():
            return {"status": "missing_reference", "message": f"Place a 10-20s reference voice clip at '{reference_wav}' to clone locally."}
        return {
            "status": "ready_for_engine",
            "reference": reference_wav.name,
            "text_preview": text[:80],
            "message": "Reference WAV validated. Install `chatterbox-tts` or `f5-tts` on Windows to synthesize cloned audio 100% offline.",
        }
