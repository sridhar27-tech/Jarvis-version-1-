"""
Calculator Skill for JARVIS v2.1
Evaluates arithmetic expressions safely using Python's AST module (no eval()).
"""

import ast
import operator
import re
from typing import Dict, Any, Optional
from .base_skill import BaseSkill

_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def safe_eval_math(expression: str) -> float:
    """Safely evaluate a basic arithmetic expression using AST."""
    tree = ast.parse(expression.strip(), mode="eval")

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
            return _OPERATORS[type(node.op)](_eval(node.left), _eval(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return _UNARY_OPS[type(node.op)](_eval(node.operand))
        raise ValueError(f"Unsupported expression node: {type(node).__name__}")

    return _eval(tree)


class CalculatorSkill(BaseSkill):
    """Skill for safe arithmetic calculations."""

    def __init__(self):
        super().__init__(
            name="calculator",
            description="Safely evaluate arithmetic expressions",
            triggers=["calculate", "compute", "what is", "math", "solve"],
        )

    def can_handle(self, query: str) -> bool:
        lower = query.lower()
        has_math_expr = bool(re.search(r"\d+\s*[\+\-\*/\^%]\s*\d+", lower))
        return has_math_expr or any(t in lower for t in ["calculate ", "compute "])

    def execute(self, query: str, context: Optional[Dict[str, Any]] = None) -> str:
        match = re.search(r"([0-9\.\+\-\*/\(\)\s%]+)", query)
        if not match:
            return "Please provide a valid arithmetic expression."
        expr = match.group(1).strip()
        try:
            result = safe_eval_math(expr)
            formatted = int(result) if result.is_integer() else round(result, 6)
            return f"The result of `{expr}` is {formatted}."
        except Exception as exc:
            return f"Could not evaluate expression '{expr}': {exc}"
