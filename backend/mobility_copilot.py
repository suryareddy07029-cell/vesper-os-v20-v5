"""VESPER OS v13 — KITT-Inspired Vehicle Diagnostics (OBD-II DTC Decoder) & Drive Mode Co-Pilot."""

from __future__ import annotations

from typing import Any, Dict, List


DTC_DATABASE: Dict[str, Dict[str, str]] = {
    "P0300": {"severity": "HIGH", "meaning": "Random/Multiple Cylinder Misfire Detected", "action": "Reduce speed, avoid heavy acceleration, inspect spark plugs/coils/fuel injectors."},
    "P0420": {"severity": "MEDIUM", "meaning": "Catalyst System Efficiency Below Threshold (Bank 1)", "action": "Safe to drive short distance; inspect O2 sensors and catalytic converter."},
    "P0171": {"severity": "MEDIUM", "meaning": "System Too Lean (Bank 1)", "action": "Check for vacuum leaks, dirty MAF sensor, or low fuel pressure."},
    "P0128": {"severity": "LOW", "meaning": "Coolant Thermostat Below Regulating Temperature", "action": "Likely stuck-open thermostat; schedule service soon."},
    "P0562": {"severity": "HIGH", "meaning": "System Voltage Low", "action": "Check battery terminals and alternator charging output immediately."},
    "U0100": {"severity": "HIGH", "meaning": "Lost Communication With ECM/PCM", "action": "Inspect CAN bus wiring, fuses, and battery voltage."},
}


class MobilityCoPilot:
    """Decodes standard OBD-II fault codes and evaluates vehicle telemetry offline."""

    def decode_dtc(self, code: str) -> Dict[str, Any]:
        c = code.upper().strip()
        if c in DTC_DATABASE:
            return {"code": c, **DTC_DATABASE[c]}
        prefix_map = {"P": "Powertrain", "B": "Body", "C": "Chassis", "U": "Network/CAN Bus"}
        sys_name = prefix_map.get(c[:1], "Unknown System")
        return {
            "code": c,
            "severity": "UNKNOWN",
            "meaning": f"Standard {sys_name} diagnostic trouble code ({c})",
            "action": "Connect an ELM327 OBD-II reader or consult your vehicle service manual for OEM-specific definition.",
        }

    def evaluate_telemetry(self, rpm: int = 800, speed_kmh: float = 0.0, coolant_c: float = 88.0, battery_v: float = 13.8) -> Dict[str, Any]:
        alerts: List[str] = []
        if coolant_c >= 105.0:
            alerts.append(f"OVERHEAT WARNING: Coolant at {coolant_c}°C — pull over safely.")
        if battery_v < 11.9:
            alerts.append(f"LOW BATTERY: {battery_v}V — alternator or battery check needed.")
        if rpm > 6200:
            alerts.append(f"HIGH RPM: {rpm} RPM.")
        return {
            "status": "ALERT" if alerts else "NOMINAL",
            "telemetry": {"rpm": rpm, "speed_kmh": speed_kmh, "coolant_c": coolant_c, "battery_v": battery_v},
            "alerts": alerts,
        }
