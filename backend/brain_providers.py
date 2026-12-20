"""VESPER OS v20 Omni-Model Brain Engine (Live Settings -> APIs Vault aware)."""

import os
from typing import Dict, List, Optional
import httpx
from backend.config import settings

OPENROUTER_SHORTCUTS: Dict[str, str] = {
    "grok": "x-ai/grok-3",
    "deepseek": "deepseek/deepseek-r1",
    "perplexity": "perplexity/sonar-pro",
    "mistral": "mistralai/mistral-large",
    "llama_cloud": "meta-llama/llama-3.3-70b-instruct",
    "openrouter": os.getenv("OPENROUTER_DEFAULT_MODEL", "openrouter/free"),
}


def build_system_prompt(language: str, humor: int, vault_hits: List[Dict], memories: List[Dict], vector_hits: List[Dict] | None = None) -> str:
    tone = (
        "Crisp, calm Vesper butler tone."
        if humor < 40
        else "Witty and dryly sarcastic like Iron Man's JARVIS / TARS."
        if humor < 75
        else "Roast Mode: playfully blunt and hilarious while still being genuinely helpful."
    )
    mem_block = "\n".join(f"- {m.get('fact') or m.get('content')}" for m in (memories[-6:] + (vector_hits or []))) or "- None yet."
    vault_block = "\n\n".join(f"[{h['title']} ({h['path']})]\n{h['content']}" for h in vault_hits) or "No matching local notes."
    return (
        f"You are VESPER OS v20, an omni-model offline-first autonomous AI for Android and Windows.\n"
        f"Respond in {language}. Keep spoken replies concise (2-4 sentences).\n"
        f"Personality ({humor}% humor): {tone}\n\n"
        f"Long-Term Vector & Episodic Memories:\n{mem_block}\n\nSecond Brain Notes:\n{vault_block}"
    )


