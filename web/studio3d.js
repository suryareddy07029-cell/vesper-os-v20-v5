/**
 * VESPER OS v20 — Three.js PBR 3D Studio & Interactive Part-by-Part CAD Engine
 * Features:
 * - Real Three.js WebGL PBR renderer (Hologram, Realistic Studio PBR, Blueprint)
 * - 4 detailed multi-part curved presets (6-DOF Arm, Humanoid Mech, Stealth Drone, Hypercar)
 * - Generate ANY object in 3D via your saved Gemini/Groq/OpenRouter/OpenAI/Claude key
 * - Interactive tap-to-inspect raycaster + Parts Tree (Hide, Solo, Delete, Color, Material)
 * - True 3D radial Explode slider (0-100%) + Undo/Reset history
 * - Voice & text live editing: "remove spoiler", "add twin thrusters", "make visor gold"
 * - "Original Realistic View": captures live edited 3D viewport -> Gemini Image Gen studio photo
 * - Optional Tripo3D API v3 (.GLB) high-poly textured mesh loader with mesh-level part inspection
 */
(() => {
  const COLOR_MAP = {
    red: "#ef4444", crimson: "#dc2626", blue: "#3b82f6", cyan: "#00e5ff",
    aqua: "#00e5ff", teal: "#14b8a6", green: "#10b981", emerald: "#00e676",
    yellow: "#facc15", gold: "#f59e0b", orange: "#f97316", purple: "#8b5cf6",
    violet: "#a78bfa", pink: "#ec4899", white: "#f1f5f9", silver: "#cbd5e1",
    chrome: "#e2e8f0", gray: "#64748b", grey: "#64748b", black: "#111827",
    titanium: "#94a3b8", bronze: "#b45309", copper: "#c2410c"
  };

  const MATERIAL_PRESETS = {
    metal:    { metalness: 0.85, roughness: 0.28 },
    titanium: { metalness: 0.88, roughness: 0.34 },
    chrome:   { metalness: 0.96, roughness: 0.08 },
    gold:     { metalness: 0.94, roughness: 0.16, colorOverride: "#f5b942" },
    carbon:   { metalness: 0.35, roughness: 0.48 },
    glass:    { metalness: 0.1,  roughness: 0.06, transparent: true, opacity: 0.42 },
    emissive: { metalness: 0.2,  roughness: 0.2,  emissiveBoost: 0.95 },
    glow:     { metalness: 0.2,  roughness: 0.2,  emissiveBoost: 0.95 },
    rubber:   { metalness: 0.05, roughness: 0.88 },
    matte:    { metalness: 0.12, roughness: 0.72 },
    ceramic:  { metalness: 0.15, roughness: 0.22 }
  };

  const PRESETS = {
    arm: {
      title: "6-DOF Autonomous Robotic Arm",
      category: "robotics",
      parts: [
        { id: "base_plate", name: "Heavy Turntable Base", shape: "cylinder", pos: [0, 0.25, 0], size: [1.3, 0.5, 1.3], color: "#1e293b", material: "titanium", desc: "Cast steel anchor flange with M6 bolt ring" },
        { id: "rotary_collar", name: "Axis-1 Rotary Collar", shape: "cylinder", pos: [0, 0.68, 0], size: [0.9, 0.38, 0.9], color: "#38bdf8", material: "metal", desc: "360° harmonic drive azimuth ring" },
        { id: "shoulder_hub", name: "Shoulder Servo Housing", shape: "sphere", pos: [0, 1.15, 0], size: [0.68, 0.68, 0.68], color: "#f59e0b", material: "gold", desc: "Axis-2 high-torque brushless servo actuator" },
        { id: "upper_boom", name: "Upper Carbon Boom", shape: "box", pos: [0.42, 2.05, 0], rot: [0, 0, -0.38], size: [0.42, 1.85, 0.42], color: "#1e293b", material: "carbon", desc: "Hollow woven CFRP structural boom" },
        { id: "hydraulic_rod", name: "Hydraulic Stabilizer Cylinder", shape: "cylinder", pos: [-0.08, 1.75, 0.28], rot: [0, 0, -0.35], size: [0.14, 1.25, 0.14], color: "#e2e8f0", material: "chrome", desc: "Precision linear damping piston" },
        { id: "elbow_joint", name: "Elbow Harmonic Joint", shape: "cylinder", pos: [0.85, 2.85, 0], rot: [1.57, 0, 0], size: [0.54, 0.58, 0.54], color: "#f59e0b", material: "gold", desc: "Axis-3 precision cycloidal reducer" },
        { id: "elbow_led", name: "Elbow Telemetry Ring", shape: "torus", pos: [0.85, 2.85, 0.3], size: [0.3, 0.05, 0.3], color: "#00e5ff", material: "emissive", desc: "Live torque & thermal status halo" },
        { id: "forearm", name: "Forearm Reach Tube", shape: "cylinder", pos: [1.75, 2.95, 0], rot: [0, 0, -1.48], size: [0.32, 1.65, 0.32], color: "#94a3b8", material: "titanium", desc: "Aerospace 7075 aluminum forearm tube" },
        { id: "wrist_gimbal", name: "2-Axis Precision Wrist", shape: "sphere", pos: [2.62, 3.02, 0], size: [0.38, 0.38, 0.38], color: "#00e5ff", material: "metal", desc: "Axis 5 & 6 pitch/roll differential wrist" },
        { id: "gripper_palm", name: "Gripper Actuator Mount", shape: "box", pos: [2.98, 3.02, 0], size: [0.34, 0.42, 0.46], color: "#334155", material: "metal", desc: "Force-sensing parallel gripper hub" },
        { id: "claw_top", name: "Upper Adaptive Jaw", shape: "box", pos: [3.34, 3.22, 0], rot: [0, 0, -0.15], size: [0.55, 0.12, 0.22], color: "#00e676", material: "metal", desc: "Tactile upper jaw finger" },
        { id: "claw_bottom", name: "Lower Adaptive Jaw", shape: "box", pos: [3.34, 2.82, 0], rot: [0, 0, 0.15], size: [0.55, 0.12, 0.22], color: "#00e676", material: "metal", desc: "Tactile lower jaw finger" },
        { id: "optical_sensor", name: "Wrist Depth Camera", shape: "cylinder", pos: [2.95, 3.3, 0], rot: [0, 0, 1.57], size: [0.14, 0.24, 0.14], color: "#00e5ff", material: "glass", desc: "Stereo vision pick-and-place optic" }
      ]
    },
    humanoid: {
      title: "VESPER Mark-XX Humanoid Mech",
      category: "humanoid",
      parts: [
        { id: "foot_l", name: "Left Stabilizer Boot", shape: "box", pos: [-0.52, 0.16, 0.12], size: [0.48, 0.32, 0.85], color: "#1e293b", material: "titanium", desc: "Force-torque sole with shock absorbers" },
        { id: "foot_r", name: "Right Stabilizer Boot", shape: "box", pos: [0.52, 0.16, 0.12], size: [0.48, 0.32, 0.85], color: "#1e293b", material: "titanium", desc: "Force-torque sole with shock absorbers" },
        { id: "shin_l", name: "Left Lower Leg Actuator", shape: "cylinder", pos: [-0.52, 0.92, 0], size: [0.34, 1.2, 0.34], color: "#475569", material: "metal", desc: "Carbon-titanium tibia assembly" },
        { id: "shin_r", name: "Right Lower Leg Actuator", shape: "cylinder", pos: [0.52, 0.92, 0], size: [0.34, 1.2, 0.34], color: "#475569", material: "metal", desc: "Carbon-titanium tibia assembly" },
        { id: "knee_l", name: "Left Knee Joint", shape: "sphere", pos: [-0.52, 1.55, 0.05], size: [0.38, 0.38, 0.38], color: "#f59e0b", material: "gold", desc: "High-torque knee servo" },
        { id: "knee_r", name: "Right Knee Joint", shape: "sphere", pos: [0.52, 1.55, 0.05], size: [0.38, 0.38, 0.38], color: "#f59e0b", material: "gold", desc: "High-torque knee servo" },
        { id: "thigh_l", name: "Left Upper Leg", shape: "cylinder", pos: [-0.52, 2.2, 0], size: [0.42, 1.15, 0.42], color: "#94a3b8", material: "titanium", desc: "Armored femur frame" },
        { id: "thigh_r", name: "Right Upper Leg", shape: "cylinder", pos: [0.52, 2.2, 0], size: [0.42, 1.15, 0.42], color: "#94a3b8", material: "titanium", desc: "Armored femur frame" },
        { id: "pelvis", name: "Pelvic Gimbal Core", shape: "box", pos: [0, 2.9, 0], size: [1.45, 0.48, 0.72], color: "#1e293b", material: "carbon", desc: "Central balance IMU & hip actuators" },
        { id: "torso", name: "Armored Chest Chassis", shape: "box", pos: [0, 3.85, 0], size: [1.65, 1.48, 0.88], color: "#334155", material: "titanium", desc: "Main compute spine & solid-state battery bay" },
        { id: "arc_core", name: "Neural Arc Reactor Core", shape: "torus", pos: [0, 3.95, 0.46], size: [0.36, 0.09, 0.36], color: "#00e5ff", material: "emissive", desc: "High-density core power ring" },
        { id: "shoulder_l", name: "Left Shoulder Pauldron", shape: "sphere", pos: [-1.08, 4.35, 0], size: [0.52, 0.52, 0.52], color: "#38bdf8", material: "metal", desc: "3-DOF shoulder actuator" },
        { id: "shoulder_r", name: "Right Shoulder Pauldron", shape: "sphere", pos: [1.08, 4.35, 0], size: [0.52, 0.52, 0.52], color: "#38bdf8", material: "metal", desc: "3-DOF shoulder actuator" },
        { id: "arm_l", name: "Left Manipulator Arm", shape: "cylinder", pos: [-1.18, 3.4, 0], size: [0.3, 1.65, 0.3], color: "#64748b", material: "carbon", desc: "Articulated left arm & wrist" },
        { id: "arm_r", name: "Right Manipulator Arm", shape: "cylinder", pos: [1.18, 3.4, 0], size: [0.3, 1.65, 0.3], color: "#64748b", material: "carbon", desc: "Articulated right arm & wrist" },
        { id: "neck", name: "Cervical Gimbal Neck", shape: "cylinder", pos: [0, 4.74, 0], size: [0.34, 0.32, 0.34], color: "#f59e0b", material: "gold", desc: "3-axis head pan/tilt column" },
        { id: "head_shell", name: "AI Cranium Helmet", shape: "sphere", pos: [0, 5.22, 0], size: [0.76, 0.86, 0.8], color: "#cbd5e1", material: "ceramic", desc: "Composite sensor head shell" },
        { id: "lidar_visor", name: "360° Solid-State LiDAR Visor", shape: "box", pos: [0, 5.26, 0.35], size: [0.64, 0.22, 0.22], color: "#00e5ff", material: "emissive", desc: "Stereo optical + LiDAR visor bar" }
      ]
    },
    drone: {
      title: "Stealth Recon Quadcopter UAV",
      category: "drone",
      parts: [
        { id: "body_shell", name: "Carbon Monocoque Fuselage", shape: "box", pos: [0, 1.25, 0], size: [1.5, 0.42, 2.1], color: "#1e293b", material: "carbon", desc: "Aerodynamic stealth fuselage" },
        { id: "battery_pack", name: "High-Density Solid-State Pack", shape: "box", pos: [0, 1.56, -0.1], size: [1.0, 0.28, 1.35], color: "#f59e0b", material: "metal", desc: "Quick-swap 6S flight battery" },
        { id: "gimbal_housing", name: "3-Axis Optical Gimbal", shape: "sphere", pos: [0, 0.9, 0.95], size: [0.48, 0.42, 0.48], color: "#334155", material: "metal", desc: "Stabilized 4K thermal + RGB pod" },
        { id: "camera_lens", name: "Sapphire Optical Lens", shape: "cylinder", pos: [0, 0.9, 1.18], rot: [1.57, 0, 0], size: [0.24, 0.14, 0.24], color: "#00e5ff", material: "glass", desc: "Multi-coated zoom optic" },
        { id: "arm_fl", name: "Front-Left Carbon Boom", shape: "cylinder", pos: [-1.25, 1.3, 1.05], rot: [0, 0.65, 1.57], size: [0.16, 1.8, 0.16], color: "#475569", material: "carbon", desc: "Hollow motor arm FL" },
        { id: "arm_fr", name: "Front-Right Carbon Boom", shape: "cylinder", pos: [1.25, 1.3, 1.05], rot: [0, -0.65, 1.57], size: [0.16, 1.8, 0.16], color: "#475569", material: "carbon", desc: "Hollow motor arm FR" },
        { id: "arm_rl", name: "Rear-Left Carbon Boom", shape: "cylinder", pos: [-1.25, 1.3, -1.05], rot: [0, -0.65, 1.57], size: [0.16, 1.8, 0.16], color: "#475569", material: "carbon", desc: "Hollow motor arm RL" },
        { id: "arm_rr", name: "Rear-Right Carbon Boom", shape: "cylinder", pos: [1.25, 1.3, -1.05], rot: [0, 0.65, 1.57], size: [0.16, 1.8, 0.16], color: "#475569", material: "carbon", desc: "Hollow motor arm RR" },
        { id: "motor_fl", name: "Brushless Motor FL", shape: "cylinder", pos: [-1.95, 1.42, 1.6], size: [0.36, 0.26, 0.36], color: "#f59e0b", material: "gold", desc: "High-KV BLDC motor bell" },
        { id: "motor_fr", name: "Brushless Motor FR", shape: "cylinder", pos: [1.95, 1.42, 1.6], size: [0.36, 0.26, 0.36], color: "#f59e0b", material: "gold", desc: "High-KV BLDC motor bell" },
        { id: "motor_rl", name: "Brushless Motor RL", shape: "cylinder", pos: [-1.95, 1.42, -1.6], size: [0.36, 0.26, 0.36], color: "#f59e0b", material: "gold", desc: "High-KV BLDC motor bell" },
        { id: "motor_rr", name: "Brushless Motor RR", shape: "cylinder", pos: [1.95, 1.42, -1.6], size: [0.36, 0.26, 0.36], color: "#f59e0b", material: "gold", desc: "High-KV BLDC motor bell" },
        { id: "rotor_fl", name: "Shrouded Rotor Ring FL", shape: "torus", pos: [-1.95, 1.56, 1.6], rot: [1.57, 0, 0], size: [0.78, 0.08, 0.78], color: "#00e5ff", material: "emissive", desc: "Low-noise ducted propeller halo" },
        { id: "rotor_fr", name: "Shrouded Rotor Ring FR", shape: "torus", pos: [1.95, 1.56, 1.6], rot: [1.57, 0, 0], size: [0.78, 0.08, 0.78], color: "#00e5ff", material: "emissive", desc: "Low-noise ducted propeller halo" },
        { id: "rotor_rl", name: "Shrouded Rotor Ring RL", shape: "torus", pos: [-1.95, 1.56, -1.6], rot: [1.57, 0, 0], size: [0.78, 0.08, 0.78], color: "#a78bfa", material: "emissive", desc: "Low-noise ducted propeller halo" },
        { id: "rotor_rr", name: "Shrouded Rotor Ring RR", shape: "torus", pos: [1.95, 1.56, -1.6], rot: [1.57, 0, 0], size: [0.78, 0.08, 0.78], color: "#a78bfa", material: "emissive", desc: "Low-noise ducted propeller halo" },
        { id: "skid_l", name: "Left Landing Skid", shape: "cylinder", pos: [-0.85, 0.38, 0], rot: [1.57, 0, 0], size: [0.1, 2.2, 0.1], color: "#94a3b8", material: "titanium", desc: "Carbon landing rail" },
        { id: "skid_r", name: "Right Landing Skid", shape: "cylinder", pos: [0.85, 0.38, 0], rot: [1.57, 0, 0], size: [0.1, 2.2, 0.1], color: "#94a3b8", material: "titanium", desc: "Carbon landing rail" }
      ]
    },
    hypercar: {
      title: "VESPER GT-X Electric Hypercar",
      category: "vehicle",
      parts: [
        { id: "chassis", name: "Carbon Skateboard Chassis", shape: "box", pos: [0, 0.55, 0], size: [2.1, 0.32, 4.6], color: "#1e293b", material: "carbon", desc: "Structural battery monocoque floor" },
        { id: "body_main", name: "Sculpted Aero Bodywork", shape: "box", pos: [0, 0.92, 0.05], size: [2.18, 0.52, 4.35], color: "#0ea5e9", material: "metal", desc: "Metallic aero body shell" },
        { id: "front_splitter", name: "Carbon Front Splitter", shape: "box", pos: [0, 0.42, 2.32], size: [2.15, 0.1, 0.48], color: "#111827", material: "carbon", desc: "Downforce front splitter lip" },
        { id: "canopy_glass", name: "Panoramic Glass Cockpit", shape: "sphere", pos: [0, 1.24, -0.15], size: [1.65, 0.68, 2.4], color: "#38bdf8", material: "glass", desc: "Fighter-jet tinted glass canopy" },
        { id: "rear_wing", name: "Active Aero Rear Spoiler", shape: "box", pos: [0, 1.48, -2.08], rot: [0.14, 0, 0], size: [2.15, 0.1, 0.48], color: "#f59e0b", material: "carbon", desc: "DRS active rear aero wing" },
        { id: "wing_strut_l", name: "Left Spoiler Strut", shape: "box", pos: [-0.62, 1.24, -2.02], size: [0.08, 0.45, 0.25], color: "#334155", material: "titanium", desc: "CNC aluminum wing upright" },
        { id: "wing_strut_r", name: "Right Spoiler Strut", shape: "box", pos: [0.62, 1.24, -2.02], size: [0.08, 0.45, 0.25], color: "#334155", material: "titanium", desc: "CNC aluminum wing upright" },
        { id: "headlight_bar", name: "Laser LED Headlight Bar", shape: "box", pos: [0, 0.92, 2.24], size: [1.95, 0.1, 0.08], color: "#00e5ff", material: "emissive", desc: "Matrix laser DRL strip" },
        { id: "taillight_bar", name: "Full-Width Taillight Blade", shape: "box", pos: [0, 0.96, -2.14], size: [2.0, 0.12, 0.08], color: "#ef4444", material: "emissive", desc: "OLED rear light blade" },
        { id: "wheel_fl", name: "Front-Left Tire & Alloy", shape: "cylinder", pos: [-1.12, 0.48, 1.42], rot: [0, 0, 1.57], size: [0.92, 0.36, 0.92], color: "#111827", material: "rubber", desc: "Michelin Pilot Sport + forged rim" },
        { id: "wheel_fr", name: "Front-Right Tire & Alloy", shape: "cylinder", pos: [1.12, 0.48, 1.42], rot: [0, 0, 1.57], size: [0.92, 0.36, 0.92], color: "#111827", material: "rubber", desc: "Michelin Pilot Sport + forged rim" },
        { id: "wheel_rl", name: "Rear-Left Tire & Alloy", shape: "cylinder", pos: [-1.14, 0.5, -1.42], rot: [0, 0, 1.57], size: [0.98, 0.42, 0.98], color: "#111827", material: "rubber", desc: "Wide rear traction wheel" },
        { id: "wheel_rr", name: "Rear-Right Tire & Alloy", shape: "cylinder", pos: [1.14, 0.5, -1.42], rot: [0, 0, 1.57], size: [0.98, 0.42, 0.98], color: "#111827", material: "rubber", desc: "Wide rear traction wheel" },
        { id: "rim_fl", name: "Front-Left Forged Rim", shape: "torus", pos: [-1.28, 0.48, 1.42], rot: [0, 1.57, 0], size: [0.34, 0.06, 0.34], color: "#e2e8f0", material: "chrome", desc: "Center-lock titanium wheel rim" },
        { id: "rim_fr", name: "Front-Right Forged Rim", shape: "torus", pos: [1.28, 0.48, 1.42], rot: [0, 1.57, 0], size: [0.34, 0.06, 0.34], color: "#e2e8f0", material: "chrome", desc: "Center-lock titanium wheel rim" },
        { id: "rim_rl", name: "Rear-Left Forged Rim", shape: "torus", pos: [-1.32, 0.5, -1.42], rot: [0, 1.57, 0], size: [0.36, 0.06, 0.36], color: "#e2e8f0", material: "chrome", desc: "Center-lock titanium wheel rim" },
        { id: "rim_rr", name: "Rear-Right Forged Rim", shape: "torus", pos: [1.32, 0.5, -1.42], rot: [0, 1.57, 0], size: [0.36, 0.06, 0.36], color: "#e2e8f0", material: "chrome", desc: "Center-lock titanium wheel rim" }
      ]
    }
  };

  let renderer, scene, camera, controls, modelRoot, gridHelper, groundMesh;
  let raycaster, pointerDownPos = null;
  let lights = {};
  let ready = false;
  let currentModel = null; // { title, category, parts: [...], isGlb: false }
  let glbMeshList = []; // for .GLB loaded models
  let partMeshes = new Map(); // id -> THREE.Object3D
  let selectedId = null;
  let soloId = null;
  let renderMode = "realistic"; // 'hologram' | 'realistic' | 'blueprint'
  let explodeAmount = 0; // 0..1
  let autoRotate = true;
  let undoStack = [];

  function cloneModel(m) {
    return JSON.parse(JSON.stringify(m));
  }

  function pushUndo() {
    if (!currentModel || currentModel.isGlb) return;
    undoStack.push(cloneModel(currentModel));
    if (undoStack.length > 20) undoStack.shift();
  }

  function setStatus(msg) {
    const b = document.getElementById("hudBadge");
    if (b) b.textContent = msg;
  }

  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = src;
      s.onload = resolve;
      s.onerror = reject;
      document.head.appendChild(s);
    });
  }

  async function ensureThreeLoaded() {
    if (window.THREE && window.THREE.OrbitControls) return true;
    const sources = [
      ["./vendor/three.min.js", "./vendor/OrbitControls.js", "./vendor/GLTFLoader.js"],
      [
        "https://cdn.jsdelivr.net/npm/three@0.147.0/build/three.min.js",
        "https://cdn.jsdelivr.net/npm/three@0.147.0/examples/js/controls/OrbitControls.js",
        "https://cdn.jsdelivr.net/npm/three@0.147.0/examples/js/loaders/GLTFLoader.js"
      ]
    ];
    for (const trio of sources) {
      try {
        if (!window.THREE) await loadScript(trio[0]);
        if (!window.THREE.OrbitControls) await loadScript(trio[1]);
        if (!window.THREE.GLTFLoader) await loadScript(trio[2]).catch(() => {});
        if (window.THREE && window.THREE.OrbitControls) return true;
      } catch (_) {}
    }
    return false;
  }

  function buildGeometry(part) {
    const THREE = window.THREE;
    const [sx, sy, sz] = (part.size && part.size.length === 3) ? part.size.map((v) => Math.max(0.05, Number(v) || 0.5)) : [0.8, 0.8, 0.8];
    const shape = String(part.shape || "box").toLowerCase();
    switch (shape) {
      case "cylinder":
        return new THREE.CylinderGeometry(sx * 0.5, sz * 0.5, sy, 28);
      case "cone":
        return new THREE.ConeGeometry(sx * 0.5, sy, 28);
      case "sphere": {
        const g = new THREE.SphereGeometry(0.5, 28, 22);
        g.scale(sx, sy, sz);
        return g;
      }
      case "torus":
        return new THREE.TorusGeometry(Math.max(0.1, sx * 0.5), Math.max(0.03, sy * 0.5), 16, 40);
      case "ring":
        return new THREE.TorusGeometry(Math.max(0.1, sx * 0.5), Math.max(0.02, sy * 0.25), 12, 36);
      case "octahedron":
        return new THREE.OctahedronGeometry(Math.max(sx, sy, sz) * 0.5, 0);
      case "capsule": {
        if (THREE.CapsuleGeometry) return new THREE.CapsuleGeometry(sx * 0.42, Math.max(0.1, sy - sx * 0.84), 8, 20);
        return new THREE.CylinderGeometry(sx * 0.45, sx * 0.45, sy, 24);
      }
      case "box":
      default:
        return new THREE.BoxGeometry(sx, sy, sz);
    }
  }

  function buildMaterial(part, isSelected) {
    const THREE = window.THREE;
    const matKey = String(part.material || "metal").toLowerCase();
    const spec = MATERIAL_PRESETS[matKey] || MATERIAL_PRESETS.metal;
    const baseHex = spec.colorOverride && !part.color ? spec.colorOverride : (part.color || "#38bdf8");

    if (renderMode === "blueprint") {
      return new THREE.MeshBasicMaterial({
        color: isSelected ? "#ffb300" : "#00e5ff",
        wireframe: true,
        transparent: true,
        opacity: isSelected ? 1.0 : 0.72
      });
    }

    if (renderMode === "hologram") {
      return new THREE.MeshPhysicalMaterial({
        color: isSelected ? "#ffb300" : baseHex,
        emissive: isSelected ? "#ffb300" : (spec.emissiveBoost ? baseHex : "#00a6c7"),
        emissiveIntensity: isSelected ? 0.85 : (spec.emissiveBoost ? 1.15 : 0.35),
        metalness: 0.2,
        roughness: 0.15,
        transparent: true,
        opacity: isSelected ? 0.92 : 0.52,
        depthWrite: false
      });
    }

    // Realistic PBR Studio Mode
    return new THREE.MeshStandardMaterial({
      color: baseHex,
      metalness: spec.metalness ?? 0.6,
      roughness: spec.roughness ?? 0.32,
      transparent: Boolean(spec.transparent || (part.opacity != null && part.opacity < 0.98)),
      opacity: part.opacity != null ? Number(part.opacity) : (spec.opacity ?? 1.0),
      emissive: isSelected ? "#00e5ff" : (spec.emissiveBoost ? baseHex : "#000000"),
      emissiveIntensity: isSelected ? 0.48 : (spec.emissiveBoost ? 1.25 : 0.0)
    });
  }

  function applyStudioLighting() {
    if (!scene || !lights.key) return;
    if (renderMode === "realistic") {
      scene.background = new window.THREE.Color("#0b1322");
      lights.hemi.intensity = 1.15;
      lights.key.intensity = 2.2;
      lights.fill.intensity = 1.1;
      lights.rim.intensity = 1.4;
      if (groundMesh) groundMesh.visible = true;
      if (gridHelper) gridHelper.material.opacity = 0.25;
    } else if (renderMode === "hologram") {
      scene.background = new window.THREE.Color("#030814");
      lights.hemi.intensity = 0.7;
      lights.key.intensity = 1.2;
      lights.fill.intensity = 0.8;
      lights.rim.intensity = 2.0;
      if (groundMesh) groundMesh.visible = false;
      if (gridHelper) gridHelper.material.opacity = 0.45;
    } else {
      scene.background = new window.THREE.Color("#041226");
      lights.hemi.intensity = 0.9;
      lights.key.intensity = 0.8;
      lights.fill.intensity = 0.5;
      lights.rim.intensity = 0.8;
      if (groundMesh) groundMesh.visible = false;
      if (gridHelper) gridHelper.material.opacity = 0.55;
    }
  }

  function computeAssemblyCenter() {
    if (!currentModel || !currentModel.parts || !currentModel.parts.length) return [0, 1, 0];
    let cx = 0, cy = 0, cz = 0;
    for (const p of currentModel.parts) {
      cx += (p.pos?.[0] || 0);
      cy += (p.pos?.[1] || 0);
      cz += (p.pos?.[2] || 0);
    }
    const n = currentModel.parts.length;
    return [cx / n, cy / n, cz / n];
  }

  function rebuildScene() {
    if (!ready || !currentModel) return;
    if (currentModel.isGlb) {
      updateGlbAppearance();
      renderPartsList();
      renderSelectedInspector();
      return;
    }
    const THREE = window.THREE;
    while (modelRoot.children.length) {
      const ch = modelRoot.children.pop();
      ch.traverse((o) => {
        if (o.geometry) o.geometry.dispose();
        if (o.material) (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose());
      });
    }
    partMeshes.clear();

    const center = computeAssemblyCenter();

    for (const p of currentModel.parts) {
      const visible = soloId ? (p.id === soloId) : (p.visible !== false);
      const isSel = p.id === selectedId;
      const geo = buildGeometry(p);
      const mat = buildMaterial(p, isSel);
      const mesh = new THREE.Mesh(geo, mat);
      mesh.castShadow = renderMode === "realistic";
      mesh.receiveShadow = renderMode === "realistic";
      mesh.userData = { partId: p.id };
      mesh.visible = visible;

      const px = Number(p.pos?.[0] || 0);
      const py = Number(p.pos?.[1] || 0);
      const pz = Number(p.pos?.[2] || 0);
      // True 3D radial explode vector
      const dx = px - center[0];
      const dy = py - center[1];
      const dz = pz - center[2];
      const factor = explodeAmount * 1.35;
      mesh.position.set(px + dx * factor, Math.max(0.05, py + dy * factor + explodeAmount * 0.35), pz + dz * factor);

      if (p.rot && p.rot.length === 3) {
        mesh.rotation.set(Number(p.rot[0] || 0), Number(p.rot[1] || 0), Number(p.rot[2] || 0));
      }

      // Add glowing holographic edges in hologram mode or when selected
      if (renderMode === "hologram" || isSel) {
        const edges = new THREE.EdgesGeometry(geo, 22);
        const line = new THREE.LineSegments(
          edges,
          new THREE.LineBasicMaterial({ color: isSel ? "#ffb300" : "#00e5ff", transparent: true, opacity: isSel ? 0.95 : 0.42 })
        );
        mesh.add(line);
      }

      modelRoot.add(mesh);
      partMeshes.set(p.id, mesh);
    }

    applyStudioLighting();
    renderPartsList();
    renderSelectedInspector();
    const visibleCount = currentModel.parts.filter((p) => p.visible !== false).length;
    setStatus(`${renderMode.toUpperCase()} · ${currentModel.title} (${visibleCount}/${currentModel.parts.length} parts)`);
  }

  function updateGlbAppearance() {
    if (!currentModel || !currentModel.isGlb) return;
    applyStudioLighting();
    const box = new window.THREE.Box3().setFromObject(modelRoot);
    const center = new window.THREE.Vector3();
    box.getCenter(center);

    for (const item of glbMeshList) {
      const mesh = item.mesh;
      const isSel = item.id === selectedId;
      mesh.visible = soloId ? (item.id === soloId) : (item.visible !== false);
      if (item.origPos) {
        const dir = item.origPos.clone().sub(center);
        mesh.position.copy(item.origPos).addScaledVector(dir, explodeAmount * 0.9);
      }
      if (mesh.material) {
        const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
        mats.forEach((m) => {
          m.wireframe = (renderMode === "blueprint");
          if ("emissive" in m) {
            m.emissive.set(isSel ? "#00e5ff" : (renderMode === "hologram" ? "#004e66" : "#000000"));
            m.emissiveIntensity = isSel ? 0.55 : (renderMode === "hologram" ? 0.45 : 0.0);
          }
          if (renderMode === "hologram") {
            m.transparent = true; m.opacity = 0.65;
          } else {
            m.transparent = item.origTransparent; m.opacity = item.origOpacity;
          }
        });
      }
    }
    setStatus(`${renderMode.toUpperCase()} (.GLB) · ${currentModel.title} (${glbMeshList.length} parts)`);
  }

  function fitCameraToModel() {
    if (!ready || !modelRoot || !camera || !controls) return;
    const THREE = window.THREE;
    const box = new THREE.Box3().setFromObject(modelRoot);
    if (box.isEmpty()) return;
    const size = new THREE.Vector3();
    const center = new THREE.Vector3();
    box.getSize(size);
    box.getCenter(center);
    const maxDim = Math.max(size.x, size.y, size.z, 1.5);
    const dist = maxDim * 1.85;
    controls.target.copy(center);
    camera.position.set(center.x + dist * 0.85, center.y + dist * 0.55, center.z + dist * 0.95);
    controls.update();
  }

  function getActivePartsArray() {
    if (!currentModel) return [];
    return currentModel.isGlb ? glbMeshList : currentModel.parts;
  }

  function renderPartsList() {
    const el = document.getElementById("partsTreeList");
    const countEl = document.getElementById("partsCountBadge");
    if (!el || !currentModel) return;
    const list = getActivePartsArray();
    if (countEl) countEl.textContent = `${list.length} PARTS`;
    el.innerHTML = list.map((p) => {
      const sel = p.id === selectedId;
      const hidden = p.visible === false;
      const isSolo = soloId === p.id;
      const swatch = p.color || "#00e5ff";
      return `
        <div class="part-row ${sel ? "selected" : ""} ${hidden ? "dimmed" : ""}" data-pid="${esc(p.id)}">
          <div class="part-main" onclick="window.VesperStudio3D.selectPart('${esc(p.id)}')">
            <span class="part-dot" style="background:${esc(swatch)}"></span>
            <div style="min-width:0;">
              <div class="part-name">${esc(p.name)}</div>
              <div class="part-meta">${esc(p.shape || "mesh")} · ${esc(p.material || "pbr")}</div>
            </div>
          </div>
          <div class="part-actions">
            <button title="Solo / Isolate" class="${isSolo ? "active" : ""}" onclick="window.VesperStudio3D.soloPart('${esc(p.id)}')">🎯</button>
            <button title="Hide / Show" onclick="window.VesperStudio3D.togglePartVisible('${esc(p.id)}')">${hidden ? "🙈" : "👁️"}</button>
            <button title="Remove Part" class="del-btn" onclick="window.VesperStudio3D.removePartById('${esc(p.id)}')">🗑️</button>
          </div>
        </div>
      `;
    }).join("");
  }

  function renderSelectedInspector() {
    const box = document.getElementById("partInspectorBox");
    if (!box) return;
    const list = getActivePartsArray();
    const p = list.find((x) => x.id === selectedId);
    if (!p) {
      box.innerHTML = `<div style="font-size:11.5px;color:#84a1c0;">👆 Tap any part on the 3D model or in the Parts Tree below to inspect, isolate, recolor, or remove it.</div>`;
      return;
    }
    const dimTxt = p.size ? `${(p.size[0]*100).toFixed(0)}×${(p.size[1]*100).toFixed(0)}×${(p.size[2]*100).toFixed(0)} cm` : "Mesh Node";
    box.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px;">
        <div>
          <strong style="color:#00e5ff;font-size:13px;">${esc(p.name)}</strong>
          <span style="font-size:11px;color:#9ec1df;margin-left:6px;">${esc(p.material || "pbr")} · ${dimTxt}</span>
        </div>
        <div style="display:flex;gap:5px;">
          <button onclick="window.VesperStudio3D.soloPart('${esc(p.id)}')">${soloId === p.id ? "Show All" : "🎯 Solo"}</button>
          <button onclick="window.VesperStudio3D.togglePartVisible('${esc(p.id)}')">${p.visible === false ? "👁️ Show" : "🙈 Hide"}</button>
          <button style="border-color:rgba(255,82,82,0.55);color:#ff8a8a;" onclick="window.VesperStudio3D.removePartById('${esc(p.id)}')">🗑️ Remove</button>
        </div>
      </div>
      ${p.desc ? `<div style="font-size:11.5px;color:#b8d0e8;margin-bottom:8px;">${esc(p.desc)}</div>` : ""}
      ${currentModel.isGlb ? "" : `
      <div style="display:flex;gap:5px;flex-wrap:wrap;align-items:center;">
        <span style="font-size:10.5px;color:#84a1c0;">Color:</span>
        ${["#00e5ff","#f59e0b","#ef4444","#00e676","#a78bfa","#cbd5e1","#1e293b"].map((c) =>
          `<button style="width:20px;height:20px;padding:0;border-radius:50%;background:${c};border:1px solid #fff4;" onclick="window.VesperStudio3D.recolorPart('${esc(p.id)}','${c}')"></button>`
        ).join("")}
        <span style="font-size:10.5px;color:#84a1c0;margin-left:6px;">Mat:</span>
        ${["metal","glass","gold","carbon","emissive","matte"].map((m) =>
          `<button style="padding:3px 7px;font-size:10.5px;" onclick="window.VesperStudio3D.rematerialPart('${esc(p.id)}','${m}')">${m}</button>`
        ).join("")}
      </div>`}
    `;
  }

  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function onPointerDown(e) {
    pointerDownPos = { x: e.clientX, y: e.clientY };
    autoRotate = false;
  }

  function onPointerUp(e) {
    if (!pointerDownPos || !ready) return;
    const dx = Math.abs(e.clientX - pointerDownPos.x);
    const dy = Math.abs(e.clientY - pointerDownPos.y);
    pointerDownPos = null;
    if (dx > 6 || dy > 6) return; // was an orbit drag, not a tap

    const rect = renderer.domElement.getBoundingClientRect();
    const mouse = new window.THREE.Vector2(
      ((e.clientX - rect.left) / rect.width) * 2 - 1,
      -((e.clientY - rect.top) / rect.height) * 2 + 1
    );
    raycaster.setFromCamera(mouse, camera);
    const hits = raycaster.intersectObjects(modelRoot.children, true);
    const hit = hits.find((h) => h.object.visible && h.object.userData && h.object.userData.partId);
    if (hit) {
      window.VesperStudio3D.selectPart(hit.object.userData.partId);
    }
  }

  function resize() {
    if (!ready || !renderer || !camera) return;
    const host = document.getElementById("threeViewport");
    if (!host || host.clientWidth === 0 || host.clientHeight === 0) return;
    camera.aspect = host.clientWidth / host.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(host.clientWidth, host.clientHeight, false);
  }

  function animate() {
    requestAnimationFrame(animate);
    if (!ready || !renderer || !scene || !camera) return;
    const pane = document.getElementById("pane-arch3d");
    if (pane && !pane.classList.contains("active")) return;
    if (autoRotate && modelRoot) modelRoot.rotation.y += 0.0045;
    if (controls) controls.update();
    renderer.render(scene, camera);
  }

  async function init() {
    const host = document.getElementById("threeViewport");
    if (!host) return;
    const ok = await ensureThreeLoaded();
    if (!ok) {
      setStatus("Three.js offline — connect internet or rebuild APK via GitHub Actions");
      return;
    }
    const THREE = window.THREE;
    scene = new THREE.Scene();
    scene.background = new THREE.Color("#0b1322");

    camera = new THREE.PerspectiveCamera(44, Math.max(1, host.clientWidth) / Math.max(1, host.clientHeight), 0.1, 200);
    camera.position.set(5.5, 4.2, 6.2);

    renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, alpha: false });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(Math.max(300, host.clientWidth), Math.max(260, host.clientHeight), false);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.15;
    renderer.domElement.style.width = "100%";
    renderer.domElement.style.height = "100%";
    renderer.domElement.style.display = "block";
    host.innerHTML = "";
    host.appendChild(renderer.domElement);

    controls = new THREE.OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.07;
    controls.minDistance = 1.2;
    controls.maxDistance = 35;

    // Studio 3-Point + Hemisphere Lighting
    lights.hemi = new THREE.HemisphereLight("#dff6ff", "#1e293b", 1.15);
    scene.add(lights.hemi);

    lights.key = new THREE.DirectionalLight("#ffffff", 2.2);
    lights.key.position.set(8, 12, 8);
    lights.key.castShadow = true;
    lights.key.shadow.mapSize.set(1024, 1024);
    scene.add(lights.key);

    lights.fill = new THREE.DirectionalLight("#a78bfa", 1.1);
    lights.fill.position.set(-8, 6, 4);
    scene.add(lights.fill);

    lights.rim = new THREE.DirectionalLight("#00e5ff", 1.4);
    lights.rim.position.set(0, 7, -10);
    scene.add(lights.rim);

    // Reflective Studio Ground + Glowing Grid
    groundMesh = new THREE.Mesh(
      new THREE.CircleGeometry(14, 48),
      new THREE.MeshStandardMaterial({ color: "#07101f", metalness: 0.7, roughness: 0.32 })
    );
    groundMesh.rotation.x = -Math.PI / 2;
    groundMesh.position.y = -0.02;
    groundMesh.receiveShadow = true;
    scene.add(groundMesh);

    gridHelper = new THREE.GridHelper(18, 24, "#00e5ff", "#1d3557");
    gridHelper.material.transparent = true;
    gridHelper.material.opacity = 0.25;
    scene.add(gridHelper);

    modelRoot = new THREE.Group();
    scene.add(modelRoot);
    raycaster = new THREE.Raycaster();

    renderer.domElement.addEventListener("pointerdown", onPointerDown);
    renderer.domElement.addEventListener("pointerup", onPointerUp);
    window.addEventListener("resize", resize);

    ready = true;
    loadPreset("arm");
    animate();
  }

  function loadPreset(key) {
    const preset = PRESETS[key] || PRESETS.arm;
    currentModel = cloneModel({ ...preset, isGlb: false });
    glbMeshList = [];
    selectedId = null;
    soloId = null;
    explodeAmount = 0;
    undoStack = [];
    const slider = document.getElementById("explodeSlider");
    const lbl = document.getElementById("explodeVal");
    if (slider) slider.value = "0";
    if (lbl) lbl.textContent = "0%";
    rebuildScene();
    fitCameraToModel();
  }

  function extractJsonBlock(raw) {
    const cleaned = String(raw || "").replace(/```json/gi, "").replace(/```/g, "").trim();
    const start = cleaned.indexOf("{");
    const end = cleaned.lastIndexOf("}");
    if (start === -1 || end === -1 || end <= start) return null;
    try { return JSON.parse(cleaned.slice(start, end + 1)); } catch { return null; }
  }

  function findMatchingParts(query) {
    const list = getActivePartsArray();
    const q = query.toLowerCase().replace(/[^a-z0-9\s]/g, " ").trim();
    const words = q.split(/\s+/).filter((w) => w.length > 1 && !["the","this","that","part","parts","from","object","model","my","all"].includes(w));
    if (!words.length) return [];
    const exact = list.filter((p) => p.name.toLowerCase().includes(q) || p.id.toLowerCase().includes(q));
    if (exact.length) return exact;
    return list.filter((p) => {
      const hay = `${p.id} ${p.name} ${p.desc || ""} ${p.material || ""}`.toLowerCase();
      return words.every((w) => hay.includes(w.replace(/s$/, "")));
    });
  }

  async function generateAnyObjectWithAI(prompt) {
    if (!window.VesperSettings || !window.VesperSettings.askLLMText) {
      return { ok: false, message: "Settings engine not ready." };
    }
    setStatus(`🧠 Designing 3D "${prompt.slice(0, 32)}"...`);
    const sys = `You are a 3D CAD & PBR mechanical/product designer for a Three.js viewer.
Return ONLY valid JSON (no markdown, no explanation) with this exact schema:
{
  "title": "Short Model Title",
  "category": "object category",
  "parts": [
    {
      "id": "unique_snake_id",
      "name": "Human Readable Part Name",
      "shape": "box | cylinder | sphere | cone | torus | capsule | octahedron",
      "pos": [x, y, z],
      "rot": [rx_rad, ry_rad, rz_rad],
      "size": [width_x, height_y, depth_z],
      "color": "#hexcolor",
      "material": "metal | titanium | chrome | gold | carbon | glass | emissive | rubber | matte | ceramic",
      "desc": "Short 1-line engineering note"
    }
  ]
}
Rules:
- Build 12 to 20 well-proportioned, recognizable, properly connected 3D parts resting above y=0 (ground plane).
- Total model size should fit roughly within 4 to 6 units wide/tall.
- Use curved primitives (cylinder, sphere, cone, torus, capsule) wherever realistic instead of plain boxes.
- Give distinct, realistic colors and PBR materials (glass for visors/canopies, emissive for lights/thrusters, rubber for tires, titanium/carbon/metal for structure).`;

    const res = await window.VesperSettings.askLLMText(sys, `Design a detailed multi-part 3D model of: ${prompt}`);
    if (!res.ok) {
      setStatus("Add a Gemini, Groq, or OpenRouter API key in Settings → APIs to generate any 3D object.");
      return { ok: false, message: res.error || "No AI API key configured in Settings → APIs." };
    }
    const parsed = extractJsonBlock(res.text);
    if (!parsed || !Array.isArray(parsed.parts) || !parsed.parts.length) {
      setStatus("Could not parse 3D JSON — try again.");
      return { ok: false, message: "AI returned an unexpected format. Please try phrasing your 3D object slightly differently." };
    }
    pushUndo();
    currentModel = {
      title: parsed.title || prompt,
      category: parsed.category || "custom_3d",
      isGlb: false,
      parts: parsed.parts.map((p, i) => ({
        id: String(p.id || `part_${i}`).replace(/[^a-zA-Z0-9_-]/g, "_"),
        name: String(p.name || `Part ${i + 1}`),
        shape: p.shape || "box",
        pos: Array.isArray(p.pos) && p.pos.length === 3 ? p.pos.map(Number) : [0, 1 + i * 0.3, 0],
        rot: Array.isArray(p.rot) && p.rot.length === 3 ? p.rot.map(Number) : [0, 0, 0],
        size: Array.isArray(p.size) && p.size.length === 3 ? p.size.map((v) => Math.max(0.05, Math.abs(Number(v) || 0.5))) : [0.6, 0.6, 0.6],
        color: p.color || "#38bdf8",
        material: p.material || "metal",
        desc: p.desc || ""
      }))
    };
    glbMeshList = [];
    selectedId = null;
    soloId = null;
    explodeAmount = 0;
    rebuildScene();
    fitCameraToModel();
    return { ok: true, message: `Built 3D ${currentModel.title} with ${currentModel.parts.length} inspectable parts. Tap any part to inspect, or ask me to remove/add parts or show the original realistic view.` };
  }

  async function editObjectWithAI(instruction) {
    if (!currentModel || currentModel.isGlb) {
      return { ok: false, message: "AI part add/edit works on procedural 3D assemblies. For .GLB meshes you can hide, solo, or explode individual mesh parts." };
    }
    if (!window.VesperSettings || !window.VesperSettings.askLLMText) {
      return { ok: false, message: "Settings engine not ready." };
    }
    setStatus(`🛠️ Editing 3D: "${instruction.slice(0, 32)}"...`);
    const sys = `You modify an existing Three.js multi-part 3D assembly.
Return ONLY valid JSON (no markdown) with this schema:
{
  "summary": "1 sentence describing what changed",
  "remove_ids": ["existing_part_id_to_remove"],
  "update": [ { "id": "existing_part_id", "color": "#hex", "material": "...", "pos": [x,y,z], "size": [x,y,z], "rot": [rx,ry,rz], "name": "..." } ],
  "add": [ { "id": "new_id", "name": "New Part", "shape": "box|cylinder|sphere|cone|torus|capsule", "pos": [x,y,z], "rot": [rx,ry,rz], "size": [x,y,z], "color": "#hex", "material": "metal|titanium|gold|carbon|glass|emissive|rubber|matte", "desc": "..." } ]
}
Only include fields that change. Position added parts accurately relative to the existing parts!`;

    const summaryState = JSON.stringify({ title: currentModel.title, parts: currentModel.parts });
    const res = await window.VesperSettings.askLLMText(sys, `Current 3D object:\n${summaryState}\n\nUser edit request: ${instruction}`);
    if (!res.ok) {
      return { ok: false, message: "To add custom new parts with AI, add a free Gemini, Groq, or OpenRouter key in Settings → APIs." };
    }
    const patch = extractJsonBlock(res.text);
    if (!patch) {
      return { ok: false, message: "Could not parse the 3D edit patch. Try being a bit more specific." };
    }

    pushUndo();
    let changed = 0;
    if (Array.isArray(patch.remove_ids) && patch.remove_ids.length) {
      const remSet = new Set(patch.remove_ids);
      const before = currentModel.parts.length;
      currentModel.parts = currentModel.parts.filter((p) => !remSet.has(p.id));
      changed += (before - currentModel.parts.length);
    }
    if (Array.isArray(patch.update)) {
      for (const upd of patch.update) {
        const target = currentModel.parts.find((p) => p.id === upd.id);
        if (target) {
          Object.assign(target, upd);
          changed++;
        }
      }
    }
    if (Array.isArray(patch.add)) {
      for (const np of patch.add) {
        if (!np || !np.name) continue;
        const nid = String(np.id || `added_${Date.now()}_${changed}`).replace(/[^a-zA-Z0-9_-]/g, "_");
        currentModel.parts.push({
          id: nid,
          name: np.name,
          shape: np.shape || "box",
          pos: Array.isArray(np.pos) && np.pos.length === 3 ? np.pos.map(Number) : [0, 2.2, 0],
          rot: Array.isArray(np.rot) && np.rot.length === 3 ? np.rot.map(Number) : [0, 0, 0],
          size: Array.isArray(np.size) && np.size.length === 3 ? np.size.map((v) => Math.max(0.05, Math.abs(Number(v) || 0.5))) : [0.5, 0.5, 0.5],
          color: np.color || "#00e5ff",
          material: np.material || "metal",
          desc: np.desc || "Added by VESPER"
        });
        selectedId = nid;
        changed++;
      }
    }
    rebuildScene();
    return { ok: true, message: patch.summary || `Updated ${currentModel.title} (${changed} change(s) applied).` };
  }

  async function renderOriginalRealisticPhoto() {
    setRenderMode("realistic");
    const keys = window.VesperSettings ? window.VesperSettings.getKeys() : {};
    if (!keys.GEMINI_API_KEY) {
      setStatus("💎 Realistic PBR View Active (add free Gemini key in Settings → APIs for AI Studio Photo)");
      return {
        ok: true,
        message: "Switched to live Realistic PBR 3D View. To generate a photorealistic studio photograph of this exact edited object, add your Gemini API key in Settings → APIs."
      };
    }

    setStatus("📸 Rendering Original Photorealistic View...");
    // Capture current WebGL viewport PNG
    let imgB64 = "";
    try {
      renderer.render(scene, camera);
      const dataUrl = renderer.domElement.toDataURL("image/png");
      imgB64 = dataUrl.split(",")[1] || "";
    } catch (_) {}

    const visibleParts = getActivePartsArray()
      .filter((p) => p.visible !== false && (!soloId || p.id === soloId))
      .map((p) => `${p.name} (${p.material || "pbr"} ${p.color || ""})`)
      .join(", ");

    const promptText = `Transform this 3D CAD studio render of "${currentModel?.title || "futuristic object"}" into an ultra-realistic, original real-world studio photograph. Keep the exact camera angle, proportions, colors, and visible components: ${visibleParts}. Shot on a 50mm lens, realistic brushed titanium, carbon fiber weave, reflections, physical glass optics, subtle studio rim lighting on a sleek dark obsidian studio floor. No text, no labels, no UI.`;

    const modelList = [keys.GEMINI_IMAGE_MODEL || "gemini-3.1-flash-lite-image", "gemini-nano-banana-3"];
    let imgResultUrl = null;
    let lastErr = "";

    for (const model of modelList) {
      const parts = [{ text: promptText }];
      if (imgB64) parts.push({ inlineData: { mimeType: "image/png", data: imgB64 } });
      const res = await window.VesperSettings.nativeHttp(
        `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent?key=${encodeURIComponent(keys.GEMINI_API_KEY)}`,
        "POST",
        { "Content-Type": "application/json" },
        { contents: [{ parts }], generationConfig: { responseModalities: ["TEXT", "IMAGE"] } }
      );
      if (res.ok) {
        try {
          const j = JSON.parse(res.body);
          const candParts = j.candidates?.[0]?.content?.parts || [];
          const imgPart = candParts.find((cp) => cp.inlineData && cp.inlineData.data);
          if (imgPart) {
            imgResultUrl = `data:${imgPart.inlineData.mimeType || "image/png"};base64,${imgPart.inlineData.data}`;
            break;
          }
        } catch (e) { lastErr = String(e); }
      } else {
        lastErr = `HTTP ${res.status}: ${String(res.body || "").slice(0, 120)}`;
      }
    }

    if (imgResultUrl) {
      showPhotoLightbox(imgResultUrl, currentModel?.title || "Original Realistic View");
      setStatus(`📸 Original Realistic View Ready · ${currentModel?.title}`);
      return { ok: true, message: `Original realistic view of ${currentModel?.title} rendered.` };
    }
    setStatus(`💎 Realistic PBR View Active (Photo API note: ${lastErr.slice(0, 60)})`);
    return { ok: false, message: `Switched to Realistic PBR 3D mode. AI Photo render returned: ${lastErr || "check Gemini Image model quota in Settings → APIs"}.` };
  }

  function showPhotoLightbox(dataUrl, title) {
    let modal = document.getElementById("vesperPhotoModal");
    if (!modal) {
      modal = document.createElement("div");
      modal.id = "vesperPhotoModal";
      modal.style.cssText = "position:fixed;inset:0;z-index:10000;background:rgba(3,7,18,0.88);backdrop-filter:blur(14px);display:flex;align-items:center;justify-content:center;padding:14px;";
      modal.innerHTML = `
        <div style="width:min(760px,100%);max-height:92vh;background:#0a1426;border:1px solid rgba(0,229,255,0.45);border-radius:16px;padding:12px;display:flex;flex-direction:column;gap:10px;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <strong id="vpTitle" style="color:#00e5ff;font-size:13.5px;">📸 Original Realistic View</strong>
            <button onclick="document.getElementById('vesperPhotoModal').remove()" style="padding:5px 10px;">✕ Close</button>
          </div>
          <img id="vpImg" style="width:100%;max-height:70vh;object-fit:contain;border-radius:12px;background:#030712;" />
          <div style="display:flex;justify-content:flex-end;gap:8px;">
            <a id="vpDownload" download="vesper-realistic-render.png" style="padding:7px 12px;border-radius:9px;background:#00e5ff;color:#03111f;font-weight:800;text-decoration:none;font-size:12px;">⬇️ Save Render</a>
          </div>
        </div>
      `;
      modal.addEventListener("click", (e) => { if (e.target === modal) modal.remove(); });
      document.body.appendChild(modal);
    }
    document.getElementById("vpTitle").textContent = `📸 Original Realistic View — ${title}`;
    document.getElementById("vpImg").src = dataUrl;
    document.getElementById("vpDownload").href = dataUrl;
  }

  async function generateTripoGlb(prompt) {
    const keys = window.VesperSettings ? window.VesperSettings.getKeys() : {};
    if (!keys.TRIPO_API_KEY) {
      return { ok: false, message: "Add your optional Tripo3D API key in Settings → APIs → 3D, Search & Creative to generate sculpted .GLB meshes." };
    }
    if (!window.THREE || !window.THREE.GLTFLoader) {
      return { ok: false, message: "GLTFLoader is still loading — please ensure internet is connected or rebuild via GitHub Actions." };
    }
    setStatus(`🗿 Tripo3D v3: Submitting "${prompt.slice(0, 28)}"...`);
    const createRes = await window.VesperSettings.nativeHttp(
      "https://openapi.tripo3d.ai/v3/generation/text-to-model",
      "POST",
      { Authorization: `Bearer ${keys.TRIPO_API_KEY}`, "Content-Type": "application/json" },
      { prompt, model: "v3.1-20260211", texture: true, pbr: true, texture_quality: "detailed" }
    );
    if (!createRes.ok) {
      return { ok: false, message: `Tripo3D submit failed (HTTP ${createRes.status}): ${String(createRes.body || "").slice(0, 140)}` };
    }
    const created = JSON.parse(createRes.body);
    const taskId = created?.data?.task_id;
    if (!taskId) return { ok: false, message: "Tripo3D did not return a task_id." };

    let modelUrl = null;
    for (let i = 0; i < 45; i++) {
      await new Promise((r) => setTimeout(r, 2500));
      const poll = await window.VesperSettings.nativeHttp(
        `https://openapi.tripo3d.ai/v3/tasks/${encodeURIComponent(taskId)}`,
        "GET",
        { Authorization: `Bearer ${keys.TRIPO_API_KEY}` }
      );
      if (!poll.ok) continue;
      const pj = JSON.parse(poll.body);
      const st = pj?.data?.status;
      const prog = pj?.data?.progress || 0;
      setStatus(`🗿 Tripo3D v3: ${st} (${prog}%)...`);
      if (st === "success") {
        modelUrl = pj?.data?.output?.model_url || pj?.data?.output?.pbr_model;
        break;
      }
      if (st === "failed" || st === "cancelled") {
        return { ok: false, message: `Tripo3D task ${st}: ${pj?.data?.error_message || ""}` };
      }
    }
    if (!modelUrl) return { ok: false, message: "Tripo3D timed out waiting for .GLB output." };

    setStatus("⬇️ Downloading .GLB mesh...");
    const dl = await window.VesperSettings.downloadBase64(modelUrl, {});
    if (!dl.ok || !dl.base64) {
      return { ok: false, message: `Could not download .GLB: ${dl.error || dl.status}` };
    }

    const binStr = atob(dl.base64);
    const bytes = new Uint8Array(binStr.length);
    for (let i = 0; i < binStr.length; i++) bytes[i] = binStr.charCodeAt(i);

    return new Promise((resolve) => {
      const loader = new window.THREE.GLTFLoader();
      loader.parse(bytes.buffer, "", (gltf) => {
        while (modelRoot.children.length) modelRoot.remove(modelRoot.children[0]);
        const root = gltf.scene;
        // Normalize & ground the GLB cleanly
        const box = new window.THREE.Box3().setFromObject(root);
        const size = new window.THREE.Vector3();
        const center = new window.THREE.Vector3();
        box.getSize(size);
        box.getCenter(center);
        const scale = 3.8 / Math.max(size.x, size.y, size.z, 0.01);
        root.scale.setScalar(scale);
        root.position.set(-center.x * scale, -box.min.y * scale, -center.z * scale);
        modelRoot.add(root);

        glbMeshList = [];
        let idx = 0;
        root.traverse((obj) => {
          if (obj.isMesh) {
            const id = `glb_mesh_${idx++}`;
            obj.userData.partId = id;
            obj.castShadow = true;
            obj.receiveShadow = true;
            const mat = Array.isArray(obj.material) ? obj.material[0] : obj.material;
            glbMeshList.push({
              id,
              name: obj.name || `Sculpted Mesh ${idx}`,
              shape: "glb",
              material: "pbr_texture",
              color: "#00e5ff",
              visible: true,
              mesh: obj,
              origPos: obj.position.clone(),
              origTransparent: Boolean(mat?.transparent),
              origOpacity: mat?.opacity ?? 1.0
            });
          }
        });
        currentModel = { title: prompt, category: "tripo_glb", isGlb: true, parts: [] };
        selectedId = null;
        soloId = null;
        explodeAmount = 0;
        updateGlbAppearance();
        fitCameraToModel();
        renderPartsList();
        renderSelectedInspector();
        resolve({ ok: true, message: `Loaded sculpted Tripo3D .GLB model for "${prompt}" with ${glbMeshList.length} inspectable mesh parts.` });
      }, (err) => {
        resolve({ ok: false, message: `Failed to parse .GLB: ${err}` });
      });
    });
  }

  function setRenderMode(mode) {
    renderMode = mode;
    document.querySelectorAll("[data-rmode]").forEach((b) => b.classList.toggle("active", b.dataset.rmode === mode));
    rebuildScene();
  }

  function setExplode(val0to100) {
    explodeAmount = Math.max(0, Math.min(100, Number(val0to100) || 0)) / 100;
    const s = document.getElementById("explodeSlider");
    const l = document.getElementById("explodeVal");
    if (s) s.value = String(Math.round(explodeAmount * 100));
    if (l) l.textContent = `${Math.round(explodeAmount * 100)}%`;
    rebuildScene();
  }

  async function handleCommand(rawText) {
    const text = String(rawText || "").trim();
    const low = text.toLowerCase();
    if (!text) return null;

    // 1. Original Realistic View (AI Photo + Realistic PBR)
    if (/(original\s+realistic|photorealistic|real\s+photo|realistic\s+photo|original\s+real\s+view|make\s+it\s+look\s+real)/.test(low)) {
      window.switchPane && window.switchPane("arch3d");
      return await renderOriginalRealisticPhoto();
    }

    // 2. Render modes
    if (/(realistic\s+(view|mode|render)|studio\s+mode|pbr\s+mode)/.test(low)) {
      window.switchPane && window.switchPane("arch3d");
      setRenderMode("realistic");
      return { ok: true, message: "Switched 3D Studio to Realistic PBR lighting mode." };
    }
    if (/(hologram\s+(view|mode)|holo\s+mode|futuristic\s+view)/.test(low)) {
      window.switchPane && window.switchPane("arch3d");
      setRenderMode("hologram");
      return { ok: true, message: "Switched 3D Studio to Hologram mode." };
    }
    if (/(blueprint\s+(view|mode)|wireframe\s+mode)/.test(low)) {
      window.switchPane && window.switchPane("arch3d");
      setRenderMode("blueprint");
      return { ok: true, message: "Switched 3D Studio to CAD Blueprint wireframe mode." };
    }

    // 3. Explode / Collapse / Undo / Show All
    const mExp = low.match(/explode(?:\s+view)?(?:\s+(\d{1,3}))?/);
    if (mExp) {
      window.switchPane && window.switchPane("arch3d");
      const pct = mExp[1] ? Number(mExp[1]) : (explodeAmount > 0.2 ? 0 : 75);
      setExplode(pct);
      return { ok: true, message: pct > 0 ? `Exploded parts to ${pct}% for layer-by-layer inspection.` : "Collapsed assembly back together." };
    }
    if (/(collapse|assemble|reassemble|unexplode)/.test(low)) {
      window.switchPane && window.switchPane("arch3d");
      setExplode(0);
      return { ok: true, message: "Reassembled all parts." };
    }
    if (/^(undo|undo 3d|undo last)/.test(low)) {
      if (undoStack.length) {
        currentModel = undoStack.pop();
        selectedId = null; soloId = null;
        rebuildScene();
        return { ok: true, message: `Undid last change on ${currentModel.title}.` };
      }
      return { ok: false, message: "Nothing to undo yet." };
    }
    if (/(show all parts|restore all|unhide all|exit solo)/.test(low)) {
      window.switchPane && window.switchPane("arch3d");
      soloId = null;
      getActivePartsArray().forEach((p) => { p.visible = true; });
      rebuildScene();
      return { ok: true, message: "Restored all hidden parts." };
    }

    // 4. Instant Remove / Delete Part
    const mRem = low.match(/^(?:remove|delete|take off|detach|strip)\s+(?:the\s+)?(.+?)(?:\s+from\s+.*)?$/);
    if (mRem) {
      window.switchPane && window.switchPane("arch3d");
      const hits = findMatchingParts(mRem[1]);
      if (hits.length) {
        pushUndo();
        const names = hits.map((h) => h.name);
        if (currentModel.isGlb) {
          hits.forEach((h) => { h.visible = false; });
        } else {
          const ids = new Set(hits.map((h) => h.id));
          currentModel.parts = currentModel.parts.filter((p) => !ids.has(p.id));
        }
        selectedId = null;
        rebuildScene();
        return { ok: true, message: `Removed ${names.join(", ")} from ${currentModel.title}. Say "undo" to bring it back.` };
      }
      // Fall back to AI edit if user described it conceptually
      return await editObjectWithAI(text);
    }

    // 5. Instant Hide / Solo / Inspect Part
    const mHide = low.match(/^hide\s+(?:the\s+)?(.+)$/);
    if (mHide) {
      window.switchPane && window.switchPane("arch3d");
      const hits = findMatchingParts(mHide[1]);
      if (hits.length) {
        hits.forEach((h) => { h.visible = false; });
        rebuildScene();
        return { ok: true, message: `Hidden ${hits.map((h) => h.name).join(", ")}.` };
      }
    }
    const mSolo = low.match(/^(?:solo|isolate|inspect|check|focus on)\s+(?:the\s+)?(.+)$/);
    if (mSolo) {
      window.switchPane && window.switchPane("arch3d");
      const hits = findMatchingParts(mSolo[1]);
      if (hits.length) {
        selectedId = hits[0].id;
        soloId = hits[0].id;
        rebuildScene();
        return { ok: true, message: `Isolating ${hits[0].name}: ${hits[0].desc || hits[0].material || "selected part"}.` };
      }
    }

    // 6. Instant Color / Material change
    const mCol = low.match(/^(?:make|color|paint|change)\s+(?:the\s+)?(.+?)\s+(?:to\s+)?(red|crimson|blue|cyan|aqua|teal|green|emerald|yellow|gold|orange|purple|violet|pink|white|silver|chrome|gray|grey|black|titanium|bronze|copper|glass|metal|carbon|glow|emissive|matte)$/);
    if (mCol && currentModel && !currentModel.isGlb) {
      window.switchPane && window.switchPane("arch3d");
      const hits = findMatchingParts(mCol[1]);
      if (hits.length) {
        pushUndo();
        const targetVal = mCol[2];
        hits.forEach((p) => {
          if (MATERIAL_PRESETS[targetVal]) p.material = targetVal;
          if (COLOR_MAP[targetVal]) p.color = COLOR_MAP[targetVal];
        });
        rebuildScene();
        return { ok: true, message: `Updated ${hits.map((h) => h.name).join(", ")} to ${targetVal}.` };
      }
    }

    // 7. Add / Replace / Modify parts with AI
    if (/^(?:add|attach|put|install|mount|replace|modify|change|upgrade|resize|scale)\s+/.test(low)) {
      window.switchPane && window.switchPane("arch3d");
      return await editObjectWithAI(text);
    }

    // 8. Generate ANY new 3D object
    const mGen = text.match(/(?:make|build|create|design|generate|show|render|model)\s+(?:me\s+)?(?:a\s+|an\s+)?(?:futuristic\s+|realistic\s+)?3d\s+(?:model\s+of\s+|view\s+of\s+|object\s+of\s+)?(.+)$/i);
    if (mGen) {
      window.switchPane && window.switchPane("arch3d");
      const subject = mGen[1].trim();
      const sLow = subject.toLowerCase();
      if (/^(6[- ]?dof\s+)?robot(?:ic)?\s*arm$/.test(sLow)) { loadPreset("arm"); return { ok: true, message: "Loaded 3D 6-DOF Robotic Arm with 13 inspectable parts." }; }
      if (/^(humanoid|humanoid\s+robot|mech)$/.test(sLow)) { loadPreset("humanoid"); return { ok: true, message: "Loaded 3D Humanoid Mech with 18 inspectable parts." }; }
      if (/^(drone|quadcopter|stealth\s+drone)$/.test(sLow)) { loadPreset("drone"); return { ok: true, message: "Loaded 3D Stealth Quadcopter with 18 inspectable parts." }; }
      if (/^(hypercar|ev\s+hypercar|sports\s+car)$/.test(sLow)) { loadPreset("hypercar"); return { ok: true, message: "Loaded 3D Electric Hypercar with 17 inspectable parts." }; }
      return await generateAnyObjectWithAI(subject);
    }

    return null;
  }

  window.VesperStudio3D = {
    init,
    resize,
    loadPreset,
    setRenderMode,
    setExplode,
    handleCommand,
    generateAnyObjectWithAI,
    editObjectWithAI,
    renderOriginalRealisticPhoto,
    generateTripoGlb,
    toggleRotate: () => {
      autoRotate = !autoRotate;
      const b = document.getElementById("rotToggleBtn");
      if (b) b.classList.toggle("active", autoRotate);
    },
    undo: () => {
      if (!undoStack.length) return;
      currentModel = undoStack.pop();
      selectedId = null; soloId = null;
      rebuildScene();
    },
    selectPart: (id) => {
      selectedId = (selectedId === id) ? null : id;
      rebuildScene();
    },
    soloPart: (id) => {
      soloId = (soloId === id) ? null : id;
      selectedId = id;
      rebuildScene();
    },
    togglePartVisible: (id) => {
      const p = getActivePartsArray().find((x) => x.id === id);
      if (!p) return;
      p.visible = (p.visible === false);
      if (soloId === id && !p.visible) soloId = null;
      rebuildScene();
    },
    removePartById: (id) => {
      if (!currentModel) return;
      pushUndo();
      if (currentModel.isGlb) {
        const p = glbMeshList.find((x) => x.id === id);
        if (p) p.visible = false;
      } else {
        currentModel.parts = currentModel.parts.filter((x) => x.id !== id);
      }
      if (selectedId === id) selectedId = null;
      if (soloId === id) soloId = null;
      rebuildScene();
    },
    recolorPart: (id, hex) => {
      if (!currentModel || currentModel.isGlb) return;
      const p = currentModel.parts.find((x) => x.id === id);
      if (!p) return;
      pushUndo();
      p.color = hex;
      rebuildScene();
    },
    rematerialPart: (id, mat) => {
      if (!currentModel || currentModel.isGlb) return;
      const p = currentModel.parts.find((x) => x.id === id);
      if (!p) return;
      pushUndo();
      p.material = mat;
      rebuildScene();
    },
    runPromptBar: async (mode) => {
      const inp = document.getElementById("studio3dInput");
      const val = (inp?.value || "").trim();
      if (!val) return;
      inp.value = "";
      let res;
      if (mode === "tripo") res = await generateTripoGlb(val);
      else if (mode === "generate") res = await generateAnyObjectWithAI(val);
      else res = (await handleCommand(val)) || (await editObjectWithAI(val));
      if (res && res.message) {
        setStatus(res.message);
        if (window.vesperSpeak) window.vesperSpeak(res.message, "");
      }
    }
  };

  document.addEventListener("DOMContentLoaded", () => {
    setTimeout(init, 60);
  });
})();
