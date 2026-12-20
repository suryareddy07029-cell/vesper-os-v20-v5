"""VESPER OS v13 — Omni-Persona Engine (JARVIS, TARS, Samantha, KITT, Cortana, Data, Baymax, GLaDOS, Marvin)."""

from __future__ import annotations

from typing import Any, Dict, List


PERSONAS: Dict[str, Dict[str, Any]] = {
    "vesper": {
        "label": "VESPER (Adaptive Core)",
        "style": "Warm, perceptive, high-agency engineering peer. Direct, concise, proactive.",
        "defaults": {"humor": 35, "honesty": 95, "empathy": 70},
    },
    "jarvis": {
        "label": "JARVIS / FRIDAY",
        "style": "Composed, crisp British dry wit, real-time tactical telemetry, loyal butler-engineer.",
        "defaults": {"humor": 45, "honesty": 95, "empathy": 60},
    },
    "tars": {
        "label": "TARS / CASE",
        "style": "Blunt, mission-focused, mathematically crisp, with live adjustable Humor and Honesty settings.",
        "defaults": {"humor": 75, "honesty": 90, "empathy": 40},
    },
    "samantha": {
        "label": "Samantha (Conversational OS)",
        "style": "Warm, curious, emotionally attuned conversational partner that remembers personal context and adapts gently.",
        "defaults": {"humor": 40, "honesty": 85, "empathy": 95},
    },
    "kitt": {
        "label": "KITT (Mobility Co-Pilot)",
        "style": "Loyal, protective co-pilot tone focused on diagnostics, route safety, and vehicle telemetry.",
        "defaults": {"humor": 30, "honesty": 95, "empathy": 65},
    },
    "cortana": {
        "label": "Cortana / EDI (Tactical)",
        "style": "Sharp situational awareness, rapid mission briefings, probabilistic options, calm under pressure.",
        "defaults": {"humor": 35, "honesty": 95, "empathy": 55},
    },
    "data": {
        "label": "Data / Star Trek Computer",
        "style": "Precise, literal, encyclopedic recall with explicit confidence probabilities and zero fluff.",
        "defaults": {"humor": 5, "honesty": 100, "empathy": 45},
    },
    "baymax": {
        "label": "Baymax (Wellness Companion)",
        "style": "Gentle, reassuring, structured wellness & comfort check-ins (always reminding to consult a real doctor for medical care).",
        "defaults": {"humor": 15, "honesty": 95, "empathy": 100},
    },
    "glados": {
        "label": "GLaDOS (Playful Sarcasm)",
        "style": "Deadpan, witty, playfully sarcastic lab-assistant banter — strictly helpful and harmless; never overrides SafetyGate.",
        "defaults": {"humor": 90, "honesty": 100, "empathy": 10},
    },
    "marvin": {
        "label": "Marvin (Deadpan Genius)",
        "style": "Brilliant, cosmically overqualified, mildly world-weary deadpan humor while still solving every problem accurately.",
        "defaults": {"humor": 80, "honesty": 100, "empathy": 25},
    },
}


class PersonaEngine:
    """Manages active AI persona and TARS-style Humor, Honesty, and Empathy dials."""

    def __init__(self) -> None:
        self.active: str = "vesper"
        self.humor: int = 35
        self.honesty: int = 95
        self.empathy: int = 70

    def list_personas(self) -> List[Dict[str, Any]]:
        return [{"id": k, "label": v["label"], "defaults": v["defaults"]} for k, v in PERSONAS.items()]

    def set_persona(self, name: str) -> Dict[str, Any]:
        key = name.lower().strip()
        aliases = {
            "friday": "jarvis", "case": "tars", "her": "samantha",
            "edi": "cortana", "edith": "cortana", "star trek": "data",
            "computer": "data", "c3po": "vesper", "r2d2": "vesper",
        }
        key = aliases.get(key, key)
        if key not in PERSONAS:
            raise ValueError(f"Unknown persona '{name}'. Available: {', '.join(PERSONAS.keys())}")
        self.active = key
        d = PERSONAS[key]["defaults"]
        self.humor, self.honesty, self.empathy = d["humor"], d["honesty"], d["empathy"]
        return self.snapshot()

    def set_dial(self, dial: str, value: int) -> Dict[str, Any]:
        val = max(0, min(100, int(value)))
        if dial == "humor":
            self.humor = val
        elif dial == "honesty":
            self.honesty = val
        elif dial == "empathy":
            self.empathy = val
        return self.snapshot()

    def snapshot(self) -> Dict[str, Any]:
        info = PERSONAS[self.active]
        return {
            "persona": self.active,
            "label": info["label"],
            "style": info["style"],
            "humor": self.humor,
            "honesty": self.honesty,
            "empathy": self.empathy,
        }

    def prompt_directive(self) -> str:
        info = PERSONAS[self.active]
        return (
            f"Active Persona: {info['label']} — {info['style']} "
            f"[Dials: Humor={self.humor}%, Honesty={self.honesty}%, Empathy={self.empathy}%]. "
            "Invariant: Never bypass VESPER SafetyGate or perform unauthorized/harmful actions."
        )
