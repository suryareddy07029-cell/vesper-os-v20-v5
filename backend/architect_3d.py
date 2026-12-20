"""VESPER Universal 3D Forge Engine (Part 2).

Generates parametric 3D engineering assemblies across ANY domain:
- AI Robotics (Humanoid Robots, 6-DOF Robotic Arms, Autonomous Drones)
- Machines & Mechanical Engineering (Jet Turbines, Electric Motors, CNC Mills, Gearboxes)
- Vehicles (EV Hypercars, Rovers)
- Architecture (Villas, Skyscrapers, Floor Plans)
- Arbitrary custom 3D models (via modular primitives + Bill of Materials)

Exports 100% offline to:
- .STL (3D Printing — Bambu Studio, PrusaSlicer, Cura)
- .OBJ (Blender, Unreal Engine, Unity, Maya)
- .DXF (AutoCAD, Fusion 360, SolidWorks, Revit)
"""

from datetime import datetime, timezone
import math
from pathlib import Path
import re
from typing import Any, Dict, List
import uuid


class Architect3DEngine:
    def __init__(self, exports_dir: Path):
        self.exports_dir = exports_dir
        self.exports_dir.mkdir(parents=True, exist_ok=True)
        self.current_scene: Dict[str, Any] = self.generate_architecture("humanoid ai robot with lidar visor")

    @staticmethod
    def _part(
        pid: str, name: str, layer: int, x: float, y: float, z: float,
        w: float, h: float, d: float, color: str, material: str,
        shape: str = "box", opacity: float = 0.85,
    ) -> Dict[str, Any]:
        return {
            "id": pid, "name": name, "floor": layer, "shape": shape,
            "x": x, "y": y, "z": z, "w": w, "h": h, "d": d,
            "color": color, "material": material, "opacity": opacity,
        }

    def generate_architecture(self, prompt: str) -> Dict[str, Any]:
        lower = prompt.lower()
        if any(k in lower for k in ["nano", "nanobot", "nanotube", "graphene", "molecular", "atomic", "mems", "quantum dot"]):
            category, elements = "nanotechnology", self._build_nanotechnology(lower)
        elif any(k in lower for k in ["neural", "bci", "synapse", "brain", "neuromorphic", "cortex", "neuro"]):
            category, elements = "neural_interface", self._build_neural_interface(lower)
        elif any(k in lower for k in ["robot arm", "robotic arm", "manipulator", "6-dof", "6 dof"]):
            category, elements = "robotics_arm", self._build_robotic_arm()
        elif any(k in lower for k in ["humanoid", "android", "robot", "mech", "cyborg", "exoskeleton"]):
            category, elements = "ai_robotics", self._build_humanoid_robot()
        elif any(k in lower for k in ["drone", "quadcopter", "uav", "hexacopter"]):
            category, elements = "autonomous_drone", self._build_drone()
        elif any(k in lower for k in ["turbine", "engine", "motor", "gearbox", "machine", "cnc", "reactor", "generator"]):
            category, elements = "mechanical_machine", self._build_machine(lower)
        elif any(k in lower for k in ["car", "hypercar", "vehicle", "rover", "bike", "spaceship", "jet"]):
            category, elements = "vehicle_craft", self._build_vehicle()
        elif any(k in lower for k in ["house", "villa", "tower", "skyscraper", "building", "floor plan", "architect"]):
            category, elements = "architecture", self._build_architecture(lower)
        else:
            category, elements = "custom_3d_model", self._build_custom_assembly(prompt)

        scene_id = f"vesper3d_{uuid.uuid4().hex[:8]}"
        obj_file = f"{scene_id}.obj"
        stl_file = f"{scene_id}.stl"
        dxf_file = f"{scene_id}.dxf"

        self._export_obj(elements, self.exports_dir / obj_file)
        self._export_stl(elements, self.exports_dir / stl_file)
        self._export_dxf(elements, self.exports_dir / dxf_file)

        bom = [
            {"id": e["id"], "part": e["name"], "material": e["material"], "dimensions_mm": f"{round(e['w']*10)}x{round(e['h']*10)}x{round(e['d']*10)}"}
            for e in elements
        ]
        max_layer = max((e["floor"] for e in elements), default=1)
        self.current_scene = {
            "id": scene_id,
            "category": category,
            "title": prompt.strip().title(),
            "floors": max_layer,
            "part_count": len(elements),
            "exploded": False,
            "wireframe": False,
            "nano_assembly": True,
            "elements": elements,
            "bom": bom,
            "obj_file": obj_file,
            "stl_file": stl_file,
            "dxf_file": dxf_file,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        return self.current_scene


    def _build_nanotechnology(self, lower: str) -> List[Dict[str, Any]]:
        """Generates a 3D Carbon Nanotube / Graphene Molecular Lattice + Nanobot Actuator Assembly."""
        P = self._part
        parts: List[Dict[str, Any]] = [
            P("nano_substrate", "Graphene Monolayer Substrate", 0, 0, -4, 0, 120, 4, 120, "#102438", "graphene_lattice", "box", 0.75),
            P("nano_core", "Molecular Piezo-Actuator Core", 2, 0, 48, 0, 34, 44, 34, "#00e5ff", "diamondoid_carbon", "cylinder", 0.88),
            P("nano_biosensor", "Optical Plasmonic Biosensor Tip", 4, 0, 96, 0, 18, 22, 18, "#00e676", "gold_nanoparticle", "cylinder", 0.95),
        ]
        # Helical 3D ring of carbon-nanotube lattice nodes
        for ring in range(3):
            y_pos = 16 + ring * 26
            for i in range(6):
                ang = (i / 6.0) * math.pi * 2.0 + ring * 0.52
                r = 38.0
                parts.append(
                    P(
                        f"cnt_node_{ring}_{i}",
                        f"Carbon Lattice Node R{ring+1}-{i+1}",
                        ring + 1,
                        round(math.cos(ang) * r, 2),
                        y_pos,
                        round(math.sin(ang) * r, 2),
                        10, 10, 10,
                        "#64ffda" if ring % 2 == 0 else "#4fc3f7",
                        "carbon_nanotube",
                        "cylinder",
                        0.92,
                    )
                )
        return parts

    def _build_neural_interface(self, lower: str) -> List[Dict[str, Any]]:
        """Generates a 3D Neuromorphic Cortex Mesh & Non-Invasive Photonic BCI Halo."""
        P = self._part
        parts: List[Dict[str, Any]] = [
            P("bci_base", "Neuromorphic Photonic Substrate", 0, 0, 0, 0, 110, 8, 110, "#182842", "silicon_photonics", "cylinder", 0.85),
            P("bci_halo", "Non-Invasive EEG/Optical BCI Halo Ring", 3, 0, 88, 0, 96, 10, 96, "#00e5ff", "titanium_bio_polymer", "cylinder", 0.55),
            P("cortex_core", "Spiking Neural Core (LIF Processor)", 2, 0, 42, 0, 42, 32, 42, "#ffb300", "memristor_crossbar", "box", 0.92),
        ]
        # 3-layer 3D neural synapse nodes (Sensory -> Hidden -> Executive)
        layer_colors = ["#00e676", "#00e5ff", "#ff4081"]
        for layer in range(3):
            y_pos = 20 + layer * 30
            for idx in range(4):
                ang = (idx / 4.0) * math.pi * 2.0 + layer * 0.4
                r = 44.0 - layer * 6.0
                parts.append(
                    P(
                        f"synapse_L{layer}_{idx}",
                        f"Synaptic Node L{layer+1}-{idx+1}",
                        layer + 1,
                        round(math.cos(ang) * r, 2),
                        y_pos,
                        round(math.sin(ang) * r, 2),
                        12, 12, 12,
                        layer_colors[layer],
                        "photonic_waveguide",
                        "cylinder",
                        0.95,
                    )
                )
        return parts

    def _build_humanoid_robot(self) -> List[Dict[str, Any]]:
        P = self._part
        return [
            P("base_pad", "Calibration Stand", 0, 0, -6, 0, 120, 6, 100, "#1e2d44", "anodized_aluminum", "box", 0.9),
            P("left_foot", "Left Foot Actuator", 1, -24, 0, 6, 22, 10, 38, "#334e6f", "titanium_alloy"),
            P("right_foot", "Right Foot Actuator", 1, 24, 0, 6, 22, 10, 38, "#334e6f", "titanium_alloy"),
            P("left_leg", "Left Leg Servo Frame", 1, -24, 10, 0, 18, 68, 20, "#4fc3f7", "carbon_fiber"),
            P("right_leg", "Right Leg Servo Frame", 1, 24, 10, 0, 18, 68, 20, "#4fc3f7", "carbon_fiber"),
            P("pelvis", "Pelvic Gimbal Hub", 2, 0, 78, 0, 66, 18, 30, "#2b4263", "titanium_alloy"),
            P("torso", "Armored Chassis & AI Compute Spine", 3, 0, 96, 0, 76, 68, 38, "#00e5ff", "carbon_composite", "box", 0.55),
            P("core_reactor", "Neural Power Core", 3, 0, 122, 16, 22, 22, 14, "#ffb300", "solid_state_battery", "cylinder", 0.95),
            P("left_arm", "Left 6-DOF Manipulator Arm", 3, -52, 92, 0, 16, 68, 16, "#64ffda", "carbon_fiber"),
            P("right_arm", "Right 6-DOF Manipulator Arm", 3, 52, 92, 0, 16, 68, 16, "#64ffda", "carbon_fiber"),
            P("neck_joint", "3-Axis Cervical Gimbal", 4, 0, 164, 0, 16, 12, 16, "#ffb300", "titanium_alloy", "cylinder"),
            P("head_shell", "AI Cranium & Stereo Cameras", 4, 0, 176, 0, 36, 36, 38, "#00e5ff", "polycarbonate", "box", 0.72),
            P("lidar_visor", "360° Solid-State LiDAR Visor", 4, 0, 190, 18, 32, 10, 8, "#00e676", "optical_glass", "box", 0.95),
        ]

    def _build_robotic_arm(self) -> List[Dict[str, Any]]:
        P = self._part
        return [
            P("pedestal", "Heavy Turntable Base (Axis 1)", 0, 0, 0, 0, 70, 22, 70, "#263852", "cast_steel", "cylinder"),
            P("shoulder_hub", "Shoulder Harmonic Drive (Axis 2)", 1, 0, 22, 0, 34, 30, 34, "#ffb300", "titanium_alloy", "cylinder"),
            P("upper_boom", "Upper Structural Boom", 2, 18, 48, 0, 22, 86, 22, "#00e5ff", "carbon_fiber"),
            P("elbow_joint", "Elbow Actuator (Axis 3)", 3, 30, 130, 0, 26, 26, 28, "#ffb300", "titanium_alloy", "cylinder"),
            P("forearm", "Forearm Reach Link (Axis 4)", 4, 68, 138, 0, 78, 18, 18, "#4fc3f7", "aluminum_7075"),
            P("wrist", "2-Axis Precision Wrist (Axis 5-6)", 5, 112, 136, 0, 20, 20, 20, "#64ffda", "titanium_alloy"),
            P("gripper", "Adaptive Parallel Gripper", 5, 130, 132, 0, 22, 26, 14, "#00e676", "hardened_steel"),
        ]

    def _build_drone(self) -> List[Dict[str, Any]]:
        P = self._part
        return [
            P("airframe", "Carbon Monocoque Body & Flight Controller", 1, 0, 30, 0, 68, 18, 86, "#00e5ff", "carbon_fiber", "box", 0.75),
            P("battery", "High-Density LiPo Pack", 2, 0, 48, 0, 46, 14, 58, "#ffb300", "lithium_pack"),
            P("gimbal_cam", "3-Axis 4K Thermal + Optical Gimbal", 0, 0, 12, 34, 24, 20, 24, "#00e676", "optical_housing"),
            P("arm_fl", "Front-Left Motor Boom", 1, -55, 34, 48, 62, 8, 10, "#4fc3f7", "carbon_tube"),
            P("arm_fr", "Front-Right Motor Boom", 1, 55, 34, 48, 62, 8, 10, "#4fc3f7", "carbon_tube"),
            P("arm_rl", "Rear-Left Motor Boom", 1, -55, 34, -48, 62, 8, 10, "#4fc3f7", "carbon_tube"),
            P("arm_rr", "Rear-Right Motor Boom", 1, 55, 34, -48, 62, 8, 10, "#4fc3f7", "carbon_tube"),
            P("rotor_fl", "Brushless Rotor FL", 2, -82, 42, 52, 46, 4, 46, "#64ffda", "composite_blade", "cylinder", 0.55),
            P("rotor_fr", "Brushless Rotor FR", 2, 82, 42, 52, 46, 4, 46, "#64ffda", "composite_blade", "cylinder", 0.55),
            P("rotor_rl", "Brushless Rotor RL", 2, -82, 42, -52, 46, 4, 46, "#64ffda", "composite_blade", "cylinder", 0.55),
            P("rotor_rr", "Brushless Rotor RR", 2, 82, 42, -52, 46, 4, 46, "#64ffda", "composite_blade", "cylinder", 0.55),
        ]

    def _build_machine(self, lower: str) -> List[Dict[str, Any]]:
        P = self._part
        return [
            P("chassis_bed", "Vibration-Damped Machine Bed", 0, 0, 0, 0, 180, 14, 110, "#1e2d44", "cast_iron"),
            P("intake_shroud", "Intake Cowling / Outer Stator", 1, -54, 14, 0, 56, 78, 78, "#00e5ff", "titanium_alloy", "cylinder", 0.55),
            P("compressor", "Multi-Stage Rotor & Impeller Core", 2, 0, 22, 0, 74, 62, 62, "#ffb300", "inconel_718", "cylinder", 0.85),
            P("main_shaft", "High-RPM Central Drive Shaft", 2, 0, 48, 0, 172, 14, 14, "#64ffda", "chromoly_steel", "cylinder", 0.95),
            P("exhaust_nozzle", "Exhaust Diffuser / Output Coupling", 1, 62, 24, 0, 48, 56, 56, "#4fc3f7", "ceramic_matrix", "cylinder", 0.72),
            P("control_ecu", "AI Telemetry & Thermal Control Box", 3, 0, 92, -32, 54, 24, 28, "#00e676", "enclosure_al"),
        ]

    def _build_vehicle(self) -> List[Dict[str, Any]]:
        P = self._part
        return [
            P("skateboard", "EV Skateboard Battery Chassis", 1, 0, 16, 0, 190, 16, 92, "#263852", "aluminum_carbon"),
            P("body_shell", "Aerodynamic Composite Body", 2, 0, 32, 0, 184, 28, 94, "#00e5ff", "carbon_fiber", "box", 0.65),
            P("canopy", "Panoramic Glass Cockpit", 3, -8, 60, 0, 96, 26, 74, "#64ffda", "tempered_glass", "box", 0.45),
            P("spoiler", "Active Aero Rear Wing", 3, -86, 62, 0, 20, 8, 92, "#ffb300", "carbon_fiber"),
            P("wheel_fl", "Front-Left Hub Motor Wheel", 0, 62, 0, 48, 34, 34, 16, "#4fc3f7", "rubber_alloy", "cylinder"),
            P("wheel_fr", "Front-Right Hub Motor Wheel", 0, 62, 0, -48, 34, 34, 16, "#4fc3f7", "rubber_alloy", "cylinder"),
            P("wheel_rl", "Rear-Left Hub Motor Wheel", 0, -62, 0, 48, 36, 36, 18, "#4fc3f7", "rubber_alloy", "cylinder"),
            P("wheel_rr", "Rear-Right Hub Motor Wheel", 0, -62, 0, -48, 36, 36, 18, "#4fc3f7", "rubber_alloy", "cylinder"),
        ]

    def _build_architecture(self, lower: str) -> List[Dict[str, Any]]:
        P = self._part
        floors = 2
        m = re.search(r"(\d+)\s*(?:story|storey|stories|floor|floors)", lower)
        if m:
            floors = max(1, min(12, int(m.group(1))))
        elif "skyscraper" in lower or "tower" in lower:
            floors = 6
        is_tower = "tower" in lower or "skyscraper" in lower or floors >= 4
        base_w, base_d, floor_h = (120, 120, 34) if is_tower else (170, 130, 34)
        els = [P("foundation", "Reinforced Foundation", 0, 0, -10, 0, base_w + 50, 10, base_d + 50, "#1e2d44", "concrete")]
        for f in range(floors):
            yb = f * floor_h
            w = max(70, base_w - (f * 10 if is_tower and f >= 2 else 0))
            d = max(70, base_d - (f * 10 if is_tower and f >= 2 else 0))
            els.append(P(f"slab_{f+1}", f"Floor {f+1} Slab", f + 1, 0, yb, 0, w + 8, 5, d + 8, "#334e6f", "steel"))
            els.append(P(f"body_{f+1}", f"Floor {f+1} Facade", f + 1, 0, yb + 5, 0, w, floor_h - 5, d, "#00e5ff", "glass", "box", 0.42))
            els.append(P(f"core_{f+1}", f"Floor {f+1} Core", f + 1, -w * 0.15, yb + 5, 0, w * 0.34, floor_h - 6, d * 0.34, "#ffb300", "timber_core", "box", 0.78))
        els.append(P("roof", "Solar Roof Canopy", floors + 1, 0, floors * floor_h, 0, base_w * 0.92, 6, base_d * 0.92, "#64ffda", "solar_glass"))
        if any(k in lower for k in ["pool", "villa"]):
            els.append(P("pool", "Infinity Pool", floors + 1 if "rooftop" in lower else 0, 0 if "rooftop" in lower else base_w * 0.65, floors * floor_h + 6 if "rooftop" in lower else 0, 20, 64, 6, 36, "#00b0ff", "water"))
        return els

    def _build_custom_assembly(self, prompt: str) -> List[Dict[str, Any]]:
        P = self._part
        return [
            P("base_module", f"{prompt[:28]} — Base Frame", 0, 0, 0, 0, 130, 14, 110, "#263852", "aluminum_6061"),
            P("primary_hull", f"{prompt[:28]} — Primary Housing", 1, 0, 14, 0, 108, 58, 86, "#00e5ff", "composite_shell", "box", 0.58),
            P("internal_core", "Central Functional Core", 2, 0, 24, 0, 52, 42, 52, "#ffb300", "titanium_core", "cylinder", 0.9),
            P("sensor_array", "Top Interface & Sensor Array", 3, 0, 72, 0, 64, 16, 48, "#00e676", "optical_module"),
        ]

    def modify_current(self, instruction: str) -> Dict[str, Any]:
        lower = instruction.lower()
        if "explode" in lower:
            self.current_scene["exploded"] = "collapse" not in lower and "unexplode" not in lower
        if "wireframe" in lower or "blueprint" in lower:
            self.current_scene["wireframe"] = "solid" not in lower
        return self.current_scene

    @staticmethod
    def _box_triangles(el: Dict[str, Any]):
        cx, y0, cz = el["x"] / 10.0, el["y"] / 10.0, el["z"] / 10.0
        hw, h, hd = el["w"] / 20.0, el["h"] / 10.0, el["d"] / 20.0
        v = [
            (cx - hw, y0, cz - hd), (cx + hw, y0, cz - hd), (cx + hw, y0, cz + hd), (cx - hw, y0, cz + hd),
            (cx - hw, y0 + h, cz - hd), (cx + hw, y0 + h, cz - hd), (cx + hw, y0 + h, cz + hd), (cx - hw, y0 + h, cz + hd),
        ]
        quads = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        tris = []
        for a, b, c, d in quads:
            tris.append((v[a], v[b], v[c]))
            tris.append((v[a], v[c], v[d]))
        return v, quads, tris

    def _export_obj(self, elements: List[Dict[str, Any]], path: Path) -> None:
        lines = ["# Exported by VESPER OS v9 Universal 3D Forge"]
        v_off = 1
        for el in elements:
            verts, quads, _ = self._box_triangles(el)
            lines.append(f"o {el['id']}")
            for vx, vy, vz in verts:
                lines.append(f"v {vx:.3f} {vy:.3f} {vz:.3f}")
            for a, b, c, d in quads:
                lines.append(f"f {v_off+a} {v_off+b} {v_off+c} {v_off+d}")
            v_off += 8
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _export_stl(self, elements: List[Dict[str, Any]], path: Path) -> None:
        """Export 3D-printable ASCII .STL mesh for Bambu Studio / PrusaSlicer / Cura."""
        lines = ["solid vesper_3d_assembly"]
        for el in elements:
            _, _, tris = self._box_triangles(el)
            for p1, p2, p3 in tris:
                lines.append("  facet normal 0 0 0")
                lines.append("    outer loop")
                lines.append(f"      vertex {p1[0]:.4f} {p1[1]:.4f} {p1[2]:.4f}")
                lines.append(f"      vertex {p2[0]:.4f} {p2[1]:.4f} {p2[2]:.4f}")
                lines.append(f"      vertex {p3[0]:.4f} {p3[1]:.4f} {p3[2]:.4f}")
                lines.append("    endloop")
                lines.append("  endfacet")
        lines.append("endsolid vesper_3d_assembly")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    @staticmethod
    def _export_dxf(elements: List[Dict[str, Any]], path: Path) -> None:
        lines = ["0", "SECTION", "2", "ENTITIES"]
        for el in elements:
            cx, cz = el["x"] / 10.0, el["z"] / 10.0
            hw, hd = el["w"] / 20.0, el["d"] / 20.0
            elev = el["y"] / 10.0
            layer = f"LAYER_{el['floor']}"
            corners = [(cx - hw, cz - hd), (cx + hw, cz - hd), (cx + hw, cz + hd), (cx - hw, cz + hd)]
            for i in range(4):
                x1, y1 = corners[i]
                x2, y2 = corners[(i + 1) % 4]
                lines.extend(["0", "LINE", "8", layer, "10", f"{x1:.3f}", "20", f"{y1:.3f}", "30", f"{elev:.3f}", "11", f"{x2:.3f}", "21", f"{y2:.3f}", "31", f"{elev:.3f}"])
        lines.extend(["0", "ENDSEC", "0", "EOF"])
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
