"""Safe AST-based arithmetic evaluator (no eval/exec)."""

import ast
import math
import operator

from src.server.tools.errors import ToolInputError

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
MAX_ABS_VALUE = 1_000_000_000_000
MAX_EXPRESSION_LENGTH = 512
MAX_NODES = 100
MAX_ROUND_DIGITS = 15
MAX_EXPONENT = 100
MAX_FACTORIAL_ARG = 14


def within_limits(value: float) -> float:
    """Return the value if it is a finite number within MAX_ABS_VALUE, else raise."""
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or abs(value) > MAX_ABS_VALUE
        or not math.isfinite(value)
    ):
        raise ToolInputError("Arithmetic result exceeds safe limits.")
    return value


class SafeEvaluator(ast.NodeVisitor):
    """Visitor that evaluates only whitelisted arithmetic nodes."""

    def visit_Expression(self, node: ast.Expression) -> float:
        return self.visit(node.body)

    def visit_Constant(self, node: ast.Constant) -> float:
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return within_limits(node.value)
        raise ToolInputError("Only numeric constants are allowed.")

    def visit_BinOp(self, node: ast.BinOp) -> float:
        op = BINARY_OPS.get(type(node.op))
        if op is None:
            raise ToolInputError(f"Operator not allowed: {type(node.op).__name__}")
        left = self.visit(node.left)
        right = self.visit(node.right)
        if isinstance(node.op, ast.Pow):
            if abs(right) > MAX_EXPONENT or (
                left != 0
                and right * math.log10(abs(left)) > math.log10(MAX_ABS_VALUE)
            ):
                raise ToolInputError("Exponent exceeds safe limits.")
        try:
            return within_limits(op(left, right))
        except (OverflowError, ZeroDivisionError) as exc:
            raise ToolInputError("Arithmetic operation failed.") from exc

    def visit_UnaryOp(self, node: ast.UnaryOp) -> float:
        op = UNARY_OPS.get(type(node.op))
        if op is None:
            raise ToolInputError(f"Operator not allowed: {type(node.op).__name__}")
        return within_limits(op(self.visit(node.operand)))

    def visit_Name(self, node: ast.Name) -> float:
        if node.id in CONSTANTS:
            return CONSTANTS[node.id]
        raise ToolInputError(f"Unknown name: {node.id}")

    def visit_Call(self, node: ast.Call) -> float:
        if not isinstance(node.func, ast.Name) or node.func.id not in FUNCTIONS:
            raise ToolInputError("Function not allowed.")
        if node.keywords:
            raise ToolInputError("Keyword arguments are not allowed.")
        args = [self.visit(arg) for arg in node.args]
        if node.func.id == "factorial" and (
            len(args) != 1 or not isinstance(args[0], int) or args[0] < 0 or args[0] > MAX_FACTORIAL_ARG
        ):
            raise ToolInputError("Factorial argument exceeds safe limits.")
        if node.func.id == "round" and (
            len(args) not in (1, 2)
            or (len(args) == 2 and (not isinstance(args[1], int) or abs(args[1]) > MAX_ROUND_DIGITS))
        ):
            raise ToolInputError("Round digits exceed safe limits.")
        try:
            return within_limits(FUNCTIONS[node.func.id](*args))
        except ToolInputError:
            raise
        except TypeError:
            raise ToolInputError(f"Invalid arguments for {node.func.id}.") from None
        except ValueError:
            raise ToolInputError(f"Argument outside the domain of {node.func.id}.") from None
        except (OverflowError, ZeroDivisionError) as exc:
            raise ToolInputError("Arithmetic operation failed.") from exc

    def generic_visit(self, node: ast.AST) -> float:
        raise ToolInputError(f"Expression element not allowed: {type(node).__name__}")


def calculate_expression(expression: str) -> str:
    """Evaluate an arithmetic expression safely and return the result as a string."""
    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise ToolInputError("Expression is too long.")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ToolInputError(f"Invalid expression syntax: {exc.msg}") from exc
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise ToolInputError("Expression is too complex.")
    result = SafeEvaluator().visit(tree)
    return str(result)
