"""VESPER OS v11 — Encrypted Local/USB Vault Backup & Verified Restore (Offline)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import os
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


class VaultBackupManager:
    """Packs vault/, data/, and exports/ into an HMAC-authenticated encrypted .vbackup archive."""

    def __init__(self, root_dir: Path, secret_key: str) -> None:
        self.root_dir = root_dir
        self.key = hashlib.sha256((secret_key or "vesper-backup-key").encode("utf-8")).digest()

    def _stream(self, nonce: bytes, length: int) -> bytes:
        out = bytearray()
        c = 0
        while len(out) < length:
            out.extend(hashlib.sha256(self.key + nonce + c.to_bytes(4, "big")).digest())
            c += 1
        return bytes(out[:length])

    def create_backup(self, dest_dir: Path) -> Dict[str, Any]:
        dest_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        out_file = dest_dir / f"vesper_backup_{stamp}.vbackup"

        mem_zip = io.BytesIO()
        file_count = 0
        with zipfile.ZipFile(mem_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for folder_name in ("vault", "data", "exports"):
                folder = self.root_dir / folder_name
                if not folder.exists():
                    continue
                for f in folder.rglob("*"):
                    if f.is_file():
                        zf.write(f, f.relative_to(self.root_dir))
                        file_count += 1

        raw = mem_zip.getvalue()
        nonce = os.urandom(16)
        ks = self._stream(nonce, len(raw))
        cipher = bytes(a ^ b for a, b in zip(raw, ks))
        tag = hmac.new(self.key, nonce + cipher, hashlib.sha256).hexdigest()

        envelope = {
            "format": "vesper-vbackup-v11",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "file_count": file_count,
            "nonce_b64": base64.b64encode(nonce).decode("ascii"),
            "ciphertext_b64": base64.b64encode(cipher).decode("ascii"),
            "hmac_sha256": tag,
        }
        out_file.write_text(json.dumps(envelope), encoding="utf-8")
        return {"backup_file": out_file.name, "path": str(out_file), "file_count": file_count, "size_bytes": out_file.stat().st_size}

    def verify_and_restore(self, backup_path: Path, restore_dir: Path) -> Dict[str, Any]:
        env = json.loads(backup_path.read_text(encoding="utf-8"))
        nonce = base64.b64decode(env["nonce_b64"])
        cipher = base64.b64decode(env["ciphertext_b64"])
        expected = hmac.new(self.key, nonce + cipher, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, env.get("hmac_sha256", "")):
            raise ValueError("Backup integrity check failed — invalid PIN or corrupted file.")
        ks = self._stream(nonce, len(cipher))
        raw = bytes(a ^ b for a, b in zip(cipher, ks))
        restore_dir.mkdir(parents=True, exist_ok=True)
        restored: List[str] = []
        with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
            for member in zf.namelist():
                if ".." in Path(member).parts:
                    continue
                zf.extract(member, restore_dir)
                restored.append(member)
        return {"status": "restored", "files_restored": len(restored), "restore_dir": str(restore_dir)}
