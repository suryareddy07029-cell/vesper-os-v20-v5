"""Zero-Config LAN Auto-Discovery (mDNS _vesper._tcp) & Pairing Payload Generator."""

import json
import socket
from typing import Any, Dict, Optional

from backend.config import settings


def get_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class PairingManager:
    def __init__(self):
        self._zeroconf = None
        self._info = None

    def start_mdns_broadcast(self) -> bool:
        """Broadcast _vesper._tcp.local. on LAN so Android NsdManager discovers Windows automatically."""
        try:
            from zeroconf import ServiceInfo, Zeroconf  # type: ignore
            ip = get_lan_ip()
            self._zeroconf = Zeroconf()
            self._info = ServiceInfo(
                "_vesper._tcp.local.",
                "VESPER-Windows-Hub._vesper._tcp.local.",
                addresses=[socket.inet_aton(ip)],
                port=settings.PORT,
                properties={"version": "7.0", "platform": "windows"},
            )
            self._zeroconf.register_service(self._info)
            return True
        except Exception:
            return False

    def stop_mdns_broadcast(self) -> None:
        if self._zeroconf and self._info:
            try:
                self._zeroconf.unregister_service(self._info)
                self._zeroconf.close()
            except Exception:
                pass

    def get_pairing_payload(self) -> Dict[str, Any]:
        ip = get_lan_ip()
        http_url = f"http://{ip}:{settings.PORT}"
        ws_url = f"ws://{ip}:{settings.PORT}/ws"
        payload = {"app": "VESPER_OS", "http_url": http_url, "ws_url": ws_url, "pin_required": bool(settings.PAIRING_PIN)}
        return {**payload, "qr_json": json.dumps(payload)}
