"""VESPER OS v10 — Ultimate Part 2 Autonomous Hub Server (Windows & Android)."""

from contextlib import asynccontextmanager
from datetime import datetime, timezone
import platform
import socket
from typing import Any, Dict, List, Optional, Set

from fastapi import FastAPI, Header, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.architect_3d import Architect3DEngine
from backend.brain_providers import BrainEngine, build_system_prompt
from backend.config import ROOT_DIR, settings
from backend import api_vault
api_vault.load_into_runtime()
from backend.creative_studio import CreativeStudio
from backend.desktop_agent import DesktopAgent
from backend.mcp_client import MCPBridge
from backend.neural_voice import NeuralVoiceEngine
from backend.proactive_daemon import ProactiveDaemon
from backend.reflex_router import ReflexRouter
from backend.routines_smarthome import SmartHomeAndRoutines
from backend.safety_gate import SafetyGate
from backend.second_brain import SecondBrain
from backend.swarm_orchestrator import SwarmOrchestrator
from backend.trading_engine import TradingEngine
from backend.vector_memory import VectorGraphMemory
from backend.self_coder import SelfCodingEngine
from backend.realtime_audio import PCMStreamSession
from backend.pairing import PairingManager
from backend.recall_timeline import RecallTimeline
from backend.hardware_advisor import profile_hardware
from backend.personal_trainer import PersonalTrainer
from backend.robotics_sim import RoboticsEngineeringEngine
from backend.autonomous_coder import AutonomousCoder
from backend.browser_agent import LocalBrowserAgent
from backend.local_rag_vault import LocalRAGVault
from backend.p2p_sync import EncryptedP2PSync
from backend.security_guardian import SecurityGuardian
from backend.vision_copilot import VisionCoPilot
from backend.meeting_transcriber import MeetingTranscriber
from backend.parametric_cad import ParametricCADEngine
from backend.lan_cluster import LANComputeCluster
from backend.vault_backup import VaultBackupManager
from backend.reverse_engineering import ReverseEngineeringLab
from backend.persona_engine import PersonaEngine
from backend.tactical_simulator import TacticalSimulator
from backend.wellness_companion import WellnessCompanion
from backend.mobility_copilot import MobilityCoPilot
from backend.universal_translator import UniversalTranslator
from backend.hybrid_router import HybridBrainRouter
from backend.hardware_flasher import HardwareFlasherBridge
from backend.toolchain_installer import ToolchainBootstrapper
from backend.quantum_lab import QuantumLab
from backend.symbolic_verifier import SymbolicVerifier
from backend.biosignal_bci import BioSignalBridge
from backend.goal_dag import GoalDAGPlanner
from backend.digital_twin import DigitalTwinScanner
from backend.reflexion_engine import ReflexionEngine
from backend.materials_lab import MaterialsChemistryLab
from backend.audit_ledger import CryptographicAuditLedger
from backend.agent_mesh import EncryptedAgentMesh
from backend.cinema_director import Cinema3DDirector
from backend.nanotech_neural_lab import NanoNeuralLab
from backend.self_healer import SelfHealingWatchdog
from backend.sleep_consolidator import SleepCycleConsolidator
from backend.biometric_lock import BiometricOwnerLock
from backend.offgrid_mesh import OffGridMeshRelay
from backend.cinema_audio_synth import SpatialAudioSynth

second_brain = SecondBrain(settings.VAULT_DIR, settings.MEMORY_FILE)
router = ReflexRouter()
engine = BrainEngine()
safety_gate = SafetyGate()
smart_home = SmartHomeAndRoutines(settings.ROUTINES_FILE)
studio = CreativeStudio()
trader = TradingEngine(settings.TRADES_LOG_FILE)
architect = Architect3DEngine(settings.EXPORTS_DIR)
swarm = SwarmOrchestrator(engine)
desktop_agent = DesktopAgent()
mcp_bridge = MCPBridge()
voice_engine = NeuralVoiceEngine()
vector_memory = VectorGraphMemory(settings.DATA_DIR / 'vesper_vectors.db')
self_coder = SelfCodingEngine(ROOT_DIR / 'plugins')
pairing = PairingManager()
recall_timeline = RecallTimeline(settings.DATA_DIR / 'vesper_recall.db')
personal_trainer = PersonalTrainer(settings.EXPORTS_DIR)
robotics_sim = RoboticsEngineeringEngine(settings.EXPORTS_DIR)
auto_coder = AutonomousCoder(settings.SAFE_FILES_DIR / "projects")
browser_agent = LocalBrowserAgent()
rag_vault = LocalRAGVault(settings.DATA_DIR / "vesper_rag.db")
p2p_sync = EncryptedP2PSync(settings.PAIRING_PIN or "vesper-v10-local-key")
security_guardian = SecurityGuardian()
vision_copilot = VisionCoPilot()
meeting_transcriber = MeetingTranscriber()
parametric_cad = ParametricCADEngine(settings.EXPORTS_DIR)
lan_cluster = LANComputeCluster()
vault_backup = VaultBackupManager(ROOT_DIR, settings.PAIRING_PIN or "vesper-v11-backup-key")
re_lab = ReverseEngineeringLab(settings.SAFE_FILES_DIR)
persona_engine = PersonaEngine()
tactical_sim = TacticalSimulator()
wellness = WellnessCompanion()
mobility = MobilityCoPilot()
translator = UniversalTranslator()
hybrid_router = HybridBrainRouter()
hardware_flasher = HardwareFlasherBridge()
toolchain_bootstrapper = ToolchainBootstrapper()
quantum_lab = QuantumLab(settings.EXPORTS_DIR)
symbolic_verifier = SymbolicVerifier()
biosignal_bci = BioSignalBridge()
goal_dag = GoalDAGPlanner(settings.DATA_DIR / "vesper_goals.db")
digital_twin = DigitalTwinScanner()
reflexion_engine = ReflexionEngine(settings.DATA_DIR / "vesper_reflexion.db")
materials_lab = MaterialsChemistryLab()
audit_ledger = CryptographicAuditLedger(settings.DATA_DIR / "vesper_audit_ledger.db")
agent_mesh = EncryptedAgentMesh(settings.PAIRING_PIN or "vesper-v16-mesh-key")
cinema_director = Cinema3DDirector(settings.EXPORTS_DIR, architect)
nano_neural_lab = NanoNeuralLab()
self_healer = SelfHealingWatchdog(ROOT_DIR, settings.DATA_DIR, audit_ledger)
sleep_consolidator = SleepCycleConsolidator(second_brain, vector_memory, reflexion_engine, personal_trainer)
biometric_lock = BiometricOwnerLock(settings.DATA_DIR / "vesper_biometrics.db")
offgrid_mesh = OffGridMeshRelay(settings.PAIRING_PIN or "vesper-offgrid-v20")
spatial_audio = SpatialAudioSynth(settings.EXPORTS_DIR)

