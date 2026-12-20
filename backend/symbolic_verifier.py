"""VESPER OS v15 — Offline Neuro-Symbolic Math, Derivative, Equation & SI Unit Verifier."""

from __future__ import annotations

import ast
import math
import operator
from typing import Any, Dict


class SymbolicVerifier:
    """Deterministically verifies math expressions, calculus derivatives, and SI unit conversions offline."""

    SAFE_OPS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.Mod: operator.mod,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }
    SAFE_FUNCS = {
        "sin": math.sin, "cos": math.cos, "tan": math.tan, "sqrt": math.sqrt,
        "log": math.log, "log10": math.log10, "exp": math.exp, "abs": abs,
    }
    SAFE_CONSTS = {"pi": math.pi, "e": math.e}

    UNIT_TO_SI = {
        "m": ("length", 1.0), "cm": ("length", 0.01), "mm": ("length", 0.001), "km": ("length", 1000.0), "in": ("length", 0.0254), "ft": ("length", 0.3048),
        "kg": ("mass", 1.0), "g": ("mass", 0.001), "lb": ("mass", 0.45359237),
        "n": ("force", 1.0), "kn": ("force", 1000.0), "lbf": ("force", 4.4482216),
        "w": ("power", 1.0), "kw": ("power", 1000.0), "hp": ("power", 745.7),
        "nm": ("torque", 1.0), "ftlb": ("torque", 1.3558179),
    }

    def _eval_node(self, node: ast.AST, variables: Dict[str, float]) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id in variables:
                return float(variables[node.id])
            if node.id in self.SAFE_CONSTS:
                return self.SAFE_CONSTS[node.id]
            raise ValueError(f"Unknown symbol: {node.id}")
        if isinstance(node, ast.UnaryOp) and type(node.op) in self.SAFE_OPS:
            return self.SAFE_OPS[type(node.op)](self._eval_node(node.operand, variables))
        if isinstance(node, ast.BinOp) and type(node.op) in self.SAFE_OPS:
            return self.SAFE_OPS[type(node.op)](self._eval_node(node.left, variables), self._eval_node(node.right, variables))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in self.SAFE_FUNCS:
            args = [self._eval_node(a, variables) for a in node.args]
            return float(self.SAFE_FUNCS[node.func.id](*args))
        raise ValueError("Unsupported mathematical expression node.")

    def verify_expression(self, expr: str, variables: Dict[str, float] | None = None) -> Dict[str, Any]:
        clean = expr.replace("^", "**").strip()
        tree = ast.parse(clean, mode="eval")
        val = self._eval_node(tree.body, variables or {})
        return {"expression": expr, "verified_value": round(val, 8), "engine": "deterministic_ast_verifier"}

    def numerical_derivative(self, expr: str, var: str = "x", at: float = 1.0, h: float = 1e-6) -> Dict[str, Any]:
        clean = expr.replace("^", "**").strip()
        tree = ast.parse(clean, mode="eval")
        f_plus = self._eval_node(tree.body, {var: at + h})
        f_minus = self._eval_node(tree.body, {var: at - h})
        slope = (f_plus - f_minus) / (2.0 * h)
        return {"expression": expr, "variable": var, "at": at, "derivative": round(slope, 6)}

    def convert_units(self, value: float, from_unit: str, to_unit: str) -> Dict[str, Any]:
        fu, tu = from_unit.lower().strip(), to_unit.lower().strip()
        if fu not in self.UNIT_TO_SI or tu not in self.UNIT_TO_SI:
            raise ValueError(f"Unsupported unit pair: {from_unit} -> {to_unit}")
        dim1, factor1 = self.UNIT_TO_SI[fu]
        dim2, factor2 = self.UNIT_TO_SI[tu]
        if dim1 != dim2:
            raise ValueError(f"Dimensional mismatch: cannot convert {dim1} ({from_unit}) to {dim2} ({to_unit}).")
        si_val = float(value) * factor1
        out_val = si_val / factor2
        return {"input": f"{value} {from_unit}", "output": f"{round(out_val, 6)} {to_unit}", "dimension": dim1, "value": round(out_val, 6)}
