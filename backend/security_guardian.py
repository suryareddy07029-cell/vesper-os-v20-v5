"""VESPER OS v10 — Personal Security & Privacy Guardian (Offline Scam Shield + Windows Anomaly Audit)."""

from __future__ import annotations

import platform
import re
from datetime import datetime, timezone
from typing import Any, Dict, List


class SecurityGuardian:
    """Offline phishing/OTP/UPI/crypto scam analyzer and Windows process/network anomaly auditor."""

    SCAM_PATTERNS = [
        (r"\b(otp|one[- ]time password|verification code)\b.*\b(share|send|tell|enter|verify)\b", 40, "Requests sensitive OTP or verification code"),
        (r"\b(kyc|account suspended|blocked|immediately|urgent|24 hours|click below)\b", 25, "High-urgency account suspension / KYC lure"),
        (r"(bit\.ly|tinyurl\.com|t\.co|rb\.gy|shorturl\.at)", 25, "Obfuscated shortened URL"),
        (r"https?://\d{1,3}(?:\.\d{1,3}){3}", 35, "Direct raw IP link (common phishing indicator)"),
        (r"\b(lottery|won \$|prize|claim now|free crypto|double your|airdrop)\b", 30, "Too-good-to-be-true prize or crypto lure"),
        (r"\b(upi pin|cvv|card number|seed phrase|recovery phrase|password)\b", 45, "Requests financial PIN, CVV, or wallet seed phrase"),
    ]

    def analyze_message(self, text: str, sender: str = "unknown") -> Dict[str, Any]:
        score = 0
        flags: List[str] = []
        low = text.lower()
        for pattern, weight, reason in self.SCAM_PATTERNS:
            if re.search(pattern, low, flags=re.IGNORECASE):
                score += weight
                flags.append(reason)
        score = min(100, score)
        level = "HIGH_RISK" if score >= 50 else ("CAUTION" if score >= 25 else "SAFE")
        return {
            "sender": sender,
            "risk_score": score,
            "threat_level": level,
            "flags": flags,
            "recommendation": (
                "Do NOT click links or share OTP/PINs. Block sender." if level == "HIGH_RISK"
                else ("Verify sender independently before acting." if level == "CAUTION" else "No obvious scam indicators detected.")
            ),
            "scanned_at": datetime.now(timezone.utc).isoformat(),
        }

    def audit_system(self) -> Dict[str, Any]:
        """Audits running processes and network connections cleanly without modifying OS files."""
        suspicious_procs: List[Dict[str, Any]] = []
        open_ports: List[int] = []
        proc_count = 0
        engine_used = "stdlib_basic"
        try:
            import psutil  # type: ignore

            engine_used = "psutil"
            for p in psutil.process_iter(["pid", "name", "exe"]):
                proc_count += 1
                exe = str(p.info.get("exe") or "").lower()
                if any(bad in exe for bad in ("\\temp\\", "/tmp/", "\\appdata\\local\\temp\\")):
                    suspicious_procs.append({"pid": p.info.get("pid"), "name": p.info.get("name"), "exe": exe})
            try:
                for c in psutil.net_connections(kind="inet"):
                    if c.status == "LISTEN" and c.laddr:
                        open_ports.append(c.laddr.port)
            except Exception:
                pass
        except ImportError:
            pass

        return {
            "os": f"{platform.system()} {platform.release()}",
            "engine": engine_used,
            "process_count": proc_count,
            "suspicious_temp_processes": suspicious_procs[:10],
            "listening_ports": sorted(set(open_ports))[:20],
            "status": "ALERT" if suspicious_procs else "CLEAN",
            "audited_at": datetime.now(timezone.utc).isoformat(),
        }