ws_clients: Set[WebSocket] = set()
android_command_queue: List[Dict[str, Any]] = []

state: Dict[str, Any] = {
    "name": "VESPER",
    "brain": settings.DEFAULT_BRAIN,
    "language": "English",
    "lang_code": "en-US",
    "humor": 35,
    "sleep_mode": False,
    "active_view": "architect",
    "history": [],
}


async def broadcast_ws(payload: Dict[str, Any]) -> None:
    dead = []
    for ws in list(ws_clients):
        try:
            await ws.send_json(payload)
        except Exception:
            dead.append(ws)
    for ws in dead:
        ws_clients.discard(ws)


daemon = ProactiveDaemon(settings.PROACTIVE_INTERVAL_SEC, broadcast_ws)


@asynccontextmanager
async def lifespan(app: FastAPI):
    daemon.start()
    pairing.start_mdns_broadcast()
    yield
    pairing.stop_mdns_broadcast()
    await daemon.stop()


app = FastAPI(title="VESPER OS v20 — Sovereign Complete Edition (Windows & Android)", version="20.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


def verify_pin(x_vesper_pin: Optional[str]) -> None:
    if settings.PAIRING_PIN and x_vesper_pin != settings.PAIRING_PIN:
        raise HTTPException(status_code=401, detail="Invalid VESPER pairing PIN.")


def get_telemetry() -> Dict[str, Any]:
    cpu, ram, bat = 0.0, 0.0, None
    try:
        import psutil
        cpu = psutil.cpu_percent(interval=0.1)
        ram = psutil.virtual_memory().percent
        b = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
        bat = round(b.percent, 1) if b else None
    except ImportError:
        pass
    return {"os": f"{platform.system()} {platform.release()}", "cpu_percent": cpu, "ram_percent": ram, "battery_percent": bat, "vault_notes": len(second_brain.notes), "memories": len(second_brain.load_memories())}


class ChatRequest(BaseModel):
    message: str
    image_base64: Optional[str] = None


class StateUpdate(BaseModel):
    brain: Optional[str] = None
    language: Optional[str] = None
    lang_code: Optional[str] = None
    humor: Optional[int] = None
    sleep_mode: Optional[bool] = None


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    ws_clients.add(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        ws_clients.discard(ws)


@app.get("/api/health")
async def health():
    return {
        "name": "VESPER OS v3",
        "status": "sleeping" if state["sleep_mode"] else "online",
        "voice": voice_engine.get_voice_profile(),
        "state": {k: v for k, v in state.items() if k != "history"},
        "telemetry": get_telemetry(),
        "alerts": daemon.alerts[-5:],
        "active_providers": api_vault.get_configured_providers(),
    }


@app.get("/api/galaxy")
async def galaxy():
    second_brain.refresh()
    return second_brain.get_galaxy_payload()


@app.get("/api/architect")
async def get_architect_scene():
    return architect.current_scene


@app.get("/api/exports/{filename}")
async def download_export(filename: str):
    target = (settings.EXPORTS_DIR / filename).resolve()
    if not str(target).startswith(str(settings.EXPORTS_DIR)) or not target.exists():
        raise HTTPException(status_code=404, detail="Export not found")
    return FileResponse(target, filename=filename)


@app.get("/api/android/commands")
async def poll_android_commands():
    cmds = list(android_command_queue)
    android_command_queue.clear()
    return {"commands": cmds}


@app.post("/api/state")
async def update_state(req: StateUpdate):
    for f in ("brain", "language", "lang_code", "humor", "sleep_mode"):
        v = getattr(req, f)
        if v is not None:
            state[f] = v
    return {"state": {k: v for k, v in state.items() if k != "history"}}


async def _execute_approved(action_type: str, payload: Dict[str, Any]) -> str:
    audit_ledger.record(action_type, payload)
    if action_type == "place_trade":
        rec = await trader.execute_approved_order(payload["side"], payload["qty"], payload["symbol"])
        return f"Order executed ({rec['mode']}): {rec['side'].upper()} {rec['qty']} {rec['symbol']} — {rec['status']}."
    if action_type == "desktop_action":
        sub = payload.get("subaction", "")
        res = desktop_agent.execute("open_app" if sub == "open" else "type_text", {"app": payload.get("target", ""), "text": payload.get("target", "")})
        return res["message"]
    if action_type in ("send_message", "place_call", "clear_cache", "locked_app_action"):
        cmd = {"type": action_type, **payload, "queued_at": datetime.now(timezone.utc).isoformat()}
        android_command_queue.append(cmd)
        await broadcast_ws({"type": "android_command", "command": cmd})
        return f"Confirmed. Dispatched '{action_type}' to your Android Vesper agent."
    if action_type == "publish_youtube":
        return (await studio.publish_youtube(payload.get("instruction", "")))["note"]
    if action_type == "browser_mutation":
        res = await browser_agent.run_task(payload.get("url", ""), payload.get("instruction", ""), approved=True)
        return f"Browser action executed ({res.get('status')}): {res.get('title') or res.get('note', '')}"
    if action_type == "flash_firmware":
        res = hardware_flasher.flash_firmware(settings.EXPORTS_DIR / payload.get("file", ""), payload.get("port", "COM3"))
        return f"Firmware Flash ({res['status']}): {res.get('message') or res.get('output', '')[:300]}"
    if action_type == "clear_recall":
        n = recall_timeline.clear_all()
        return f"Cleared {n} encrypted snapshots from your private Recall timeline."
    if action_type == "delete_file":
        target = (settings.SAFE_FILES_DIR / payload["filename"]).resolve()
        if str(target).startswith(str(settings.SAFE_FILES_DIR)) and target.exists():
            target.unlink()
            return f"Deleted '{payload['filename']}'."
        return f"File '{payload['filename']}' not found in safe workspace."
    return f"Executed {action_type}."


@app.post("/api/chat")
async def chat(req: ChatRequest, x_vesper_pin: Optional[str] = Header(default=None)):
    verify_pin(x_vesper_pin)

    if safety_gate.has_pending:
        verdict = safety_gate.consume_decision(req.message)
        act = verdict["action"]
        if verdict["decision"] == "approved":
            reply = await _execute_approved(act.action_type, act.payload)
            return {"reply": reply, "route": {"tier": "safety_approved", "action": act.action_type}, "state": {k: v for k, v in state.items() if k != "history"}, "cited_notes": [], "architect_scene": None, "pending_confirmation": None}
        if verdict["decision"] == "denied":
            return {"reply": f"Cancelled: {act.summary}.", "route": {"tier": "safety_denied", "action": act.action_type}, "state": {k: v for k, v in state.items() if k != "history"}, "cited_notes": [], "architect_scene": None, "pending_confirmation": None}
        return {"reply": f"Say YES (or Thumbs Up) to confirm, or NO (or Fist) to cancel: {act.summary}", "route": {"tier": "safety_waiting", "action": act.action_type}, "state": {k: v for k, v in state.items() if k != "history"}, "cited_notes": [], "architect_scene": None, "pending_confirmation": {"token": act.token, "summary": act.summary}}

    decision = router.route(req.message, state["brain"], sleep_mode=state["sleep_mode"], has_image=bool(req.image_base64))

    if decision.tier == "risky_reflex":
        summary = f"{decision.action.replace('_', ' ').title()}: {decision.payload}"
        pending = safety_gate.stage(decision.action, summary, decision.payload or {})
        return {"reply": f"Safety check: {summary}. Say YES or give a Thumbs Up to proceed, or NO to cancel.", "route": {"tier": "safety_gate", "action": decision.action}, "state": {k: v for k, v in state.items() if k != "history"}, "cited_notes": [], "architect_scene": None, "pending_confirmation": {"token": pending.token, "summary": pending.summary}}

    if decision.tier == "swarm":
        res = await swarm.run_swarm(decision.payload["objective"], state["brain"])
        return {"reply": res["summary"], "route": {"tier": "swarm", "action": "run_swarm"}, "state": {k: v for k, v in state.items() if k != "history"}, "cited_notes": [], "architect_scene": None, "pending_confirmation": None}

    if decision.tier == "reflex":
        act, p = decision.action, (decision.payload or {})
        arch_scene = None
        if act == "architect_3d":
            arch_scene = architect.generate_architecture(p["prompt"])
            state["active_view"] = "architect"
            reply = f"3D Forge ready: {arch_scene['title']} ({arch_scene['category']}, {arch_scene['part_count']} parts). Exportable to {arch_scene['stl_file']} (3D print), {arch_scene['obj_file']} (Blender), and {arch_scene['dxf_file']} (CAD)."
        elif act == "architect_3d_edit":
            arch_scene = architect.modify_current(p["instruction"])
            reply = f"Updated 3D Architect view (exploded={arch_scene['exploded']}, wireframe={arch_scene['wireframe']})."
        elif act == "sleep_mode":
            state["sleep_mode"] = True
            reply = "Vesper entering sleep mode. Say 'turn on' to wake me."
        elif act == "wake_up":
            state["sleep_mode"] = False
            reply = "Vesper online and listening."
        elif act == "sleeping_ignore":
            reply = "(Vesper is sleeping — say 'turn on' to wake.)"
        elif act == "switch_brain":
            state["brain"] = p["brain"]
            reply = f"Brain switched to {state['brain']}."
        elif act == "switch_language":
            state["language"], state["lang_code"] = p["language"], p["code"]
            reply = f"Language switched to {state['language']}."
        elif act == "set_humor":
            state["humor"] = p["humor"]
            reply = f"Humor dial set to {state['humor']}%."
        elif act == "remember":
            entry = second_brain.add_memory(p["fact"])
            vector_memory.add_memory(p["fact"])
            reply = f"Remembered: {entry['fact']}"
        elif act == "android_control":
            android_command_queue.append({"type": "android_control", **p})
            reply = f"Dispatched Android command: {p.get('cmd')}."
        elif act == "smart_home":
            reply = (await smart_home.control_home_assistant(p["target"], p["state"]))["message"]
        elif act == "run_routine":
            rt = smart_home.find_routine(p["name"])
            reply = f"Running routine '{rt['name']}' ({len(rt['steps'])} steps)." if rt else f"Routine '{p['name']}' not found."
        elif act == "generate_motion_video":
            reply = (await studio.create_motion_video(p["prompt"]))["note"]
        elif act == "generate_image":
            reply = (await studio.create_image(p["prompt"]))["note"]
        elif act == "pause_recall":
            recall_timeline.enabled = False
            reply = "Private Recall timeline paused."
        elif act == "search_recall":
            hits = recall_timeline.search(p["query"])
            reply = ("Recall matches: " + " | ".join(f"[{h['app_name']}] {h['snippet']}" for h in hits[:3])) if hits else "No matching snapshots found in your Recall timeline."
        elif act == "robotics_engineering":
            pack = robotics_sim.full_engineering_pack(architect.current_scene)
            phys = pack["physics"]
            reply = (
                f"Robotics Engineering Pack ready for {pack['title']}: "
                f"Mass {phys['estimated_mass_kg']} kg, Peak Torque {phys['required_peak_torque_nm']} N·m, "
                f"Battery {phys['recommended_battery_wh']} Wh ({phys['estimated_runtime_min']} min). "
                f"Exported {pack['urdf_file']} (URDF), {pack['kicad_file']} (KiCad PCB), "
                f"{pack['arduino_ino_file']} (ESP32), and {pack['ros2_node_file']} (ROS 2)."
            )
        elif act == "autonomous_coder":
            res = await auto_coder.agentic_build_and_repair(
                p["objective"],
                language=p.get("stack", "python"),
                brain_engine=engine,
                brain_name=state["brain"],
                max_iterations=3,
            )
            reply = (
                f"Autonomous Coder built '{res['project']}' ({res['language']}) in {res['iterations']} pass(es) "
                f"with files {res['files']} (Git: {res['git_snapshot']}). "
                f"Build/Test: {'PASSED' if res['tests_passed'] else 'NEEDS TOOLCHAIN/REVIEW'}."
            )
        elif act == "check_toolchains":
            tc = auto_coder.runner.detect_toolchains()
            found = [k for k, v in tc.items() if v]
            reply = f"Detected {len(found)} coding/RE toolchains on this machine: {', '.join(found)}."
        elif act == "reverse_engineer":
            try:
                info = re_lab.analyze_file(p["path"])
                reply = (
                    f"Static Analysis of {info['file']} ({info['binary_info'].get('format')}): "
                    f"{info['size_bytes']} bytes, entropy {info['overall_entropy']}, "
                    f"SHA256 {info['sha256'][:16]}..., {info['strings']['total_strings']} strings extracted."
                )
            except Exception as exc:
                reply = f"Reverse Engineering Lab could not open '{p['path']}': {exc}"
        elif act == "rag_index":
            r1 = rag_vault.index_directory(settings.VAULT_DIR)
            r2 = rag_vault.index_directory(settings.SAFE_FILES_DIR)
            reply = f"Offline RAG Vault indexed {r1['indexed_files'] + r2['indexed_files']} files ({r1['indexed_chunks'] + r2['indexed_chunks']} cited chunks)."
        elif act == "rag_search":
            hits = rag_vault.search(p["query"])
            reply = (
                "Local RAG Citations: " + " | ".join(f"{h['file']} (L{h['lines']}): {h['snippet'][:90]}" for h in hits[:3])
                if hits else "No matching chunks in your Local RAG Vault. Say 'index my docs' first."
            )
        elif act == "security_audit":
            aud = security_guardian.audit_system()
            reply = f"Security Guardian ({aud['os']}): Status {aud['status']}, {aud['process_count']} processes scanned, {len(aud['suspicious_temp_processes'])} temp-path alerts, {len(aud['listening_ports'])} listening ports."
        elif act == "scam_scan":
            res = security_guardian.analyze_message(p["text"])
            reply = f"Scam Shield: {res['threat_level']} ({res['risk_score']}/100). {res['recommendation']}"
        elif act == "p2p_sync":
            bundle = p2p_sync.encrypt_bundle("windows_hub", {"memories": second_brain.load_memories(), "architect": architect.current_scene.get("title")})
            reply = f"Encrypted P2P Sync bundle ready ({bundle['version']}, HMAC {bundle['hmac_sha256'][:12]}...) for Android LAN/WireGuard pull."
        elif act == "parametric_cad":
            cad = parametric_cad.export_openscad(architect.current_scene)
            reply = f"Parametric OpenSCAD exported: {cad['scad_file']} ({', '.join(cad['parametric_features'])})."
        elif act == "vision_copilot":
            b64 = vision_copilot.capture_windows_screen_b64()
            res = vision_copilot.analyze_frame(b64 or "", "Inspect the current screen and highlight any issues.", source="windows_screen")
            reply = f"Vision Co-Pilot ({res['engine']}): {res['analysis']}"
        elif act == "start_meeting":
            sess = meeting_transcriber.start_session(p.get("title", "VESPER Live Meeting"))
            reply = f"Offline Meeting Transcriber started (ID: {sess['session_id']}). Send audio/segments to /api/meeting/ingest and finish to auto-extract action items."
        elif act == "cluster_status":
            nodes = lan_cluster.list_nodes()
            reply = "LAN Compute Cluster: " + ", ".join(f"{n['name']} ({n['vram_gb']} GB VRAM)" for n in nodes)
        elif act == "backup_vault":
            bk = vault_backup.create_backup(settings.EXPORTS_DIR / "backups")
            reply = f"Encrypted Vault Backup created: {bk['backup_file']} ({bk['file_count']} files, {bk['size_bytes']} bytes)."
        elif act == "set_persona":
            try:
                snap = persona_engine.set_persona(p["persona"])
                state["humor"] = snap["humor"]
                reply = f"Persona switched to {snap['label']} (Humor {snap['humor']}%, Honesty {snap['honesty']}%, Empathy {snap['empathy']}%)."
            except ValueError as exc:
                reply = str(exc)
        elif act == "set_dial":
            snap = persona_engine.set_dial(p["dial"], p["value"])
            reply = f"TARS dial updated: {p['dial'].title()} set to {p['value']}% (Persona: {snap['label']})."
        elif act == "tactical_sim":
            sim = tactical_sim.simulate_options(p["scenario"])
            top = sim["analysis"][0]
            reply = (
                f"Tactical Simulation ({sim['trials']} Monte Carlo trials) for '{sim['scenario']}': "
                f"Recommended move: {sim['recommended_move']} "
                f"(Median {top['expected_median']}, Worst-case P5 {top['worst_case_p5']}, Win Prob {top['success_probability_pct']}%)."
            )
        elif act == "wellness_check":
            mood = wellness.analyze_mood(p["topic"])
            guide = wellness.first_aid_checklist(p["topic"])
            reply = f"Baymax Wellness ({mood['detected_state']}): {guide['steps'][0]} {mood['recommendation']} {mood['disclaimer']}"
        elif act == "decode_obd":
            dtc = mobility.decode_dtc(p["code"])
            reply = f"KITT Diagnostics [{dtc['code']} — {dtc['severity']}]: {dtc['meaning']}. Action: {dtc['action']}"
        elif act == "translate_text":
            tr = await translator.translate(p["text"], p["target"], engine, state["brain"])
            reply = f"Universal Translator ({tr['source_script']} -> {tr['target_language']}): {tr['translated']}"
        elif act == "scan_serial_ports":
            ports = hardware_flasher.list_serial_ports()
            reply = ("Detected USB/COM ports: " + ", ".join(f"{x['port']} ({x['description']})" for x in ports)) if ports else "No USB serial/COM ports detected (or install pyserial)."
        elif act == "bootstrap_plan":
            plan = toolchain_bootstrapper.get_bootstrap_plan()
            reply = f"Bootstrap Audit ({plan['hardware_tier']}): {len(plan['installed_tools'])} installed, {len(plan['missing_tools'])} optional compilers available via {plan['script']}."
        elif act == "hybrid_route_check":
            rec = hybrid_router.recommend_route(p.get("prompt", ""), lan_nodes=lan_cluster.list_nodes())
            reply = f"Hybrid Brain Auto-Router: complexity={rec['complexity']}, target={rec['target']}, model={rec['recommended_model']} ({rec['reason']})."
        elif act == "quantum_sim":
            q = quantum_lab.run_circuit(2)
            pqc = quantum_lab.derive_pqc_key(settings.PAIRING_PIN or "vesper-v15")
            reply = f"Quantum Lab (2-qubit Bell State): probs={q['probabilities']}, exported {q['qasm_file']}. PQC Hardening: {pqc['algorithm']} (FP {pqc['fingerprint']})."
        elif act == "symbolic_math":
            try:
                res = symbolic_verifier.verify_expression(p["expr"])
                reply = f"Symbolic Verifier: {res['expression']} = {res['verified_value']}."
            except Exception as exc:
                reply = f"Symbolic Verifier error: {exc}"
        elif act == "biosignal_check":
            bio = biosignal_bci.analyze_state()
            reply = f"Bio-Signal BCI/HRV: {bio['cognitive_state']} (Focus Index {bio['focus_index']}). {bio['adaptive_recommendation']}"
        elif act == "create_goal_dag":
            g = goal_dag.create_goal(p["title"])
            reply = f"Goal DAG created ({g['goal_id']}): '{g['title']}' with {len(g['nodes'])} milestones. Next ready: {g['ready_next'][0]['task']}."
        elif act == "reflexion_solve":
            res = await reflexion_engine.solve_with_reflexion(p["problem"], brain_engine=engine, brain_name=state["brain"])
            w = res["winner"]
            reply = f"Reflexion Engine (3-branch Tree-of-Thoughts): Winner '{w['name']}' (score {w['total_score']}). {w['approach']} Lesson saved to SQLite."
        elif act == "analyze_compound":
            try:
                c = materials_lab.analyze_compound(p["formula"])
                reply = f"Materials/Chemistry Lab [{c['formula']}]: Molar mass = {c['molar_mass_g_mol']} g/mol, composition = {c['composition']}."
            except Exception as exc:
                reply = f"Chemistry Lab error: {exc}"
        elif act == "recommend_materials":
            mats = materials_lab.recommend_materials(p.get("category", "structural"))
            top = ", ".join(m["name"] for m in mats[:3])
            reply = f"Top {p.get('category', 'structural')} materials: {top}."
        elif act == "verify_audit_ledger":
            ver = audit_ledger.verify_chain()
            reply = f"Cryptographic Audit Ledger: intact={ver['intact']}, blocks={ver['blocks_checked']}, head={ver.get('head_hash', '')[:16]}..."
        elif act == "mesh_status":
            peers = agent_mesh.list_peers()
            reply = f"Encrypted Agent Mesh: {len(peers)} trusted peer hub(s) registered."
        elif act == "cinema_3d_video":
            plan = await cinema_director.build_long_form_plan(
                p["topic"],
                target_minutes=p.get("minutes", 20),
                brain_engine=engine,
                brain_name=state["brain"],
            )
            reply = (
                f"3D Cinema Director built '{plan['topic']}' ({plan['target_minutes']} min, {plan['scene_count']} cinematic scenes). "
                f"Generated script ({plan['script_file']}), subtitles ({plan['srt_file']}), 3D asset ({plan['hero_obj']}), "
                f"and photorealistic Blender 3D script ({plan['blender_script']})."
            )
        elif act == "nanotech_sim":
            sim = nano_neural_lab.simulate_nanostructure(10, 10, 50.0)
            reply = f"Nanotech Lab [{sim['structure']} — {sim['chirality']}]: {sim['electronic_type']}, diameter {sim['diameter_nm']} nm, ~{sim['approx_carbon_atoms']} carbon atoms, tensile {sim['estimated_tensile_gpa']} GPa."
        elif act == "spiking_neural_sim":
            snn = nano_neural_lab.simulate_spiking_network(16, 40)
            reply = f"Neuromorphic LIF Array ({snn['neurons']} neurons): {snn['total_spikes']} spikes ({snn['mean_firing_rate_hz']} Hz), energy {snn['estimated_neuromorphic_energy_nj']} nJ."
        elif act == "self_heal":
            res = self_healer.auto_heal_safe()
            diag = res["diagnostics"]
            reply = (
                f"Self-Healing Watchdog: {res['status']} — verified {diag['modules_verified']} backend modules, "
                f"compacted {res['databases_compacted']} SQLite DBs, audit ledger intact={diag['audit_ledger_intact']}, "
                f"{diag['disk_free_gb']} GB disk free."
            )
        elif act == "sleep_consolidate":
            c = sleep_consolidator.run_sleep_cycle()
            reply = (
                f"Sleep-Cycle Consolidation complete: {c['total_unique_memories']} unique memories, "
                f"{c['duplicates_pruned']} duplicates pruned, {c['reflexion_lessons_distilled']} Reflexion lessons distilled, "
                f"{c['knowledge_graph_triples_linked']} graph triples linked, LoRA snapshot refreshed."
            )
        elif act == "generate_soundtrack":
            tr = spatial_audio.generate_soundtrack(p.get("mood", "cyber_sci_fi"), p.get("duration_sec", 8), spatial_orbit=True)
            reply = f"Spatial 3D Soundtrack synthesized offline ({tr['mood']}, {tr['duration_sec']}s binaural stereo): {tr['file']} ({tr['size_bytes']} bytes)."
        elif act == "offgrid_send":
            pkt = offgrid_mesh.create_packet("windows_hub", p["message"], transport="lora")
            reply = f"Off-Grid Mesh Packet ready ({pkt['wire_bytes']} bytes, LoRa MTU OK={pkt['lora_mtu_ok']}, ID={pkt['packet']['id']})."
        elif act == "biometric_status":
            reply = "Biometric Owner Lock active. Enroll or verify your voiceprint at /api/biometric/enroll-voice and Face-ID at /api/biometric/enroll-face."
        elif act == "system_status":
            t = get_telemetry()
            reply = f"Vesper systems nominal on {t['os']}. CPU {t['cpu_percent']}%, RAM {t['ram_percent']}%, {t['vault_notes']} notes, {t['memories']} memories."
        else:
            reply = f"Executed {act}."
        return {"reply": reply, "route": {"tier": "reflex", "action": act}, "state": {k: v for k, v in state.items() if k != "history"}, "cited_notes": [], "architect_scene": arch_scene, "pending_confirmation": None}

    vault_hits = second_brain.search(req.message, top_k=3)
    sys_prompt = build_system_prompt(state["language"], persona_engine.humor, vault_hits, second_brain.load_memories()) + "\n" + persona_engine.prompt_directive()
    low_msg = req.message.lower()
    if any(k in low_msg for k in ("search web", "search online", "latest news", "look up")):
        web_ctx = await api_vault.tavily_search(req.message)
        if web_ctx:
            sys_prompt += f"\n\nLive Web Search Results:\n{web_ctx}"
    result = await engine.generate(state["brain"], req.message, sys_prompt, state["history"], req.image_base64, vault_hits=vault_hits)
    state["history"] = (state["history"] + [{"role": "user", "content": req.message}, {"role": "assistant", "content": result["reply"]}])[-16:]
    return {"reply": result["reply"], "provider": result["provider"], "route": {"tier": decision.tier, "action": "llm_chat"}, "state": {k: v for k, v in state.items() if k != "history"}, "cited_notes": [{"id": h["id"], "title": h["title"]} for h in vault_hits], "architect_scene": None, "pending_confirmation": None}




class TTSRequest(BaseModel):
    text: str


@app.post("/api/tts")
async def synthesize_tts(req: TTSRequest):
    audio_path = await voice_engine.synthesize(req.text)
    if audio_path and audio_path.exists():
        return FileResponse(audio_path)
    return {"mode": "browser_fallback", "text": req.text}




class PluginInstallRequest(BaseModel):
    name: str
    code: str


@app.post("/api/plugins/install")
async def install_plugin(req: PluginInstallRequest):
    audit = self_coder.audit_code(req.code)
    if not audit["safe"]:
        raise HTTPException(status_code=400, detail=audit["reason"])
    pending = safety_gate.stage("install_plugin", f"Hot-load self-written plugin '{req.name}'", req.model_dump())
    return {"status": "awaiting_confirmation", "pending_confirmation": {"token": pending.token, "summary": pending.summary}}


@app.get("/api/memory/search")
async def search_vector_memory(q: str):
    return {"query": q, "results": vector_memory.search(q), "stats": vector_memory.stats()}


@app.websocket("/ws/realtime")
async def realtime_voice_duplex(ws: WebSocket):
    """Full-Duplex Realtime Voice WebSocket with instant barge-in support."""
    await ws.accept()
    try:
        while True:
            msg = await ws.receive_json()
            if msg.get("type") == "barge_in":
                await ws.send_json({"type": "stop_audio", "status": "interrupted"})
                continue
            if msg.get("type") == "utterance" and msg.get("text"):
                resp = await chat(ChatRequest(message=msg["text"]))
                await ws.send_json({"type": "response", "reply": resp["reply"], "route": resp.get("route")})
    except WebSocketDisconnect:
        pass




@app.websocket("/ws/realtime_audio")
async def realtime_pcm_audio(ws: WebSocket):
    """Raw Binary PCM16 (16kHz Mono) Audio-to-Audio Streaming WebSocket with RMS VAD & Barge-In."""
    await ws.accept()
    session = PCMStreamSession()
    try:
        while True:
            packet = await ws.receive()
            if packet.get("bytes"):
                vad = session.ingest_pcm_chunk(packet["bytes"])
                if vad["barge_in"]:
                    await ws.send_json({"type": "stop_audio", "vad": vad})
            elif packet.get("text") == "END_UTTERANCE":
                transcript = session.flush_and_transcribe_offline()
                if transcript:
                    resp = await chat(ChatRequest(message=transcript))
                    await ws.send_json({"type": "response", "transcript": transcript, "reply": resp["reply"]})
                else:
                    await ws.send_json({"type": "no_speech"})
    except WebSocketDisconnect:
        pass




@app.get("/api/pairing")
async def get_pairing():
    return pairing.get_pairing_payload()


class RecallCaptureRequest(BaseModel):
    app_name: str
    text: str


@app.post("/api/recall/capture")
async def capture_recall(req: RecallCaptureRequest):
    return recall_timeline.record_snapshot(req.app_name, req.text)




@app.get("/api/hardware/profile")
async def hardware_profile():
    return profile_hardware()


@app.post("/api/training/export-lora")
async def export_personal_lora():
    return personal_trainer.export_lora_dataset(second_brain.notes, second_brain.load_memories())




class IKRequest(BaseModel):
    target_x: float
    target_y: float
    l1: float = 0.45
    l2: float = 0.40


@app.post("/api/robotics/simulate")
async def robotics_simulate():
    return robotics_sim.full_engineering_pack(architect.current_scene)


@app.post("/api/robotics/ik")
async def robotics_ik(req: IKRequest):
    return robotics_sim.solve_ik_2link(req.target_x, req.target_y, req.l1, req.l2)


class CoderRequest(BaseModel):
    objective: str
    stack: str = "python"


@app.post("/api/coder/scaffold")
async def coder_scaffold(req: CoderRequest):
    return auto_coder.scaffold_and_test(req.objective, req.stack)


class BrowserTaskRequest(BaseModel):
    url: str
    instruction: str


@app.post("/api/browser/task")
async def browser_task(req: BrowserTaskRequest):
    if browser_agent.requires_confirmation(req.instruction):
        pending = safety_gate.stage("browser_mutation", f"Browser action on {req.url}: {req.instruction}", req.model_dump())
        return {"status": "awaiting_confirmation", "pending_confirmation": {"token": pending.token, "summary": pending.summary}}
    return await browser_agent.run_task(req.url, req.instruction, approved=False)


@app.post("/api/rag/index")
async def rag_index():
    return {
        "vault": rag_vault.index_directory(settings.VAULT_DIR),
        "workspace": rag_vault.index_directory(settings.SAFE_FILES_DIR),
    }


@app.get("/api/rag/search")
async def rag_search(q: str):
    return {"query": q, "results": rag_vault.search(q)}


@app.post("/api/sync/export")
async def sync_export(x_vesper_pin: Optional[str] = Header(default=None)):
    verify_pin(x_vesper_pin)
    return p2p_sync.encrypt_bundle(
        "windows_hub",
        {
            "memories": second_brain.load_memories(),
            "architect_title": architect.current_scene.get("title"),
            "recall_enabled": recall_timeline.enabled,
        },
    )


class SyncImportRequest(BaseModel):
    version: str
    nonce_b64: str
    ciphertext_b64: str
    hmac_sha256: str


@app.post("/api/sync/import")
async def sync_import(req: SyncImportRequest, x_vesper_pin: Optional[str] = Header(default=None)):
    verify_pin(x_vesper_pin)
    try:
        decoded = p2p_sync.decrypt_bundle(req.model_dump())
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    imported = 0
    for mem in decoded.get("payload", {}).get("memories", []):
        fact = mem.get("fact") if isinstance(mem, dict) else str(mem)
        if fact:
            second_brain.add_memory(fact)
            imported += 1
    return {"status": "synced", "source_device": decoded.get("device_id"), "imported_memories": imported}


class ScamScanRequest(BaseModel):
    text: str
    sender: str = "unknown"


@app.post("/api/security/scan-message")
async def security_scan_message(req: ScamScanRequest):
    return security_guardian.analyze_message(req.text, req.sender)


@app.get("/api/security/system-audit")
async def security_system_audit():
    return security_guardian.audit_system()




class VisionFrameRequest(BaseModel):
    frame_base64: str = ""
    prompt: str = "Describe what you see and flag any errors."
    source: str = "camera"


@app.post("/api/vision/analyze")
async def vision_analyze(req: VisionFrameRequest):
    b64 = req.frame_base64 or (vision_copilot.capture_windows_screen_b64() or "")
    return vision_copilot.analyze_frame(b64, req.prompt, req.source)


@app.websocket("/ws/vision_stream")
async def vision_stream_ws(ws: WebSocket):
    """Real-time low-FPS Windows Screen / Android Camera Co-Pilot stream."""
    await ws.accept()
    try:
        while True:
            msg = await ws.receive_json()
            res = vision_copilot.analyze_frame(
                msg.get("frame_base64", ""),
                msg.get("prompt", "Watch live and report key changes or errors."),
                msg.get("source", "live_stream"),
            )
            await ws.send_json(res)
    except WebSocketDisconnect:
        pass


class MeetingStartReq(BaseModel):
    title: str = "VESPER Live Meeting"


class MeetingIngestReq(BaseModel):
    session_id: str
    speaker: str = "Speaker"
    text: str


@app.post("/api/meeting/start")
async def meeting_start(req: MeetingStartReq):
    return meeting_transcriber.start_session(req.title)


@app.post("/api/meeting/ingest")
async def meeting_ingest(req: MeetingIngestReq):
    return meeting_transcriber.ingest_segment(req.session_id, req.speaker, req.text)


@app.post("/api/meeting/finish/{session_id}")
async def meeting_finish(session_id: str):
    try:
        res = meeting_transcriber.finish_session(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    for item in res["action_items"]:
        second_brain.add_memory(f"Meeting Action ({res['title']}): {item}")
    return res


class ScadRequest(BaseModel):
    j1: float = 0.0
    j2: float = 0.0
    j3: float = 0.0


@app.post("/api/cad/scad")
async def export_parametric_scad(req: ScadRequest):
    return parametric_cad.export_openscad(architect.current_scene, req.model_dump())


class ClusterNodeReq(BaseModel):
    node_id: str
    name: str
    url: str
    vram_gb: float = 8.0


@app.get("/api/cluster/nodes")
async def cluster_nodes():
    return {"nodes": lan_cluster.list_nodes()}


@app.post("/api/cluster/register")
async def cluster_register(req: ClusterNodeReq):
    return lan_cluster.register_node(req.node_id, req.name, req.url, req.vram_gb)


@app.post("/api/backup/create")
async def backup_create(x_vesper_pin: Optional[str] = Header(default=None)):
    verify_pin(x_vesper_pin)
    return vault_backup.create_backup(settings.EXPORTS_DIR / "backups")




@app.get("/api/coder/toolchains")
async def coder_toolchains():
    return {"toolchains": auto_coder.runner.detect_toolchains()}


class AgenticBuildRequest(BaseModel):
    objective: str
    language: str = "python"
    max_iterations: int = 3
    timeout_sec: int = 120


@app.post("/api/coder/agentic-build")
async def coder_agentic_build(req: AgenticBuildRequest):
    return await auto_coder.agentic_build_and_repair(
        req.objective,
        language=req.language,
        brain_engine=engine,
        brain_name=state["brain"],
        max_iterations=req.max_iterations,
        timeout_sec=req.timeout_sec,
    )


class ReverseEngRequest(BaseModel):
    file_path: str


@app.post("/api/re/analyze")
async def re_analyze(req: ReverseEngRequest):
    try:
        return re_lab.analyze_file(req.file_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))




@app.get("/api/personas")
async def get_personas():
    return {"active": persona_engine.snapshot(), "available": persona_engine.list_personas()}


class PersonaSelectReq(BaseModel):
    persona: str


@app.post("/api/personas/select")
async def select_persona(req: PersonaSelectReq):
    try:
        snap = persona_engine.set_persona(req.persona)
        state["humor"] = snap["humor"]
        return snap
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


class TacticalSimReq(BaseModel):
    scenario: str
    options: Optional[List[Dict[str, Any]]] = None
    trials: int = 1000


@app.post("/api/tactical/simulate")
async def api_tactical_sim(req: TacticalSimReq):
    return tactical_sim.simulate_options(req.scenario, req.options, req.trials)


class WellnessReq(BaseModel):
    text: str


@app.post("/api/wellness/check")
async def api_wellness(req: WellnessReq):
    return {"mood": wellness.analyze_mood(req.text), "checklist": wellness.first_aid_checklist(req.text)}


@app.get("/api/mobility/dtc/{code}")
async def api_mobility_dtc(code: str):
    return mobility.decode_dtc(code)


class TranslateReq(BaseModel):
    text: str
    target_language: str


@app.post("/api/translate")
async def api_translate(req: TranslateReq):
    return await translator.translate(req.text, req.target_language, engine, state["brain"])




@app.get("/api/hardware/ports")
async def hardware_ports():
    return {"ports": hardware_flasher.list_serial_ports()}


@app.get("/api/hardware/elm327")
async def hardware_elm327(port: str = "COM3"):
    return hardware_flasher.query_elm327_status(port)


@app.get("/api/system/bootstrap-plan")
async def system_bootstrap_plan():
    return toolchain_bootstrapper.get_bootstrap_plan()


class HybridCheckReq(BaseModel):
    prompt: str
    has_image: bool = False


@app.post("/api/brain/hybrid-route")
async def brain_hybrid_route(req: HybridCheckReq):
    return hybrid_router.recommend_route(req.prompt, req.has_image, lan_cluster.list_nodes())




class QuantumCircuitReq(BaseModel):
    num_qubits: int = 2
    gates: Optional[List[Dict[str, Any]]] = None
    shots: int = 1024


@app.post("/api/quantum/simulate")
async def api_quantum_simulate(req: QuantumCircuitReq):
    return quantum_lab.run_circuit(req.num_qubits, req.gates, req.shots)


@app.get("/api/quantum/pqc-status")
async def api_quantum_pqc():
    return quantum_lab.derive_pqc_key(settings.PAIRING_PIN or "vesper-v15")


class MathVerifyReq(BaseModel):
    expression: str
    variables: Optional[Dict[str, float]] = None


@app.post("/api/math/verify")
async def api_math_verify(req: MathVerifyReq):
    try:
        return symbolic_verifier.verify_expression(req.expression, req.variables)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


class BioSignalReq(BaseModel):
    alpha: float = 0.35
    beta: float = 0.45
    theta: float = 0.20
    hr_bpm: float = 70.0
    hrv_ms: float = 55.0


@app.post("/api/bci/analyze")
async def api_bci_analyze(req: BioSignalReq):
    return biosignal_bci.analyze_state(req.alpha, req.beta, req.theta, req.hr_bpm, req.hrv_ms)


class GoalCreateReq(BaseModel):
    title: str
    milestones: Optional[List[Dict[str, Any]]] = None


@app.post("/api/goals/create")
async def api_goals_create(req: GoalCreateReq):
    return goal_dag.create_goal(req.title, req.milestones)


@app.get("/api/goals")
async def api_goals_list():
    return {"goals": goal_dag.list_goals()}


class PlyScanReq(BaseModel):
    name: str = "Scanned Object"
    ply_text: str


@app.post("/api/digital-twin/import-ply")
async def api_digital_twin_ply(req: PlyScanReq):
    try:
        return digital_twin.parse_ply_text(req.ply_text, req.name)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))