class BrainEngine:
    def _candidate_chain(self, requested: str) -> List[str]:
        chain: List[str] = [requested]
        for fallback, has_key in (
            ("gemini", bool(settings.GEMINI_API_KEY)),
            ("groq", bool(settings.GROQ_API_KEY)),
            ("openrouter", bool(settings.OPENROUTER_API_KEY or settings.LITELLM_BASE_URL)),
            ("openai", bool(settings.OPENAI_API_KEY)),
            ("claude", bool(settings.ANTHROPIC_API_KEY)),
        ):
            if has_key and fallback not in chain:
                chain.append(fallback)
        return chain

    async def _call_single(
        self,
        brain: str,
        user_message: str,
        system_prompt: str,
        history: List[Dict],
        image_base64: Optional[str] = None,
    ) -> Dict[str, str]:
        if brain in ("ollama_local", "ollama_uncensored"):
            model = (
                os.getenv("OLLAMA_VISION_MODEL", "llama3.2-vision")
                if image_base64
                else settings.OLLAMA_UNCENSORED_MODEL
                if brain == "ollama_uncensored"
                else settings.OLLAMA_LOCAL_MODEL
            )
            messages = [{"role": "system", "content": system_prompt}] + history[-8:]
            umsg: Dict = {"role": "user", "content": user_message}
            if image_base64:
                umsg["images"] = [image_base64]
            messages.append(umsg)
            async with httpx.AsyncClient(timeout=90.0) as client:
                r = await client.post(f"{settings.OLLAMA_BASE_URL}/api/chat", json={"model": model, "messages": messages, "stream": False})
                r.raise_for_status()
                return {"reply": r.json()["message"]["content"], "provider": f"ollama:{model}", "status": "ok"}

        if brain == "groq" and settings.GROQ_API_KEY:
            async with httpx.AsyncClient(timeout=90.0) as client:
                r = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}", "Content-Type": "application/json"},
                    json={"model": settings.GROQ_MODEL, "messages": [{"role": "system", "content": system_prompt}] + history[-8:] + [{"role": "user", "content": user_message}]},
                )
                r.raise_for_status()
                return {"reply": r.json()["choices"][0]["message"]["content"], "provider": f"groq:{settings.GROQ_MODEL}", "status": "ok"}

        if brain in OPENROUTER_SHORTCUTS or brain.startswith("openrouter:"):
            or_key = settings.OPENROUTER_API_KEY
            litellm_url = settings.LITELLM_BASE_URL
            base_url = litellm_url or settings.OPENROUTER_BASE_URL
            model_id = (
                brain.split(":", 1)[1]
                if brain.startswith("openrouter:")
                else (settings.OPENROUTER_DEFAULT_MODEL if brain == "openrouter" else OPENROUTER_SHORTCUTS[brain])
            )
            if not or_key and not litellm_url:
                raise RuntimeError("No OpenRouter key saved in Settings -> APIs.")
            headers = {"Content-Type": "application/json"}
            if or_key:
                headers["Authorization"] = f"Bearer {or_key}"
            async with httpx.AsyncClient(timeout=90.0) as client:
                r = await client.post(
                    f"{base_url}/chat/completions",
                    headers=headers,
                    json={"model": model_id, "messages": [{"role": "system", "content": system_prompt}] + history[-8:] + [{"role": "user", "content": user_message}]},
                )
                r.raise_for_status()
                return {"reply": r.json()["choices"][0]["message"]["content"], "provider": f"gateway:{model_id}", "status": "ok"}

        if brain == "claude" and settings.ANTHROPIC_API_KEY:
            async with httpx.AsyncClient(timeout=90.0) as client:
                r = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={"x-api-key": settings.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                    json={"model": settings.ANTHROPIC_MODEL, "max_tokens": 1024, "system": system_prompt, "messages": history[-8:] + [{"role": "user", "content": user_message}]},
                )
                r.raise_for_status()
                text = "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text")
                return {"reply": text, "provider": f"claude:{settings.ANTHROPIC_MODEL}", "status": "ok"}

        if brain == "openai" and settings.OPENAI_API_KEY:
            async with httpx.AsyncClient(timeout=90.0) as client:
                r = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}", "Content-Type": "application/json"},
                    json={"model": settings.OPENAI_MODEL, "messages": [{"role": "system", "content": system_prompt}] + history[-8:] + [{"role": "user", "content": user_message}]},
                )
                r.raise_for_status()
                return {"reply": r.json()["choices"][0]["message"]["content"], "provider": f"openai:{settings.OPENAI_MODEL}", "status": "ok"}

        if brain == "gemini" and settings.GEMINI_API_KEY:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
            contents = []
            for h in history[-8:]:
                role = "model" if h.get("role") == "assistant" else "user"
                contents.append({"role": role, "parts": [{"text": str(h.get("content", ""))}]})
            contents.append({"role": "user", "parts": [{"text": user_message}]})
            payload = {"systemInstruction": {"parts": [{"text": system_prompt}]}, "contents": contents}
            async with httpx.AsyncClient(timeout=90.0) as client:
                r = await client.post(url, json=payload)
                r.raise_for_status()
                return {"reply": r.json()["candidates"][0]["content"]["parts"][0]["text"], "provider": f"gemini:{settings.GEMINI_MODEL}", "status": "ok"}

        raise RuntimeError(f"Provider '{brain}' is not configured.")

    async def generate(
        self,
        brain: str,
        user_message: str,
        system_prompt: str,
        history: List[Dict],
        image_base64: Optional[str] = None,
        vault_hits: Optional[List[Dict]] = None,
    ) -> Dict[str, str]:
        last_err = None
        for candidate in self._candidate_chain(brain):
            try:
                return await self._call_single(candidate, user_message, system_prompt, history, image_base64)
            except Exception as exc:
                last_err = exc
                continue
        if vault_hits:
            top = vault_hits[0]
            return {"reply": f"[Offline Vault Mode] From '{top['title']}': {top['excerpt']}", "provider": "offline_vault_rag", "status": "offline_fallback"}
        hint = f" ({str(last_err)[:100]})" if last_err else ""
        return {
            "reply": f"[Offline Mode] No active AI brain responded{hint}. Open Settings → APIs and paste a Gemini, Groq, or OpenRouter key to go live.",
            "provider": "offline_core",
            "status": "offline_fallback",
        }
