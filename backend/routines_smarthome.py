"""Routines, Task Scheduling & Home Assistant Smart-Home Integration."""

import json
from pathlib import Path
from typing import Any, Dict, List
import httpx

from backend.config import settings


DEFAULT_ROUTINES = [
    {
        "name": "morning briefing",
        "steps": [
            "system status",
            "check weather",
            "turn on bedroom lights",
        ],
    },
    {
        "name": "night mode",
        "steps": [
            "turn off bedroom lights",
            "do not disturb on",
            "close background apps",
        ],
    },
]


class SmartHomeAndRoutines:
    def __init__(self, routines_file: Path):
        self.routines_file = routines_file
        if not self.routines_file.exists():
            self.routines_file.write_text(json.dumps(DEFAULT_ROUTINES, indent=2), encoding="utf-8")

    def list_routines(self) -> List[Dict[str, Any]]:
        try:
            return json.loads(self.routines_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return DEFAULT_ROUTINES

    def find_routine(self, name: str) -> Dict[str, Any] | None:
        target = name.strip().lower()
        for r in self.list_routines():
            if r["name"].lower() == target:
                return r
        return None

    async def control_home_assistant(self, target: str, state: str) -> Dict[str, Any]:
        service = "turn_on" if state == "on" else "turn_off"
        entity_guess = f"light.{target.lower().replace(' ', '_')}"
        if not settings.HOME_ASSISTANT_URL or not settings.HOME_ASSISTANT_TOKEN:
            return {
                "status": "simulated",
                "message": f"Home Assistant not configured in .env yet. Ready to call {service} on {entity_guess}.",
            }
        url = f"{settings.HOME_ASSISTANT_URL}/api/services/homeassistant/{service}"
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                url,
                headers={"Authorization": f"Bearer {settings.HOME_ASSISTANT_TOKEN}", "Content-Type": "application/json"},
                json={"entity_id": entity_guess},
            )
            resp.raise_for_status()
            return {"status": "ok", "message": f"Home Assistant executed {service} for {target}."}
