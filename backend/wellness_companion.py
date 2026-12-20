"""VESPER OS v13 — Emotional Intelligence & Baymax-Style Wellness Companion (Offline, Non-Diagnostic)."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any, Dict, List


class WellnessCompanion:
    """Detects stress/fatigue cues, logs wellness habits, and provides non-diagnostic comfort checklists."""

    DISCLAIMER = "Note: VESPER is a wellness companion, not a doctor. For severe pain, breathing trouble, or emergencies, contact emergency services or a licensed clinician immediately."

    def analyze_mood(self, text: str) -> Dict[str, Any]:
        low = text.lower()
        stress_words = ("stressed", "anxious", "overwhelmed", "burnt out", "burnout", "exhausted", "tired", "panic", "headache", "can't sleep")
        positive_words = ("excited", "great", "happy", "energized", "focused", "proud", "ready")
        stress_hits = [w for w in stress_words if w in low]
        pos_hits = [w for w in positive_words if w in low]

        if stress_hits:
            state = "stressed_or_fatigued"
            tip = "Try a 2-minute box-breathing reset (inhale 4s, hold 4s, exhale 4s, hold 4s), hydrate, and step away from screens for 5 minutes."
        elif pos_hits:
            state = "energized"
            tip = "Great momentum — tackle your highest-leverage deep work block while energy is high."
        else:
            state = "steady"
            tip = "Steady baseline. Remember to hydrate and take a 20-20-20 eye break every 20 minutes."

        return {
            "detected_state": state,
            "cues": stress_hits or pos_hits,
            "recommendation": tip,
            "disclaimer": self.DISCLAIMER,
            "checked_at": datetime.now(timezone.utc).isoformat(),
        }

    def first_aid_checklist(self, topic: str) -> Dict[str, Any]:
        low = topic.lower()
        guides = {
            "burn": ["Cool the area under cool (not ice-cold) running water for 10–20 minutes.", "Remove tight rings/watches near the area before swelling starts.", "Cover loosely with a clean, non-stick bandage. Seek urgent care for large, deep, or facial burns."],
            "cut": ["Apply gentle direct pressure with a clean cloth to stop bleeding.", "Rinse gently with clean water once bleeding slows.", "Cover with a sterile bandage. Seek medical care if deep, gaping, or bleeding does not stop."],
            "sprain": ["Rest the joint and avoid putting weight on it.", "Apply a cloth-wrapped ice pack for 15–20 minutes at a time.", "Elevate the limb and seek medical evaluation if you cannot bear weight or notice deformity."],
            "dehydration": ["Sip water or an oral rehydration solution slowly.", "Move to a cool, shaded environment and rest.", "Seek urgent medical care if experiencing confusion, fainting, or inability to keep fluids down."],
        }
        for key, steps in guides.items():
            if key in low:
                return {"topic": key, "steps": steps, "disclaimer": self.DISCLAIMER}
        return {
            "topic": topic,
            "steps": [
                "Check if the scene is safe and stay calm.",
                "Assess pain/comfort on a 1–10 scale and hydrate/rest if mild.",
                "Contact a licensed healthcare professional or local emergency services if symptoms worsen or feel severe.",
            ],
            "disclaimer": self.DISCLAIMER,
        }