class ReflexionReq(BaseModel):
    problem: str
    constraints: Optional[List[str]] = None


@app.post("/api/apex/reflexion")
async def api_apex_reflexion(req: ReflexionReq):
    return await reflexion_engine.solve_with_reflexion(req.problem, req.constraints, engine, state["brain"])


@app.get("/api/apex/chemistry/{formula}")
async def api_apex_chemistry(formula: str):
    try:
        return materials_lab.analyze_compound(formula)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/apex/materials")
async def api_apex_materials(category: str = "structural"):
    return {"category": category, "materials": materials_lab.recommend_materials(category)}


@app.get("/api/apex/audit/verify")
async def api_apex_audit_verify():
    return audit_ledger.verify_chain()


class MeshPeerReq(BaseModel):
    peer_id: str
    name: str
    endpoint_url: str


@app.post("/api/apex/mesh/register")
async def api_apex_mesh_register(req: MeshPeerReq, x_vesper_pin: Optional[str] = Header(default=None)):
    verify_pin(x_vesper_pin)
    return agent_mesh.register_peer(req.peer_id, req.name, req.endpoint_url)


@app.get("/api/apex/mesh/peers")
async def api_apex_mesh_peers():
    return {"peers": agent_mesh.list_peers()}




class CinemaCreateReq(BaseModel):
    topic: str
    target_minutes: int = 20
    style: str = "3d_cinematic_universe"


