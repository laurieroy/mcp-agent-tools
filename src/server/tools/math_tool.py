"""Safe AST-based arithmetic evaluator (no eval/exec)."""

import ast
import math
import operator

BINARY_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}

UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

FUNCTIONS = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "abs": abs,
    "round": round,
    "floor": math.floor,
    "ceil": math.ceil,
    "factorial": math.factorial,
}

CONSTANTS = {"pi": math.pi, "e": math.e}


class SafeEvaluator(ast.NodeVisitor):
    """Visitor that evaluates only whitelisted arithmetic nodes."""

    def visit_Expression(self, node: ast.Expression) -> float:
        return self.visit(node.body)

    def visit_Constant(self, node: ast.Constant) -> float:
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        raise ValueError("Only numeric constants are allowed.")

    def visit_BinOp(self, node: ast.BinOp) -> float:
        op = BINARY_OPS.get(type(node.op))
        if op is None:
            raise ValueError(f"Operator not allowed: {type(node.op).__name__}")
        return op(self.visit(node.left), self.visit(node.right))

    def visit_UnaryOp(self, node: ast.UnaryOp) -> float:
        op = UNARY_OPS.get(type(node.op))
        if op is None:
            raise ValueError(f"Operator not allowed: {type(node.op).__name__}")
        return op(self.visit(node.operand))

    def visit_Name(self, node: ast.Name) -> float:
        if node.id in CONSTANTS:
            return CONSTANTS[node.id]
        raise ValueError(f"Unknown name: {node.id}")

    def visit_Call(self, node: ast.Call) -> float:
        if not isinstance(node.func, ast.Name) or node.func.id not in FUNCTIONS:
            raise ValueError("Function not allowed.")
        if node.keywords:
            raise ValueError("Keyword arguments are not allowed.")
        args = [self.visit(arg) for arg in node.args]
        return FUNCTIONS[node.func.id](*args)

    def generic_visit(self, node: ast.AST) -> float:
        raise ValueError(f"Expression element not allowed: {type(node).__name__}")


def calculate_expression(expression: str) -> str:
    """Evaluate an arithmetic expression safely and return the result as a string."""
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"Invalid expression syntax: {exc.msg}") from exc
    result = SafeEvaluator().visit(tree)
    return str(result)
