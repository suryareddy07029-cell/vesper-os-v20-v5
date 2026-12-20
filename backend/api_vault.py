"""VESPER OS v20 — Local API Key Vault & Live Connectivity Tester.

Stores user-entered API keys in `data/api_keys.json` (gitignored, 0600 perms),
hot-reloads `os.environ` + `backend.config.settings` immediately without restart,
and returns only masked previews over HTTP.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent
VAULT_FILE = (ROOT_DIR / "data" / "api_keys.json").resolve()

API_FOLDERS: List[Dict[str, Any]] = [
    {
        "id": "brains",
        "title": "AI Brains",
        "icon": "🧠",
        "items": [
            {"key": "GEMINI_API_KEY", "label": "Google Gemini API Key", "type": "secret", "placeholder": "AIza...", "get_url": "https://aistudio.google.com/api-keys", "badge": "Free tier"},
            {"key": "GEMINI_MODEL", "label": "Gemini Model", "type": "text", "placeholder": "gemini-2.5-flash", "default": "gemini-2.5-flash"},
            {"key": "GROQ_API_KEY", "label": "Groq API Key", "type": "secret", "placeholder": "gsk_...", "get_url": "https://console.groq.com/keys", "badge": "Free tier · Fast"},
            {"key": "GROQ_MODEL", "label": "Groq Model", "type": "text", "placeholder": "openai/gpt-oss-120b", "default": "openai/gpt-oss-120b"},
            {"key": "OPENROUTER_API_KEY", "label": "OpenRouter API Key", "type": "secret", "placeholder": "sk-or-...", "get_url": "https://openrouter.ai/collections/free-models", "badge": "Free :free models"},
            {"key": "OPENROUTER_DEFAULT_MODEL", "label": "OpenRouter Model", "type": "text", "placeholder": "openrouter/free", "default": "openrouter/free"},
            {"key": "OPENAI_API_KEY", "label": "OpenAI API Key", "type": "secret", "placeholder": "sk-...", "get_url": "https://platform.openai.com/", "badge": "Paid"},
            {"key": "OPENAI_MODEL", "label": "OpenAI Model", "type": "text", "placeholder": "gpt-4o", "default": "gpt-4o"},
            {"key": "ANTHROPIC_API_KEY", "label": "Anthropic Claude API Key", "type": "secret", "placeholder": "sk-ant-...", "get_url": "https://platform.claude.com/docs/en/api/overview", "badge": "Paid"},
            {"key": "ANTHROPIC_MODEL", "label": "Claude Model", "type": "text", "placeholder": "claude-sonnet-4-5", "default": "claude-sonnet-4-5"},
            {"key": "OLLAMA_BASE_URL", "label": "Ollama Local URL", "type": "url", "placeholder": "http://127.0.0.1:11434", "default": "http://127.0.0.1:11434", "get_url": "https://ollama.com/download/windows", "badge": "Offline PC"},
            {"key": "OLLAMA_LOCAL_MODEL", "label": "Ollama Model", "type": "text", "placeholder": "qwen3.5:9b", "default": "qwen3.5:9b"},
            {"key": "LITELLM_BASE_URL", "label": "LiteLLM Proxy URL (Optional)", "type": "url", "placeholder": "http://127.0.0.1:4000", "badge": "Optional"},
        ],
    },
    {
        "id": "voice",
        "title": "Voice & Audio",
        "icon": "🎙️",
        "items": [
            {"key": "ELEVENLABS_API_KEY", "label": "ElevenLabs TTS Key", "type": "secret", "placeholder": "sk_...", "get_url": "https://elevenlabs.io/app/api/api-keys", "badge": "10k credits/mo free"},
            {"key": "DEEPGRAM_API_KEY", "label": "Deepgram STT Key", "type": "secret", "placeholder": "dg_...", "get_url": "https://console.deepgram.com/", "badge": "$200 starter credit"},
        ],
    },
    {
        "id": "search_creative",
        "title": "3D, Search & Creative",
        "icon": "🔍",
        "items": [
            {"key": "TAVILY_API_KEY", "label": "Tavily Web Search Key", "type": "secret", "placeholder": "tvly-...", "get_url": "https://app.tavily.com", "badge": "1,000 credits/mo free"},
            {"key": "TRIPO_API_KEY", "label": "Tripo3D v3 API Key (Pro .GLB)", "type": "secret", "placeholder": "tsk_...", "get_url": "https://platform.tripo3d.ai/api-keys", "badge": "Optional Pro 3D"},
            {"key": "GEMINI_IMAGE_MODEL", "label": "Gemini Realistic Render Model", "type": "text", "placeholder": "gemini-3.1-flash-lite-image", "default": "gemini-3.1-flash-lite-image"},
            {"key": "BRAVE_SEARCH_API_KEY", "label": "Brave Search API Key", "type": "secret", "placeholder": "BSA...", "get_url": "https://brave.com/search/api/", "badge": "Prepaid"},
            {"key": "REPLICATE_API_TOKEN", "label": "Replicate API Token", "type": "secret", "placeholder": "r8_...", "get_url": "https://replicate.com/account/api-tokens", "badge": "Pay-per-run"},
            {"key": "FAL_KEY", "label": "fal.ai API Key", "type": "secret", "placeholder": "fal_...", "get_url": "https://fal.ai/docs/api-reference/inference-api", "badge": "Paid API"},
            {"key": "HF_TOKEN", "label": "Hugging Face Token", "type": "secret", "placeholder": "hf_...", "get_url": "https://huggingface.co/settings/tokens", "badge": "Free downloads"},
            {"key": "AI_VIDEO_API_KEY", "label": "AI Video API Key", "type": "secret", "placeholder": "Optional", "badge": "Optional"},
            {"key": "AI_IMAGE_API_KEY", "label": "AI Image API Key", "type": "secret", "placeholder": "Optional", "badge": "Optional"},
        ],
    },
    {
        "id": "integrations",
        "title": "Home, MCP & Trade",
        "icon": "🏠",
        "items": [
            {"key": "HOME_ASSISTANT_URL", "label": "Home Assistant URL", "type": "url", "placeholder": "http://homeassistant.local:8123", "get_url": "https://contributors.home-assistant.io/core/internals/rest-api/", "badge": "Local free"},
            {"key": "HOME_ASSISTANT_TOKEN", "label": "Home Assistant Token", "type": "secret", "placeholder": "Long-Lived Access Token", "badge": "Local free"},
            {"key": "MCP_SERVER_URL", "label": "MCP Server URL", "type": "url", "placeholder": "http://127.0.0.1:8080/mcp", "badge": "Optional"},
            {"key": "MCP_API_KEY", "label": "MCP API Key", "type": "secret", "placeholder": "Bearer token", "badge": "Optional"},
            {"key": "ALPACA_API_KEY", "label": "Alpaca Paper API Key", "type": "secret", "placeholder": "PK...", "badge": "Paper trading"},
            {"key": "ALPACA_SECRET_KEY", "label": "Alpaca Secret Key", "type": "secret", "placeholder": "Secret key", "badge": "Paper trading"},
            {"key": "ALPACA_BASE_URL", "label": "Alpaca Base URL", "type": "url", "placeholder": "https://paper-api.alpaca.markets", "default": "https://paper-api.alpaca.markets"},
        ],
    },
]

CATALOG_KEYS: Dict[str, Dict[str, Any]] = {
    item["key"]: item for folder in API_FOLDERS for item in folder["items"]
}


def mask_value(val: str) -> str:
    s = (val or "").strip()
    if not s:
        return ""
    if len(s) <= 8:
        return "••••"
    return f"{s[:4]}••••{s[-4:]}"


def _read_store() -> Dict[str, str]:
    if not VAULT_FILE.exists():
        return {}
    try:
        raw = json.loads(VAULT_FILE.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            return {k: str(v).strip() for k, v in raw.items() if k in CATALOG_KEYS and str(v).strip()}
    except Exception:
        pass
    return {}


def _write_store(data: Dict[str, str]) -> None:
    VAULT_FILE.parent.mkdir(parents=True, exist_ok=True)
    clean = {k: str(v).strip() for k, v in data.items() if k in CATALOG_KEYS and str(v).strip()}
    VAULT_FILE.write_text(json.dumps(clean, indent=2), encoding="utf-8")
    try:
        os.chmod(VAULT_FILE, 0o600)
    except OSError:
        pass


def load_into_runtime() -> Dict[str, str]:
    stored = _read_store()
    for k, v in stored.items():
        os.environ[k] = v
    from backend.config import settings
    settings.reload_from_env()
    return stored


def save_keys(updates: Dict[str, Any], clear_keys: Optional[List[str]] = None) -> Dict[str, Any]:
    store = _read_store()
    for k in (clear_keys or []):
        if k in CATALOG_KEYS:
            store.pop(k, None)
            os.environ.pop(k, None)

    for k, v in (updates or {}).items():
        if k not in CATALOG_KEYS or v is None:
            continue
        val = str(v).strip()
        if not val:
            continue
        store[k] = val
        os.environ[k] = val

    _write_store(store)
    from backend.config import settings
    settings.reload_from_env()
    return get_status_payload()


def delete_key(key_name: str) -> Dict[str, Any]:
    if key_name not in CATALOG_KEYS:
        raise ValueError(f"Unknown key: {key_name}")
    store = _read_store()
    store.pop(key_name, None)
    os.environ.pop(key_name, None)
    _write_store(store)
    from backend.config import settings
    settings.reload_from_env()
    return get_status_payload()


def get_configured_providers() -> List[str]:
    providers = []
    checks = [
        ("gemini", "GEMINI_API_KEY"),
        ("groq", "GROQ_API_KEY"),
        ("openrouter", "OPENROUTER_API_KEY"),
        ("openai", "OPENAI_API_KEY"),
        ("claude", "ANTHROPIC_API_KEY"),
        ("tavily", "TAVILY_API_KEY"),
        ("tripo3d", "TRIPO_API_KEY"),
        ("brave_search", "BRAVE_SEARCH_API_KEY"),
        ("elevenlabs", "ELEVENLABS_API_KEY"),
        ("deepgram", "DEEPGRAM_API_KEY"),
        ("home_assistant", "HOME_ASSISTANT_TOKEN"),
        ("alpaca", "ALPACA_API_KEY"),
    ]
    for name, env_key in checks:
        if os.getenv(env_key, "").strip():
            providers.append(name)
    return providers


def get_status_payload() -> Dict[str, Any]:
    stored = _read_store()
    folders_out = []
    configured_count = 0
    secret_total = 0

    for folder in API_FOLDERS:
        items_out = []
        for item in folder["items"]:
            k = item["key"]
            live_val = os.getenv(k, "").strip()
            is_secret = item.get("type") == "secret"
            if is_secret:
                secret_total += 1
            if live_val:
                configured_count += 1 if is_secret else 0
            items_out.append({
                **item,
                "configured": bool(live_val),
                "source": "vault" if k in stored else ("env" if live_val else "none"),
                "preview": mask_value(live_val) if is_secret else (live_val or item.get("default", "")),
            })
        folders_out.append({
            "id": folder["id"],
            "title": folder["title"],
            "icon": folder["icon"],
            "items": items_out,
        })

    return {
        "storage_file": "data/api_keys.json",
        "configured_count": configured_count,
        "total_secret_slots": secret_total,
        "active_providers": get_configured_providers(),
        "folders": folders_out,
    }


def _safe_http_url(url: str) -> str:
    clean = (url or "").strip().rstrip("/")
    if not (clean.startswith("http://") or clean.startswith("https://")):
        raise ValueError("URL must start with http:// or https://")
    return clean


async def test_key(key_name: str, value_override: Optional[str] = None) -> Dict[str, Any]:
    if key_name not in CATALOG_KEYS:
        return {"ok": False, "status": 0, "message": f"Unknown key: {key_name}"}
    val = (value_override or "").strip() or os.getenv(key_name, "").strip()
    if not val:
        return {"ok": False, "status": 0, "message": "No key entered or saved yet."}

    t0 = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            if key_name == "GEMINI_API_KEY":
                r = await client.get(f"https://generativelanguage.googleapis.com/v1beta/models?key={val}")
            elif key_name == "GROQ_API_KEY":
                r = await client.get("https://api.groq.com/openai/v1/models", headers={"Authorization": f"Bearer {val}"})
            elif key_name == "OPENROUTER_API_KEY":
                r = await client.get("https://openrouter.ai/api/v1/auth/key", headers={"Authorization": f"Bearer {val}"})
            elif key_name == "OPENAI_API_KEY":
                r = await client.get("https://api.openai.com/v1/models", headers={"Authorization": f"Bearer {val}"})
            elif key_name == "ANTHROPIC_API_KEY":
                r = await client.get(
                    "https://api.anthropic.com/v1/models",
                    headers={"x-api-key": val, "anthropic-version": "2023-06-01"},
                )
            elif key_name == "TAVILY_API_KEY":
                r = await client.post("https://api.tavily.com/search", json={"api_key": val, "query": "ping", "max_results": 1})
            elif key_name == "TRIPO_API_KEY":
                r = await client.get("https://openapi.tripo3d.ai/v3/user/balance", headers={"Authorization": f"Bearer {val}"})
            elif key_name == "BRAVE_SEARCH_API_KEY":
                r = await client.get(
                    "https://api.search.brave.com/res/v1/web/search?q=ping&count=1",
                    headers={"X-Subscription-Token": val},
                )
            elif key_name == "ELEVENLABS_API_KEY":
                r = await client.get("https://api.elevenlabs.io/v1/user", headers={"xi-api-key": val})
            elif key_name == "DEEPGRAM_API_KEY":
                r = await client.get("https://api.deepgram.com/v1/projects", headers={"Authorization": f"Token {val}"})
            elif key_name == "HF_TOKEN":
                r = await client.get("https://huggingface.co/api/whoami-v2", headers={"Authorization": f"Bearer {val}"})
            elif key_name == "REPLICATE_API_TOKEN":
                r = await client.get("https://api.replicate.com/v1/account", headers={"Authorization": f"Bearer {val}"})
            elif key_name == "OLLAMA_BASE_URL":
                r = await client.get(f"{_safe_http_url(val)}/api/tags")
            elif key_name in ("HOME_ASSISTANT_URL", "HOME_ASSISTANT_TOKEN"):
                ha_url = _safe_http_url(val if key_name == "HOME_ASSISTANT_URL" else os.getenv("HOME_ASSISTANT_URL", ""))
                ha_tok = val if key_name == "HOME_ASSISTANT_TOKEN" else os.getenv("HOME_ASSISTANT_TOKEN", "")
                r = await client.get(f"{ha_url}/api/", headers={"Authorization": f"Bearer {ha_tok}"})
            elif key_name in ("ALPACA_API_KEY", "ALPACA_SECRET_KEY"):
                base = _safe_http_url(os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets"))
                ak = val if key_name == "ALPACA_API_KEY" else os.getenv("ALPACA_API_KEY", "")
                sk = val if key_name == "ALPACA_SECRET_KEY" else os.getenv("ALPACA_SECRET_KEY", "")
                r = await client.get(f"{base}/v2/account", headers={"APCA-API-KEY-ID": ak, "APCA-API-SECRET-KEY": sk})
            else:
                return {"ok": True, "status": 200, "latency_ms": 0, "message": "Saved (no live ping endpoint configured for this field)."}

        ms = int((time.perf_counter() - t0) * 1000)
        if 200 <= r.status_code < 300:
            return {"ok": True, "status": r.status_code, "latency_ms": ms, "message": f"Connected · {ms} ms"}
        return {"ok": False, "status": r.status_code, "latency_ms": ms, "message": f"HTTP {r.status_code}: {r.text[:180]}"}
    except Exception as exc:
        return {"ok": False, "status": 0, "latency_ms": int((time.perf_counter() - t0) * 1000), "message": str(exc)[:180]}


async def tavily_search(query: str, max_results: int = 4) -> str:
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key:
        return ""
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(
                "https://api.tavily.com/search",
                json={"api_key": key, "query": query, "max_results": max_results, "include_answer": True},
            )
            r.raise_for_status()
            data = r.json()
            lines = []
            if data.get("answer"):
                lines.append(f"Summary: {data['answer']}")
            for item in data.get("results", [])[:max_results]:
                lines.append(f"- {item.get('title')}: {item.get('content', '')[:220]} ({item.get('url')})")
            return "\n".join(lines)
    except Exception:
        return ""
