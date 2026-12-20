'''System-1 Reflex Router for VESPER OS v3.

Handles <1ms intent routing for:
- Wake word stripping ("Vesper, ..." / "Jarvis, ...") & Sleep Mode
- 3D Architect Engine ("make a 3D architect of...", "explode view", "blueprint mode")
- Multi-Agent Swarm ("swarm ...", "have your agents ...")
- Desktop Computer Control ("desktop open ...", "desktop click ...")
- Voice Safety-Gated actions (trades, messages, calls, delete file, YouTube upload, cache clear, locked-screen apps)
- Android Device Controls, Home Assistant, Routines, Creative Studio (AI Motion Video & Images)
'''

from dataclasses import dataclass
import re
from typing import Any, Dict, Optional


BRAIN_ALIASES: Dict[str, str] = {
    "local": "ollama_local",
    "offline": "ollama_local",
    "ollama": "ollama_local",
    "uncensored": "ollama_uncensored",
    "claude": "claude",
    "fable": "claude",
    "gpt": "openai",
    "openai": "openai",
    "astra": "openai",
    "gemini": "gemini",
    "grok": "grok",
    "deepseek": "deepseek",
    "perplexity": "perplexity",
    "mistral": "mistral",
    "openrouter": "openrouter",
}

LANGUAGE_CODES: Dict[str, str] = {
    "english": "en-US", "spanish": "es-ES", "french": "fr-FR", "german": "de-DE",
    "italian": "it-IT", "portuguese": "pt-BR", "hindi": "hi-IN", "telugu": "te-IN",
    "tamil": "ta-IN", "urdu": "ur-PK", "arabic": "ar-SA", "japanese": "ja-JP",
    "korean": "ko-KR", "chinese": "zh-CN", "russian": "ru-RU", "turkish": "tr-TR",
}


@dataclass
class RouteDecision:
    tier: str  # "reflex" | "risky_reflex" | "swarm" | "local" | "cloud"
    action: str
    target_brain: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None
    reason: str = ""


