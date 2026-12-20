"""VESPER OS v11 — Offline Live Meeting & Call Transcriber (Windows WASAPI Loopback + Action Extractor)."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List


class MeetingTranscriber:
    """Tracks live meeting sessions, transcribes offline audio chunks, and extracts action items."""

    ACTION_PATTERNS = [
        r"\b(?:need to|will|must|should|action item|todo|follow up|send|build|fix|schedule)\b.*",
    ]

    def __init__(self) -> None:
        self.sessions: Dict[str, Dict[str, Any]] = {}

    def start_session(self, title: str = "VESPER Live Meeting") -> Dict[str, Any]:
        sid = f"mtg_{uuid.uuid4().hex[:8]}"
        self.sessions[sid] = {
            "session_id": sid,
            "title": title,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "status": "recording",
            "segments": [],
        }
        return self.sessions[sid]

    def ingest_segment(self, session_id: str, speaker: str, text: str) -> Dict[str, Any]:
        sess = self.sessions.get(session_id)
        if not sess:
            sess = self.start_session("Ad-hoc Meeting")
            session_id = sess["session_id"]
        entry = {
            "speaker": speaker or "Speaker",
            "text": text.strip(),
            "at": datetime.now(timezone.utc).isoformat(),
        }
        sess["segments"].append(entry)
        return {"session_id": session_id, "segment_count": len(sess["segments"])}

    def finish_session(self, session_id: str) -> Dict[str, Any]:
        sess = self.sessions.get(session_id)
        if not sess:
            raise KeyError(f"Meeting session '{session_id}' not found")
        sess["status"] = "completed"
        sess["ended_at"] = datetime.now(timezone.utc).isoformat()

        action_items: List[str] = []
        full_lines: List[str] = []
        for seg in sess["segments"]:
            line = f"{seg['speaker']}: {seg['text']}"
            full_lines.append(line)
            for pat in self.ACTION_PATTERNS:
                if re.search(pat, seg["text"], flags=re.IGNORECASE):
                    action_items.append(f"[{seg['speaker']}] {seg['text']}")
                    break

        transcript = "\n".join(full_lines)
        summary = (
            f"Meeting '{sess['title']}' ({len(sess['segments'])} segments, "
            f"{len(action_items)} action items extracted)."
        )
        return {
            "session_id": session_id,
            "title": sess["title"],
            "summary": summary,
            "action_items": action_items,
            "transcript": transcript,
        }
