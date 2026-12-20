"""Proactive Autonomous Daemon: Monitors system health, routines & alerts in background."""

import asyncio
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Dict, List


class ProactiveDaemon:
    def __init__(self, interval_sec: int, broadcast_fn: Callable[[Dict[str, Any]], Awaitable[None]]):
        self.interval_sec = max(15, interval_sec)
        self.broadcast_fn = broadcast_fn
        self.alerts: List[Dict[str, Any]] = []
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        if not self._task or self._task.done():
            self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()

    async def push_alert(self, title: str, message: str, severity: str = "info") -> Dict[str, Any]:
        alert = {
            "title": title,
            "message": message,
            "severity": severity,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self.alerts.append(alert)
        self.alerts = self.alerts[-30:]
        await self.broadcast_fn({"type": "proactive_alert", "alert": alert})
        return alert

    async def _loop(self) -> None:
        while True:
            try:
                await asyncio.sleep(self.interval_sec)
                try:
                    import psutil
                    cpu = psutil.cpu_percent(interval=0.1)
                    ram = psutil.virtual_memory().percent
                    if cpu > 90 or ram > 90:
                        await self.push_alert("High Resource Usage", f"CPU at {cpu}%, RAM at {ram}%. Want me to close background apps?", "warning")
                except ImportError:
                    pass
            except asyncio.CancelledError:
                break
