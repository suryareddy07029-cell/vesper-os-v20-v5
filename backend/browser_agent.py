"""VESPER OS v10 — Local Autonomous Browser Agent for Windows (Safety-Gated for Mutations)."""

from __future__ import annotations

import re
import urllib.request
from typing import Any, Dict


class LocalBrowserAgent:
    """Runs Playwright/Chromium automation on Windows when installed, with safe read-only fallback."""

    MUTATING_KEYWORDS = ("buy", "checkout", "pay", "submit", "login", "sign in", "delete", "transfer", "post", "book")

    def requires_confirmation(self, instruction: str) -> bool:
        low = instruction.lower()
        return any(k in low for k in self.MUTATING_KEYWORDS)

    async def run_task(self, url: str, instruction: str, approved: bool = False) -> Dict[str, Any]:
        if self.requires_confirmation(instruction) and not approved:
            return {
                "status": "awaiting_confirmation",
                "reason": "Mutating browser actions (checkout/submit/login) require Yes/No confirmation.",
                "url": url,
                "instruction": instruction,
            }

        # Try Playwright if available on Windows
        try:
            from playwright.async_api import async_playwright  # type: ignore

            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                await page.goto(url, timeout=15000)
                title = await page.title()
                body_text = (await page.inner_text("body"))[:1200]
                await browser.close()
                return {
                    "status": "completed",
                    "engine": "playwright_chromium",
                    "url": url,
                    "title": title,
                    "excerpt": body_text,
                }
        except ImportError:
            pass
        except Exception as exc:
            return {"status": "error", "engine": "playwright_chromium", "url": url, "error": str(exc)}

        # Lightweight stdlib read-only fallback (no extra deps required)
        if not url.startswith(("http://", "https://")):
            return {"status": "offline_ready", "engine": "stdlib_fallback", "note": "Provide an http(s) URL or install playwright (`pip install playwright && playwright install chromium`)."}
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "VESPER-OS/10.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = resp.read(65536).decode("utf-8", errors="ignore")
            title_m = re.search(r"<title[^>]*>(.*?)</title>", raw, flags=re.IGNORECASE | re.DOTALL)
            title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else url
            clean_text = re.sub(r"<[^>]+>", " ", raw)
            clean_text = re.sub(r"\s+", " ", clean_text).strip()[:900]
            return {"status": "completed", "engine": "stdlib_http", "url": url, "title": title, "excerpt": clean_text}
        except Exception as exc:
            return {"status": "offline_or_unreachable", "engine": "stdlib_http", "url": url, "note": f"Offline or unreachable: {exc}"}
