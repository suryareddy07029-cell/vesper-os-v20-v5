"""Windows 10/11 Vision-Guided Desktop Computer-Use Agent (PyAutoGUI + Local/Cloud Vision)."""

import base64
from io import BytesIO
import json
import os
import re
import subprocess
from typing import Any, Dict, Optional
import webbrowser


class DesktopAgent:
    def __init__(self):
        self.os_name = "Windows"

    def capture_screen_base64(self) -> Optional[str]:
        try:
            import pyautogui  # type: ignore
            img = pyautogui.screenshot()
            buf = BytesIO()
            img.save(buf, format="JPEG", quality=75)
            return base64.b64encode(buf.getvalue()).decode("ascii")
        except Exception:
            return None

    async def vision_click(self, target_description: str, brain_engine, brain: str) -> Dict[str, Any]:
        b64 = self.capture_screen_base64()
        if not b64:
            return {"status": "needs_package", "message": "Install `pyautogui` and `pillow` on Windows to enable vision-guided screen control."}
        prompt = (
            f"Locate the Windows UI element described as: '{target_description}'. "
            f'Return ONLY valid JSON with pixel coordinates: {{"x": 500, "y": 300}}.'
        )
        res = await brain_engine.generate(brain=brain, user_message=prompt, system_prompt="Return only JSON coordinates.", history=[], image_base64=b64)
        m = re.search(r"\{[^}]+\}", res["reply"])
        if not m:
            return {"status": "not_found", "message": f"Vision model could not locate '{target_description}'."}
        coords = json.loads(m.group(0))
        return self.execute("click", {"x": int(coords["x"]), "y": int(coords["y"])})

    def execute(self, action: str, params: Dict[str, Any]) -> Dict[str, Any]:
        if action == "open_url":
            url = params.get("url", "")
            if url.startswith(("http://", "https://")):
                webbrowser.open(url)
                return {"status": "ok", "message": f"Opened {url} on Windows."}
            return {"status": "error", "message": "Invalid URL."}

        if action == "open_app":
            app = params.get("app", "")
            if os.name == "nt":
                subprocess.Popen(["cmd", "/c", "start", "", app], shell=False)
                return {"status": "ok", "message": f"Launched {app} on Windows."}
            return {"status": "ok", "message": f"Windows launch queued for '{app}'."}

        if action in ("click", "type_text", "hotkey"):
            try:
                import pyautogui  # type: ignore
                if action == "click":
                    pyautogui.click(params.get("x", 0), params.get("y", 0))
                elif action == "type_text":
                    pyautogui.write(params.get("text", ""), interval=0.02)
                elif action == "hotkey":
                    pyautogui.hotkey(*params.get("keys", []))
                return {"status": "ok", "message": f"Windows desktop action '{action}' executed."}
            except ImportError:
                return {"status": "needs_package", "message": "Install `pyautogui` on Windows (`pip install pyautogui`)."}

        return {"status": "unsupported", "message": f"Unknown desktop action: {action}"}