@app.post("/api/cinema/create")
async def api_cinema_create(req: CinemaCreateReq):
    return await cinema_director.build_long_form_plan(
        req.topic,
        target_minutes=req.target_minutes,
        style=req.style,
        brain_engine=engine,
        brain_name=state["brain"],
    )


@app.get("/api/cinema/projects")
async def api_cinema_projects():
    return {"projects": cinema_director.list_projects(), "backends": cinema_director.detect_render_backends()}




class NanoSimReq(BaseModel):
    chiral_n: int = 10
    chiral_m: int = 10
    length_nm: float = 50.0


@app.post("/api/nanotech/simulate")
async def api_nanotech_sim(req: NanoSimReq):
    return nano_neural_lab.simulate_nanostructure(req.chiral_n, req.chiral_m, req.length_nm)


class SpikingSimReq(BaseModel):
    num_neurons: int = 16
    steps: int = 40
    input_current: float = 1.8


@app.post("/api/neural/spiking-sim")
async def api_spiking_sim(req: SpikingSimReq):
    return nano_neural_lab.simulate_spiking_network(req.num_neurons, req.steps, req.input_current)




@app.get("/api/system/diagnostics")
async def api_system_diagnostics():
    return self_healer.run_full_diagnostics()


@app.post("/api/system/self-heal")
async def api_system_self_heal():
    return self_healer.auto_heal_safe()


