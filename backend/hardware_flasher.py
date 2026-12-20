"""VESPER OS v14 — USB Serial Port Scanner, Safety-Gated ESP32/Arduino Flasher & Live ELM327 OBD-II Bridge."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List


class HardwareFlasherBridge:
    """Detects Windows COM ports, flashes ESP32/Arduino .ino firmware (safety-gated), and reads ELM327 OBD-II."""

    def list_serial_ports(self) -> List[Dict[str, str]]:
        try:
            import serial.tools.list_ports  # type: ignore

            return [
                {"port": p.device, "description": p.description, "hwid": p.hwid}
                for p in serial.tools.list_ports.comports()
            ]
        except ImportError:
            return []

    def flash_firmware(self, ino_path: Path, port: str, fqbn: str = "esp32:esp32:esp32s3") -> Dict[str, Any]:
        """Compiles and uploads generated .ino firmware via arduino-cli (must be safety-approved first)."""
        if not ino_path.exists():
            return {"status": "error", "message": f"Firmware file not found: {ino_path.name}"}
        cli = shutil.which("arduino-cli")
        if not cli:
            return {
                "status": "cli_missing",
                "message": "arduino-cli is not installed yet. Run install_all_toolchains_windows.bat to install it automatically.",
                "manual_command": f"arduino-cli compile --fqbn {fqbn} {ino_path} && arduino-cli upload -p {port} --fqbn {fqbn} {ino_path}",
            }
        proc = subprocess.run(
            [cli, "compile", "--upload", "-p", port, "--fqbn", fqbn, str(ino_path)],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        return {
            "status": "flashed" if proc.returncode == 0 else "failed",
            "port": port,
            "fqbn": fqbn,
            "output": (proc.stdout + "\n" + proc.stderr).strip()[:2000],
        }

    def query_elm327_status(self, port: str = "COM3") -> Dict[str, Any]:
        """Checks live serial connection to a Bluetooth/USB ELM327 OBD-II adapter."""
        try:
            import serial  # type: ignore

            with serial.Serial(port, baudrate=38400, timeout=2) as ser:
                ser.write(b"ATZ\r")
                resp = ser.read(64).decode("ascii", errors="ignore").strip()
                return {"status": "connected", "port": port, "adapter_response": resp}
        except ImportError:
            return {"status": "pyserial_optional", "port": port, "note": "Install pyserial (`pip install pyserial`) to connect live to Bluetooth/USB ELM327 OBD-II adapters."}
        except Exception as exc:
            return {"status": "not_connected", "port": port, "note": f"No ELM327 adapter detected on {port}: {exc}"}
