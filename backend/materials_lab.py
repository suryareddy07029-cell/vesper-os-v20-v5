"""VESPER OS v16 — Offline Molecular Formula, Molar Mass & Robotics/Battery Materials Lab."""

from __future__ import annotations

import re
from typing import Any, Dict, List


ATOMIC_MASS = {
    "H": 1.008, "He": 4.0026, "Li": 6.94, "Be": 9.0122, "B": 10.81, "C": 12.011, "N": 14.007, "O": 15.999, "F": 18.998,
    "Na": 22.99, "Mg": 24.305, "Al": 26.982, "Si": 28.085, "P": 30.974, "S": 32.06, "Cl": 35.45,
    "K": 39.098, "Ca": 40.078, "Ti": 47.867, "V": 50.942, "Cr": 51.996, "Mn": 54.938, "Fe": 55.845,
    "Co": 58.933, "Ni": 58.693, "Cu": 63.546, "Zn": 65.38, "Ag": 107.868, "Sn": 118.71, "W": 183.84, "Au": 196.967, "Pb": 207.2,
}

ENGINEERING_MATERIALS = [
    {"name": "Carbon Fiber (CFRP)", "type": "structural", "density_g_cm3": 1.6, "tensile_mpa": 1500, "max_temp_c": 180, "best_for": "Drone frames, robotic arms, ultra-light shells"},
    {"name": "Titanium Ti-6Al-4V", "type": "structural", "density_g_cm3": 4.43, "tensile_mpa": 950, "max_temp_c": 400, "best_for": "High-load robot joints, turbine brackets, aerospace"},
    {"name": "Aluminum 7075-T6", "type": "structural", "density_g_cm3": 2.81, "tensile_mpa": 572, "max_temp_c": 150, "best_for": "CNC chassis, gearboxes, cost-effective robotics"},
    {"name": "PEEK Polymer", "type": "structural", "density_g_cm3": 1.32, "tensile_mpa": 100, "max_temp_c": 250, "best_for": "3D-printed high-temp gears, insulators, bearings"},
    {"name": "LiFePO4 (LFP)", "type": "battery", "energy_wh_kg": 160, "cycle_life": 3500, "thermal_safety": "Very High", "best_for": "Safe long-life ground robots & home storage"},
    {"name": "Li-Ion NMC-811", "type": "battery", "energy_wh_kg": 265, "cycle_life": 1200, "thermal_safety": "Medium", "best_for": "Long-range drones, humanoids, EVs"},
    {"name": "Solid-State Li-Metal", "type": "battery", "energy_wh_kg": 400, "cycle_life": 1000, "thermal_safety": "High", "best_for": "Next-gen high-endurance robotics & aviation"},
]


class MaterialsChemistryLab:
    """Computes exact molar masses/composition and ranks structural/battery materials offline."""

    @staticmethod
    def parse_formula(formula: str) -> Dict[str, int]:
        tokens = re.findall(r"([A-Z][a-z]?|\(|\)|\d+)", formula.strip())
        stack: List[Dict[str, int]] = [{}]
        i = 0
        while i < len(tokens):
            tok = tokens[i]
            if tok == "(":
                stack.append({})
            elif tok == ")":
                group = stack.pop()
                mult = 1
                if i + 1 < len(tokens) and tokens[i + 1].isdigit():
                    mult = int(tokens[i + 1])
                    i += 1
                for el, cnt in group.items():
                    stack[-1][el] = stack[-1].get(el, 0) + cnt * mult
            elif tok[0].isupper():
                cnt = 1
                if i + 1 < len(tokens) and tokens[i + 1].isdigit():
                    cnt = int(tokens[i + 1])
                    i += 1
                stack[-1][tok] = stack[-1].get(tok, 0) + cnt
            i += 1
        return stack[0]

    def analyze_compound(self, formula: str) -> Dict[str, Any]:
        counts = self.parse_formula(formula)
        if not counts:
            raise ValueError(f"Could not parse chemical formula: {formula}")
        total = 0.0
        breakdown: Dict[str, Dict[str, float]] = {}
        for el, cnt in counts.items():
            if el not in ATOMIC_MASS:
                raise ValueError(f"Unknown element symbol: {el}")
            mass = ATOMIC_MASS[el] * cnt
            total += mass
            breakdown[el] = {"atoms": cnt, "mass_g_mol": round(mass, 4)}
        for el in breakdown:
            breakdown[el]["mass_percent"] = round((breakdown[el]["mass_g_mol"] / total) * 100.0, 2)
        return {"formula": formula, "molar_mass_g_mol": round(total, 4), "composition": breakdown}

    def recommend_materials(self, category: str = "structural") -> List[Dict[str, Any]]:
        cat = category.lower().strip()
        items = [m for m in ENGINEERING_MATERIALS if m["type"] == cat] or ENGINEERING_MATERIALS
        if cat == "structural":
            for m in items:
                m = dict(m)
            return sorted(
                [{**m, "specific_strength": round(m["tensile_mpa"] / m["density_g_cm3"], 1)} for m in items],
                key=lambda x: x["specific_strength"],
                reverse=True,
            )
        return sorted(items, key=lambda x: x.get("energy_wh_kg", 0), reverse=True)