@app.post("/api/memory/sleep-cycle")
async def api_memory_sleep_cycle():
    return sleep_consolidator.run_sleep_cycle()




class BiometricEnrollReq(BaseModel):
    owner_name: str
    data_b64: str


class BiometricVerifyReq(BaseModel):
    data_b64: str


@app.post("/api/biometric/enroll-voice")
async def api_enroll_voice(req: BiometricEnrollReq):
    import base64
    return biometric_lock.enroll_voiceprint(req.owner_name, base64.b64decode(req.data_b64))


@app.post("/api/biometric/verify-voice")
async def api_verify_voice(req: BiometricVerifyReq):
    import base64
    return biometric_lock.verify_voiceprint(base64.b64decode(req.data_b64))


@app.post("/api/biometric/enroll-face")
async def api_enroll_face(req: BiometricEnrollReq):
    return biometric_lock.enroll_face(req.owner_name, req.data_b64)


@app.post("/api/biometric/verify-face")
async def api_verify_face(req: BiometricVerifyReq):
    return biometric_lock.verify_face(req.data_b64)


class OffGridSendReq(BaseModel):
    sender: str = "windows_hub"
    message: str
    transport: str = "lora"
    ttl_hops: int = 3


@app.post("/api/offgrid/create")
async def api_offgrid_create(req: OffGridSendReq):
    return offgrid_mesh.create_packet(req.sender, req.message, req.transport, req.ttl_hops)