class ReflexRouter:
    def route(self, text: str, current_brain: str, sleep_mode: bool = False, has_image: bool = False) -> RouteDecision:
        cleaned = re.sub(r"^(?:hey\s+)?(?:vesper|jarvis)[,\s]+", "", text.strip(), flags=re.IGNORECASE).strip()
        lower = cleaned.lower()

        # 0. Sleep Mode
        if any(p in lower for p in ["turn on", "wake up", "resume listening"]):
            return RouteDecision(tier="reflex", action="wake_up", reason="Exit sleep mode")
        if sleep_mode:
            return RouteDecision(tier="reflex", action="sleeping_ignore", reason="Vesper is in sleep mode")
        if any(p in lower for p in ["turn off yourself", "go to sleep", "sleep mode"]):
            return RouteDecision(tier="reflex", action="sleep_mode", reason="Enter sleep mode")

        # 1. 3D Architect Engine (Generate & Live Voice Edit)
        m_arch = re.search(
            r"(?:make|build|create|design|generate|show|render|visualize)\s+(?:me\s+)?(?:a\s+)?3d\s+(?:model|architect(?:ure)?|nano(?:bot|tube)?|graphene|molecular|neural|bci|synapse|neuromorphic|robot(?:ic)?\s*arm|humanoid(?:\s+robot)?|robot|machine|engine|turbine|motor|drone|vehicle|car|hypercar|building|house|villa|tower|skyscraper|floor\s*plan|assembly)?\s*(?:of|for|with)?\s*(.*)$",
            cleaned,
            flags=re.IGNORECASE,
        )
        if m_arch:
            desc = cleaned
            return RouteDecision(tier="reflex", action="architect_3d", payload={"prompt": desc}, reason="3D Architect hologram generation")
        if any(k in lower for k in ["explode view", "exploded view", "collapse view", "blueprint mode", "wireframe mode", "add rooftop pool"]):
            return RouteDecision(tier="reflex", action="architect_3d_edit", payload={"instruction": cleaned}, reason="3D Architect live edit")

        # 2. Multi-Agent Swarm
        m_swarm = re.match(r"^(?:swarm|deploy swarm|run swarm)[:\s]+(.+)$", cleaned, flags=re.IGNORECASE)
        if m_swarm:
            return RouteDecision(tier="swarm", action="run_swarm", target_brain=current_brain, payload={"objective": m_swarm.group(1).strip()}, reason="Multi-agent parallel swarm")

        # 3. Brain, Language, Humor, Memory
        m_brain = re.search(r"(?:switch|change|use|set)\s+(?:to\s+)?(?:your\s+)?(?:the\s+)?([a-z0-9_-]+)\s*(?:brain|model|mode)?", lower)
        if m_brain and m_brain.group(1) in BRAIN_ALIASES:
            t = BRAIN_ALIASES[m_brain.group(1)]
            return RouteDecision(tier="reflex", action="switch_brain", target_brain=t, payload={"brain": t}, reason="Brain switch")
        m_lang = re.search(r"(?:speak|reply|switch|talk)\s+(?:in|to)\s+([a-z]+)", lower)
        if m_lang and m_lang.group(1) in LANGUAGE_CODES:
            ln = m_lang.group(1)
            return RouteDecision(tier="reflex", action="switch_language", payload={"language": ln.title(), "code": LANGUAGE_CODES[ln]}, reason="Language switch")
        m_humor = re.search(r"(?:humor|roast|sarcasm)\s*(?:level|dial|mode)?\s*(?:to\s*)?(\d{1,3})\s*%?", lower)
        if m_humor:
            return RouteDecision(tier="reflex", action="set_humor", payload={"humor": max(0, min(100, int(m_humor.group(1))))}, reason="Humor dial")
        m_rem = re.match(r"^remember\s+(?:that\s+)?(.+)$", cleaned, flags=re.IGNORECASE)
        if m_rem:
            return RouteDecision(tier="reflex", action="remember", payload={"fact": m_rem.group(1).strip()}, reason="Memory capture")

        # 3b. Private Recall Timeline
        if "clear recall" in lower or "wipe recall" in lower:
            return RouteDecision(tier="risky_reflex", action="clear_recall", reason="Wiping recall timeline requires confirmation")
        if "pause recall" in lower:
            return RouteDecision(tier="reflex", action="pause_recall", reason="Pause private recall timeline")
        m_rec = re.match(r"^recall\s+(?:what\s+i\s+saw\s+about\s+|about\s+)?(.+)$", cleaned, flags=re.IGNORECASE)
        if m_rec:
            return RouteDecision(tier="reflex", action="search_recall", payload={"query": m_rec.group(1).strip()}, reason="Search private recall timeline")

        # 4. Safety-Gated Risky Actions (Voice/Gesture Yes or No required)
        m_trade = re.search(r"\b(buy|sell)\s+(\d+(?:\.\d+)?)\s+(?:shares?\s+of\s+)?([A-Za-z]{1,6})\b", cleaned, flags=re.IGNORECASE)
        if m_trade:
            return RouteDecision(tier="risky_reflex", action="place_trade", payload={"side": m_trade.group(1).lower(), "qty": float(m_trade.group(2)), "symbol": m_trade.group(3).upper()}, reason="Trade requires approval")
        m_msg = re.search(r"(?:send|text|message|reply)\s+(?:on\s+)?(whatsapp|telegram|sms)?\s*(?:to\s+)?([a-zA-Z0-9_ ]+?)\s+(?:saying|that|:)\s*(.+)$", cleaned, flags=re.IGNORECASE)
        if m_msg:
            return RouteDecision(tier="risky_reflex", action="send_message", payload={"app": (m_msg.group(1) or "whatsapp").lower(), "recipient": m_msg.group(2).strip(), "body": m_msg.group(3).strip()}, reason="Message requires approval")
        m_call = re.match(r"^call\s+(.+)$", cleaned, flags=re.IGNORECASE)
        if m_call:
            return RouteDecision(tier="risky_reflex", action="place_call", payload={"recipient": m_call.group(1).strip()}, reason="Call requires approval")
        if "upload to youtube" in lower or "publish to youtube" in lower:
            return RouteDecision(tier="risky_reflex", action="publish_youtube", payload={"instruction": cleaned}, reason="YouTube publish requires approval")
        if "clear cache" in lower:
            return RouteDecision(tier="risky_reflex", action="clear_cache", payload={"cmd": "accessibility_clear_cache"}, reason="Cache clear requires approval")
        m_del = re.match(r"^delete\s+file\s+(.+)$", cleaned, flags=re.IGNORECASE)
        if m_del:
            return RouteDecision(tier="risky_reflex", action="delete_file", payload={"filename": m_del.group(1).strip()}, reason="Delete requires approval")
        m_desk = re.match(r"^desktop\s+(open|click|type)\s+(.+)$", cleaned, flags=re.IGNORECASE)
        if m_desk:
            return RouteDecision(tier="risky_reflex", action="desktop_action", payload={"subaction": m_desk.group(1).lower(), "target": m_desk.group(2).strip()}, reason="Desktop automation requires approval")

        # 5. Creative Studio, Android Controls, Smart Home & Routines
        m_vid = re.search(r"(?:make|create|generate)\s+(?:a\s+)?(?:real\s+)?(?:ai\s+)?(?:motion\s+)?video\s+(?:of|about)\s+(.+)$", cleaned, flags=re.IGNORECASE)
        if m_vid:
            return RouteDecision(tier="reflex", action="generate_motion_video", payload={"prompt": m_vid.group(1).strip()}, reason="AI motion video")
        m_img = re.search(r"(?:make|create|generate)\s+(?:an?\s+)?(?:ai\s+)?image\s+(?:of|about)\s+(.+)$", cleaned, flags=re.IGNORECASE)
        if m_img:
            return RouteDecision(tier="reflex", action="generate_image", payload={"prompt": m_img.group(1).strip()}, reason="AI image")
        if any(k in lower for k in ["flashlight on", "torch on"]):
            return RouteDecision(tier="reflex", action="android_control", payload={"cmd": "flashlight", "value": True}, reason="Torch on")
        if any(k in lower for k in ["flashlight off", "torch off"]):
            return RouteDecision(tier="reflex", action="android_control", payload={"cmd": "flashlight", "value": False}, reason="Torch off")
        if "screenshot" in lower:
            return RouteDecision(tier="reflex", action="android_control", payload={"cmd": "screenshot"}, reason="Screenshot")
        if "do not disturb" in lower or "dnd" in lower:
            return RouteDecision(tier="reflex", action="android_control", payload={"cmd": "dnd", "value": "off" not in lower}, reason="DND")
        m_open = re.match(r"^(open|close)\s+(.+?)(?:\s+while\s+locked)?$", cleaned, flags=re.IGNORECASE)
        if m_open:
            wl = "while locked" in lower
            return RouteDecision(tier="risky_reflex" if wl else "reflex", action="locked_app_action" if wl else "android_control", payload={"cmd": f"{m_open.group(1).lower()}_app", "app": m_open.group(2).strip(), "while_locked": wl}, reason="App control")
        m_ha = re.search(r"turn\s+(on|off)\s+(?:the\s+)?(.+?)\s+(light|lights|fan|ac|switch|tv)", lower)
        if m_ha:
            return RouteDecision(tier="reflex", action="smart_home", payload={"state": m_ha.group(1), "target": f"{m_ha.group(2)} {m_ha.group(3)}".strip()}, reason="Home Assistant")
        m_rt = re.match(r"^run\s+routine\s+(.+)$", cleaned, flags=re.IGNORECASE)
        if m_rt:
            return RouteDecision(tier="reflex", action="run_routine", payload={"name": m_rt.group(1).strip()}, reason="Routine")

        if any(k in lower for k in ["simulate physics", "export urdf", "generate pcb", "generate firmware", "ros2 code", "esp32 code", "kicad"]):
            return RouteDecision(tier="reflex", action="robotics_engineering", reason="Robotics physics, URDF, PCB & firmware")
        m_code = re.match(r"^(?:build|scaffold|code|compile)\s+(?:a\s+|an\s+)?(?:(python|c\+\+|cpp|c|rust|go|java|kotlin|android|csharp|c#|dotnet|javascript|typescript|node|web)\s+)?(?:app|project|tool|website|program|engine|kernel|module)\s+(?:for\s+|called\s+)?(.+)$", cleaned, flags=re.IGNORECASE)
        if m_code:
            lang = (m_code.group(1) or ("web" if "website" in lower else "python")).lower()
            return RouteDecision(tier="reflex", action="autonomous_coder", payload={"objective": m_code.group(2).strip(), "stack": lang}, reason=f"Autonomous {lang} coder")
        if any(k in lower for k in ["check toolchains", "installed compilers", "coding toolchains"]):
            return RouteDecision(tier="reflex", action="check_toolchains", reason="Detect Windows compilers & runtimes")
        m_re = re.match(r"^(?:reverse engineer|analyze binary|inspect apk|inspect exe|static analysis)\s+(.+)$", cleaned, flags=re.IGNORECASE)
        if m_re:
            return RouteDecision(tier="reflex", action="reverse_engineer", payload={"path": m_re.group(1).strip()}, reason="Offline static binary/APK analysis")
        m_rag = re.match(r"^(?:index\s+(?:my\s+)?(?:docs|documents|vault|codebase)|rag\s+index)$", cleaned, flags=re.IGNORECASE)
        if m_rag:
            return RouteDecision(tier="reflex", action="rag_index", reason="Index offline document & codebase vault")
        m_rsearch = re.match(r"^(?:search\s+(?:docs|documents|codebase|vault)\s+(?:for\s+)?)(.+)$", cleaned, flags=re.IGNORECASE)
        if m_rsearch:
            return RouteDecision(tier="reflex", action="rag_search", payload={"query": m_rsearch.group(1).strip()}, reason="Search offline RAG vault")
        if any(k in lower for k in ["security audit", "scan system", "privacy guardian", "check anomalies"]):
            return RouteDecision(tier="reflex", action="security_audit", reason="Windows/Android security audit")
        m_scam = re.match(r"^(?:scan\s+(?:message|sms|link)|check\s+scam)\s+(.+)$", cleaned, flags=re.IGNORECASE)
        if m_scam:
            return RouteDecision(tier="reflex", action="scam_scan", payload={"text": m_scam.group(1).strip()}, reason="Offline scam/phishing scan")
        if any(k in lower for k in ["p2p sync", "sync phone", "sync android", "encrypted sync"]):
            return RouteDecision(tier="reflex", action="p2p_sync", reason="Encrypted Windows-Android P2P sync")


        if any(k in lower for k in ["export scad", "parametric cad", "openscad"]):
            return RouteDecision(tier="reflex", action="parametric_cad", reason="Parametric OpenSCAD export")
        if any(k in lower for k in ["watch screen", "vision copilot", "screen copilot"]):
            return RouteDecision(tier="reflex", action="vision_copilot", reason="Live Windows screen vision co-pilot")
        if any(k in lower for k in ["start meeting", "transcribe meeting", "record meeting"]):
            return RouteDecision(tier="reflex", action="start_meeting", payload={"title": cleaned}, reason="Offline live meeting transcriber")
        if any(k in lower for k in ["cluster status", "lan nodes", "compute nodes"]):
            return RouteDecision(tier="reflex", action="cluster_status", reason="LAN compute cluster status")
        if any(k in lower for k in ["backup vault", "create backup", "encrypted backup"]):
            return RouteDecision(tier="reflex", action="backup_vault", reason="Encrypted local vault backup")


        m_pers = re.match(r"^(?:switch|set|activate)\s+(?:persona|mode)\s+(?:to\s+)?([a-z0-9\s]+)$", cleaned, flags=re.IGNORECASE)
        if m_pers:
            return RouteDecision(tier="reflex", action="set_persona", payload={"persona": m_pers.group(1).strip()}, reason="Switch AI persona")
        m_dial = re.match(r"^set\s+(honesty|empathy)\s+(?:to\s+)?(\d{1,3})%?$", cleaned, flags=re.IGNORECASE)
        if m_dial:
            return RouteDecision(tier="reflex", action="set_dial", payload={"dial": m_dial.group(1).lower(), "value": int(m_dial.group(2))}, reason="TARS behavioral dial")
        m_sim = re.match(r"^(?:simulate strategy|tactical sim|run simulation|wopr)\s*(.*)$", cleaned, flags=re.IGNORECASE)
        if m_sim:
            return RouteDecision(tier="reflex", action="tactical_sim", payload={"scenario": m_sim.group(1).strip() or "Strategic Resource Allocation"}, reason="Monte Carlo tactical simulation")
        m_well = re.match(r"^(?:wellness check|baymax|first aid)\s*(.*)$", cleaned, flags=re.IGNORECASE)
        if m_well:
            return RouteDecision(tier="reflex", action="wellness_check", payload={"topic": m_well.group(1).strip() or "general check-in"}, reason="Baymax wellness companion")
        m_dtc = re.match(r"^(?:decode obd|car code|kitt)\s+([pbc u]\d{4})$", cleaned, flags=re.IGNORECASE)
        if m_dtc:
            return RouteDecision(tier="reflex", action="decode_obd", payload={"code": m_dtc.group(1).strip()}, reason="KITT OBD-II diagnostic")
        m_tr = re.match(r"^translate\s+(.+?)\s+to\s+([a-zA-Z]+)$", cleaned, flags=re.IGNORECASE)
        if m_tr:
            return RouteDecision(tier="reflex", action="translate_text", payload={"text": m_tr.group(1).strip(), "target": m_tr.group(2).strip()}, reason="C-3PO universal translator")


        if any(k in lower for k in ["scan ports", "serial ports", "com ports", "usb devices"]):
            return RouteDecision(tier="reflex", action="scan_serial_ports", reason="Scan Windows USB/COM serial ports")
        m_flash = re.match(r"^flash\s+firmware\s+(\S+)(?:\s+(?:on|to)\s+(com\d+|/dev/\S+))?$", cleaned, flags=re.IGNORECASE)
        if m_flash:
            return RouteDecision(tier="risky_reflex", action="flash_firmware", payload={"file": m_flash.group(1), "port": m_flash.group(2) or "COM3"}, reason="Safety-gated microcontroller firmware flash")
        if any(k in lower for k in ["bootstrap plan", "install toolchains", "missing compilers"]):
            return RouteDecision(tier="reflex", action="bootstrap_plan", reason="Windows toolchain bootstrap audit")
        if any(k in lower for k in ["hybrid route", "auto escalate", "smart route"]):
            return RouteDecision(tier="reflex", action="hybrid_route_check", payload={"prompt": cleaned}, reason="Hybrid local/LAN/cloud brain routing check")


        if any(k in lower for k in ["quantum sim", "bell state", "quantum circuit", "run quantum"]):
            return RouteDecision(tier="reflex", action="quantum_sim", reason="Offline quantum circuit simulator")
        m_math = re.match(r"^(?:verify math|solve math|calculate)\s+(.+)$", cleaned, flags=re.IGNORECASE)
        if m_math:
            return RouteDecision(tier="reflex", action="symbolic_math", payload={"expr": m_math.group(1).strip()}, reason="Neuro-symbolic deterministic math verifier")
        if any(k in lower for k in ["bci status", "eeg focus", "biosignal", "hrv check"]):
            return RouteDecision(tier="reflex", action="biosignal_check", reason="Offline BCI/HRV bio-signal check")
        m_goal = re.match(r"^(?:create goal|goal dag|long term goal)\s+(.+)$", cleaned, flags=re.IGNORECASE)
        if m_goal:
            return RouteDecision(tier="reflex", action="create_goal_dag", payload={"title": m_goal.group(1).strip()}, reason="Persistent Goal DAG planner")


        m_ref = re.match(r"^(?:deep think|reflexion|tree of thoughts)\s+(.+)$", cleaned, flags=re.IGNORECASE)
        if m_ref:
            return RouteDecision(tier="reflex", action="reflexion_solve", payload={"problem": m_ref.group(1).strip()}, reason="Test-time compute Reflexion engine")
        m_chem = re.match(r"^(?:molar mass|analyze compound|chemistry)\s+([A-Za-z0-9()]+)$", cleaned, flags=re.IGNORECASE)
        if m_chem:
            return RouteDecision(tier="reflex", action="analyze_compound", payload={"formula": m_chem.group(1).strip()}, reason="Offline chemistry molar mass analyzer")
        if any(k in lower for k in ["recommend materials", "robotics materials", "battery materials"]):
            cat = "battery" if "battery" in lower else "structural"
            return RouteDecision(tier="reflex", action="recommend_materials", payload={"category": cat}, reason="Materials engineering selector")
        if any(k in lower for k in ["verify audit", "audit ledger", "check ledger", "merkle proof"]):
            return RouteDecision(tier="reflex", action="verify_audit_ledger", reason="Cryptographic SHA-256 audit ledger verification")
        if any(k in lower for k in ["mesh status", "agent mesh", "peer hubs"]):
            return RouteDecision(tier="reflex", action="mesh_status", reason="Encrypted P2P agent mesh status")


        m_cin = re.match(r"^(?:create|make|direct|generate)\s+(?:a\s+)?(?:(\d{1,2})\s*(?:min|mins|minute|minutes)\s+)?(?:3d\s+)?(?:cinematic\s+|cinema\s+|long\s+)?(?:video|movie|film|documentary)\s+(?:about|on|for)\s+(.+)$", cleaned, flags=re.IGNORECASE)
        if m_cin:
            mins = int(m_cin.group(1)) if m_cin.group(1) else 20
            return RouteDecision(tier="reflex", action="cinema_3d_video", payload={"minutes": mins, "topic": m_cin.group(2).strip()}, reason="Long-form 3D Cinematic Universe Director")


        if any(k in lower for k in ["simulate nanotube", "nanotech sim", "graphene sim", "swcnt"]):
            return RouteDecision(tier="reflex", action="nanotech_sim", reason="Offline SWCNT/graphene nanoscale simulator")
        if any(k in lower for k in ["spiking neural", "neuromorphic sim", "lif network"]):
            return RouteDecision(tier="reflex", action="spiking_neural_sim", reason="Offline LIF neuromorphic simulator")


        if any(k in lower for k in ["self heal", "self-heal", "run diagnostics", "heal yourself", "system diagnostics"]):
            return RouteDecision(tier="reflex", action="self_heal", reason="Self-Healing Watchdog diagnostics & repair")
        if any(k in lower for k in ["sleep cycle", "consolidate memory", "optimize memory", "prune memory"]):
            return RouteDecision(tier="reflex", action="sleep_consolidate", reason="Sleep-Cycle Memory Consolidation")


        if any(k in lower for k in ["generate soundtrack", "compose music", "spatial audio", "cinema music"]):
            mood = "epic_orchestral" if "epic" in lower else ("calm_ambient" if "calm" in lower else ("tactical_pulse" if "tactical" in lower else "cyber_sci_fi"))
            return RouteDecision(tier="reflex", action="generate_soundtrack", payload={"mood": mood, "duration_sec": 8}, reason="Offline 3D spatial soundtrack synth")
        m_og = re.match(r"^(?:offgrid send|lora send|mesh send)\s+(.+)$", cleaned, flags=re.IGNORECASE)
        if m_og:
            return RouteDecision(tier="reflex", action="offgrid_send", payload={"message": m_og.group(1).strip()}, reason="Zero-internet off-grid mesh packet")
        if any(k in lower for k in ["biometric status", "voiceprint status", "face id status"]):
            return RouteDecision(tier="reflex", action="biometric_status", reason="Owner biometric lock status")

        if any(k in lower for k in ["system status", "health check", "cpu", "ram", "battery"]):
            return RouteDecision(tier="reflex", action="system_status", reason="Telemetry")

        tier = "local" if current_brain.startswith("ollama") else "cloud"
        return RouteDecision(tier=tier, action="llm_chat", target_brain=current_brain, reason=f"Routed to {current_brain}")
