"""VESPER OS v15 — Offline Multi-Qubit Quantum Circuit Simulator (OpenQASM 2.0) & Post-Quantum SHAKE-256 Hardening."""

from __future__ import annotations

import cmath
import hashlib
import math
import random
from pathlib import Path
from typing import Any, Dict, List


class QuantumLab:
    """Pure-Python statevector quantum simulator (up to 8 qubits) + OpenQASM export + PQC key hardening."""

    def __init__(self, exports_dir: Path) -> None:
        self.exports_dir = exports_dir
        self.exports_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def derive_pqc_key(secret: str, salt: str = "vesper-pqc-v15") -> Dict[str, str]:
        """NIST FIPS 202 SHAKE-256 domain-separated 256-bit key (128-bit post-quantum Grover-resistant)."""
        material = f"{salt}::{secret}".encode("utf-8")
        key_hex = hashlib.shake_256(material).hexdigest(32)
        fingerprint = hashlib.shake_256(bytes.fromhex(key_hex)).hexdigest(8)
        return {
            "algorithm": "SHAKE-256-KDF (Post-Quantum 128-bit Grover Security)",
            "key_bits": "256",
            "fingerprint": fingerprint,
            "key_hex_preview": key_hex[:16] + "...",
        }

    def run_circuit(self, num_qubits: int = 2, gates: List[Dict[str, Any]] | None = None, shots: int = 1024) -> Dict[str, Any]:
        n = max(1, min(8, int(num_qubits)))
        gate_list = gates or [{"gate": "H", "target": 0}, {"gate": "CNOT", "control": 0, "target": min(1, n - 1)}]
        dim = 1 << n
        state = [0j] * dim
        state[0] = 1.0 + 0j
        inv_s2 = 1.0 / math.sqrt(2.0)

        qasm_lines = [
            "OPENQASM 2.0;",
            'include "qelib1.inc";',
            f"qreg q[{n}];",
            f"creg c[{n}];",
        ]

        for g in gate_list:
            name = str(g.get("gate", "H")).upper()
            t = int(g.get("target", 0))
            if not (0 <= t < n):
                continue
            if name in ("H", "X", "Y", "Z", "S", "T"):
                qasm_lines.append(f"{name.lower()} q[{t}];")
                bit = 1 << (n - 1 - t)
                new_state = list(state)
                for i in range(dim):
                    if i & bit == 0:
                        j = i | bit
                        a, b = state[i], state[j]
                        if name == "H":
                            new_state[i], new_state[j] = (a + b) * inv_s2, (a - b) * inv_s2
                        elif name == "X":
                            new_state[i], new_state[j] = b, a
                        elif name == "Y":
                            new_state[i], new_state[j] = -1j * b, 1j * a
                        elif name == "Z":
                            new_state[i], new_state[j] = a, -b
                        elif name == "S":
                            new_state[i], new_state[j] = a, 1j * b
                        elif name == "T":
                            new_state[i], new_state[j] = a, cmath.exp(1j * math.pi / 4.0) * b
                state = new_state
            elif name in ("CNOT", "CX"):
                c = int(g.get("control", 0))
                if c == t or not (0 <= c < n):
                    continue
                qasm_lines.append(f"cx q[{c}],q[{t}];")
                cbit = 1 << (n - 1 - c)
                tbit = 1 << (n - 1 - t)
                new_state = list(state)
                for i in range(dim):
                    if (i & cbit) and not (i & tbit):
                        j = i | tbit
                        new_state[i], new_state[j] = state[j], state[i]
                state = new_state

        qasm_lines.append("measure q -> c;")
        qasm_file = f"vesper_quantum_{n}q.qasm"
        (self.exports_dir / qasm_file).write_text("\n".join(qasm_lines), encoding="utf-8")

        probs = {format(i, f"0{n}b"): round(abs(amp) ** 2, 4) for i, amp in enumerate(state) if abs(amp) ** 2 > 1e-6}
        rng = random.Random(42)
        keys = list(probs.keys())
        weights = [probs[k] for k in keys]
        counts: Dict[str, int] = {}
        for sample in rng.choices(keys, weights=weights, k=max(10, min(10000, shots))):
            counts[sample] = counts.get(sample, 0) + 1

        return {
            "num_qubits": n,
            "gates_applied": len(gate_list),
            "probabilities": probs,
            "measurement_counts": counts,
            "qasm_file": qasm_file,
        }
