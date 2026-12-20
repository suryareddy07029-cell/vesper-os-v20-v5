"""VESPER OS v15 — Offline BCI (EEG Alpha/Beta/Theta) & Wearable HRV Bio-Signal Bridge."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict


class BioSignalBridge:
    """Interprets OpenBCI/Muse EEG band powers and wearable HRV/HR telemetry offline."""

    def analyze_state(
        self,
        alpha: float = 0.35,
        beta: float = 0.45,
        theta: float = 0.20,
        hr_bpm: float = 70.0,
        hrv_ms: float = 55.0,
    ) -> Dict[str, Any]:
        denom = max(0.01, alpha + theta)
        focus_index = round(beta / denom, 3)

        if hrv_ms < 30.0 or hr_bpm > 105.0:
            cognitive_state = "HIGH_STRESS_OR_FATIGUE"
            action = "Switch VESPER to calm pace, defer non-urgent alerts, and take a 5-minute recovery break."
        elif focus_index >= 0.85:
            cognitive_state = "DEEP_FOCUS_FLOW"
            action = "Enable Focus/DND mode and silence non-critical notifications to protect deep work."
        elif theta > alpha and theta > beta:
            cognitive_state = "CREATIVE_OR_DROWSY"
            action = "Ideal for brainstorming/ideation; avoid high-risk decisions if drowsy."
        else:
            cognitive_state = "BALANCED_READY"
            action = "Balanced cognitive baseline — ready for normal interactive engineering."

        return {
            "cognitive_state": cognitive_state,
            "focus_index": focus_index,
            "bands": {"alpha": alpha, "beta": beta, "theta": theta},
            "wearable": {"hr_bpm": hr_bpm, "hrv_ms": hrv_ms},
            "adaptive_recommendation": action,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
