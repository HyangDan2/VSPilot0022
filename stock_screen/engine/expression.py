from __future__ import annotations

import ast
import operator as op
from typing import Any

_ALLOWED_BINOPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv}
_ALLOWED_CMPOPS = {ast.Gt: op.gt, ast.GtE: op.ge, ast.Lt: op.lt, ast.LtE: op.le, ast.Eq: op.eq, ast.NotEq: op.ne}


class UnsafeExpressionError(ValueError):
    pass


def evaluate_expression(expr: str, values: dict[str, Any]) -> bool:
    """Safely evaluate simple screening expressions.

    Supports: and/or/not, comparisons, arithmetic, booleans, numeric literals, names.
    Example: "ma20 > ma224 and high_52w"
    """
    tree = ast.parse(expr, mode="eval")
    result = _eval(tree.body, values)
    return bool(result)


def _eval(node: ast.AST, values: dict[str, Any]) -> Any:
    if isinstance(node, ast.BoolOp):
        vals = [_eval(v, values) for v in node.values]
        if isinstance(node.op, ast.And):
            return all(bool(v) for v in vals)
        if isinstance(node.op, ast.Or):
            return any(bool(v) for v in vals)
        raise UnsafeExpressionError("Unsupported boolean operator")
    if isinstance(node, ast.UnaryOp):
        if isinstance(node.op, ast.Not):
            return not bool(_eval(node.operand, values))
        if isinstance(node.op, ast.USub):
            return -_eval(node.operand, values)
        raise UnsafeExpressionError("Unsupported unary operator")
    if isinstance(node, ast.BinOp):
        fn = _ALLOWED_BINOPS.get(type(node.op))
        if not fn:
            raise UnsafeExpressionError("Unsupported binary operator")
        return fn(_eval(node.left, values), _eval(node.right, values))
    if isinstance(node, ast.Compare):
        left = _eval(node.left, values)
        for oper, comp in zip(node.ops, node.comparators):
            right = _eval(comp, values)
            fn = _ALLOWED_CMPOPS.get(type(oper))
            if not fn:
                raise UnsafeExpressionError("Unsupported comparison operator")
            if left is None or right is None:
                return False
            if not fn(left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.Name):
        return values.get(node.id)
    if isinstance(node, ast.Constant):
        return node.value
    raise UnsafeExpressionError(f"Unsupported expression node: {type(node).__name__}")
