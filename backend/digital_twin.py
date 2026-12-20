"""VESPER OS v15 — Real-World Digital Twin Scanner (.PLY Point-Cloud Parser -> 3D Forge Assembly)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Tuple


class DigitalTwinScanner:
    """Parses ASCII .PLY point clouds from Android ARCore/depth scans into exact real-world 3D Forge bounds."""

    def parse_ply_text(self, ply_text: str, name: str = "Scanned Object") -> Dict[str, Any]:
        lines = ply_text.splitlines()
        in_header = True
        points: List[Tuple[float, float, float]] = []
        for line in lines:
            s = line.strip()
            if not s:
                continue
            if in_header:
                if s == "end_header":
                    in_header = False
                continue
            parts = s.split()
            if len(parts) >= 3:
                try:
                    points.append((float(parts[0]), float(parts[1]), float(parts[2])))
                except ValueError:
                    continue
        if not points:
            raise ValueError("No valid 3D vertex points found in .PLY scan.")

        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        zs = [p[2] for p in points]
        w = round(max(xs) - min(xs), 4)
        h = round(max(ys) - min(ys), 4)
        d = round(max(zs) - min(zs), 4)
        cx = round((max(xs) + min(xs)) / 2.0, 4)
        cy = round((max(ys) + min(ys)) / 2.0, 4)
        cz = round((max(zs) + min(zs)) / 2.0, 4)

        return {
            "name": name,
            "point_count": len(points),
            "dimensions_m": {"width_x": w, "height_y": h, "depth_z": d},
            "centroid_m": {"x": cx, "y": cy, "z": cz},
            "forge_box": {"label": name, "x": 0.0, "y": round(h / 2.0, 3), "z": 0.0, "w": max(0.1, w), "h": max(0.1, h), "d": max(0.1, d), "color": "#00e5ff"},
        }

    def import_ply_file(self, path: Path) -> Dict[str, Any]:
        return self.parse_ply_text(path.read_text(encoding="utf-8", errors="ignore"), name=path.stem)