@app.post("/api/offgrid/receive")
async def api_offgrid_receive(packet: Dict[str, Any]):
    return offgrid_mesh.receive_packet(packet)


@app.get("/api/offgrid/inbox")
async def api_offgrid_inbox():
    return {"messages": offgrid_mesh.inbox}


class SoundtrackReq(BaseModel):
    mood: str = "cyber_sci_fi"
    duration_sec: int = 8
    spatial_orbit: bool = True


@app.post("/api/audio/soundtrack")
async def api_audio_soundtrack(req: SoundtrackReq):
    return spatial_audio.generate_soundtrack(req.mood, req.duration_sec, req.spatial_orbit)


class ApiKeysSaveReq(BaseModel):
    keys: Dict[str, Any] = {}
    clear_keys: List[str] = []


class ApiKeyTestReq(BaseModel):
    key_name: str
    value: Optional[str] = None


@app.get("/api/settings/keys")
async def get_api_keys(x_vesper_pin: Optional[str] = Header(default=None)):
    verify_pin(x_vesper_pin)
    return api_vault.get_status_payload()


@app.post("/api/settings/keys")
async def save_api_keys(req: ApiKeysSaveReq, x_vesper_pin: Optional[str] = Header(default=None)):
    verify_pin(x_vesper_pin)
    return api_vault.save_keys(req.keys, req.clear_keys)


@app.delete("/api/settings/keys/{key_name}")
async def remove_api_key(key_name: str, x_vesper_pin: Optional[str] = Header(default=None)):
    verify_pin(x_vesper_pin)
    try:
        return api_vault.delete_key(key_name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/settings/keys/test")
async def test_api_key(req: ApiKeyTestReq, x_vesper_pin: Optional[str] = Header(default=None)):
    verify_pin(x_vesper_pin)
    return await api_vault.test_key(req.key_name, req.value)


WEB_DIR = ROOT_DIR / "web"
app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/")
async def index():
    return FileResponse(WEB_DIR / "index.html")


@app.get("/manifest.json")
async def manifest():
    return FileResponse(WEB_DIR / "manifest.json")


@app.get("/{asset_name}")
async def root_web_asset(asset_name: str):
    allowed = {"styles.css", "app.js", "studio3d.js", "pattern_engine.js", "quant_pro.js", "trading_studio.js", "gestures.js", "webxr_holo.js", "api-settings.js", "sw.js"}
    if asset_name in allowed and (WEB_DIR / asset_name).exists():
        return FileResponse(WEB_DIR / asset_name)
    raise HTTPException(status_code=404, detail="Not found")

