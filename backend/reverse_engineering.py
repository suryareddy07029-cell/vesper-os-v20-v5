"""VESPER OS v12 — Offline Defensive Static Reverse-Engineering & Binary/APK Analysis Lab."""

from __future__ import annotations

import hashlib
import math
import re
import shutil
import struct
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List


class ReverseEngineeringLab:
    """
    Offline static analyzer for Windows PE (.exe/.dll), ELF (.so/.elf), firmware (.bin),
    and Android (.apk) files — built for security auditing, malware triage, and interoperability.
    """

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = workspace_root.resolve()

    @staticmethod
    def shannon_entropy(data: bytes) -> float:
        if not data:
            return 0.0
        counts = Counter(data)
        total = len(data)
        return round(-sum((c / total) * math.log2(c / total) for c in counts.values()), 3)

    @staticmethod
    def extract_strings(data: bytes, min_len: int = 5, limit: int = 40) -> Dict[str, List[str]]:
        ascii_hits = [m.decode("ascii", errors="ignore") for m in re.findall(rb"[ -~]{" + str(min_len).encode() + rb",}", data)]
        urls = sorted(set(s for s in ascii_hits if "http://" in s or "https://" in s))[:20]
        ips = sorted(set(re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", " ".join(ascii_hits))))[:20]
        return {"sample_strings": ascii_hits[:limit], "urls": urls, "ips": ips, "total_strings": len(ascii_hits)}

    def _parse_pe(self, data: bytes) -> Dict[str, Any]:
        if len(data) < 64 or data[:2] != b"MZ":
            return {}
        e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
        if e_lfanew + 24 > len(data) or data[e_lfanew:e_lfanew + 4] != b"PE\x00\x00":
            return {"format": "DOS/MZ (non-PE)"}
        machine, num_sections = struct.unpack_from("<HH", data, e_lfanew + 4)
        opt_size = struct.unpack_from("<H", data, e_lfanew + 20)[0]
        arch_map = {0x014C: "x86 (32-bit)", 0x8664: "x64 (AMD64)", 0xAA64: "ARM64"}
        sec_offset = e_lfanew + 24 + opt_size
        sections: List[Dict[str, Any]] = []
        for i in range(min(num_sections, 32)):
            off = sec_offset + i * 40
            if off + 40 > len(data):
                break
            name = data[off:off + 8].rstrip(b"\x00").decode("ascii", errors="ignore")
            vsize, vaddr, raw_size, raw_ptr = struct.unpack_from("<IIII", data, off + 8)
            sec_bytes = data[raw_ptr:raw_ptr + raw_size] if raw_ptr + raw_size <= len(data) else b""
            ent = self.shannon_entropy(sec_bytes)
            sections.append({"name": name, "virtual_size": vsize, "raw_size": raw_size, "entropy": ent, "packed_suspect": ent >= 7.2})
        return {
            "format": "Windows PE",
            "architecture": arch_map.get(machine, hex(machine)),
            "section_count": num_sections,
            "sections": sections,
        }

    def _parse_elf(self, data: bytes) -> Dict[str, Any]:
        if len(data) < 20 or data[:4] != b"\x7fELF":
            return {}
        ei_class = "64-bit" if data[4] == 2 else "32-bit"
        endian = "Little-Endian" if data[5] == 1 else "Big-Endian"
        e_machine = struct.unpack_from("<H" if data[5] == 1 else ">H", data, 18)[0]
        mach_map = {3: "x86", 40: "ARM", 62: "x86-64", 183: "AArch64 (ARM64)", 243: "RISC-V"}
        return {"format": "ELF Binary / Shared Library", "bits": ei_class, "endianness": endian, "architecture": mach_map.get(e_machine, str(e_machine))}

    def _parse_apk(self, path: Path) -> Dict[str, Any]:
        if not zipfile.is_zipfile(path):
            return {}
        with zipfile.ZipFile(path, "r") as zf:
            names = zf.namelist()
        dex_files = [n for n in names if n.endswith(".dex")]
        native_libs = [n for n in names if n.startswith("lib/") and n.endswith(".so")]
        has_manifest = "AndroidManifest.xml" in names
        return {
            "format": "Android APK Package",
            "total_entries": len(names),
            "has_manifest": has_manifest,
            "dex_files": dex_files,
            "native_libraries": native_libs[:30],
        }

    def analyze_file(self, rel_or_abs_path: str) -> Dict[str, Any]:
        candidate = Path(rel_or_abs_path)
        if not candidate.is_absolute():
            candidate = (self.workspace_root / candidate).resolve()
        else:
            candidate = candidate.resolve()
        if not candidate.exists() or not candidate.is_file():
            raise FileNotFoundError(f"Target file not found: {rel_or_abs_path}")

        data = candidate.read_bytes()
        sha256 = hashlib.sha256(data).hexdigest()
        overall_entropy = self.shannon_entropy(data)

        details: Dict[str, Any] = {}
        if candidate.suffix.lower() == ".apk" or (zipfile.is_zipfile(candidate) and candidate.suffix.lower() in (".apk", ".jar")):
            details = self._parse_apk(candidate)
        elif data[:2] == b"MZ":
            details = self._parse_pe(data)
        elif data[:4] == b"\x7fELF":
            details = self._parse_elf(data)
        else:
            details = {"format": f"Raw Binary / Firmware ({candidate.suffix or 'no-ext'})"}

        strings_info = self.extract_strings(data)
        disasm_preview: List[str] = []
        try:
            import capstone  # type: ignore

            md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
            for insn in list(md.disasm(data[:64], 0x1000))[:12]:
                disasm_preview.append(f"0x{insn.address:x}: {insn.mnemonic} {insn.op_str}")
        except Exception:
            pass

        return {
            "file": candidate.name,
            "size_bytes": len(data),
            "sha256": sha256,
            "overall_entropy": overall_entropy,
            "high_entropy_packed_warning": overall_entropy >= 7.2,
            "binary_info": details,
            "strings": strings_info,
            "disasm_preview": disasm_preview,
            "external_re_bridges": {
                "ghidra_headless": bool(shutil.which("analyzeHeadless")),
                "jadx": bool(shutil.which("jadx")),
                "radare2": bool(shutil.which("r2") or shutil.which("radare2")),
            },
        }
