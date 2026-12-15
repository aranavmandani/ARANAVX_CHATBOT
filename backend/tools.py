
import ast
import operator
import math
from datetime import datetime
from zoneinfo import ZoneInfo
from langchain_core.tools import tool


# Supported arithmetic operations
OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}


# Supported unary operations
UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def validate_number(value):
    """Validate the type and size of a number."""

    if type(value) not in (int, float):
        raise ValueError("Only real numbers are allowed.")

    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Number must be finite.")

    if abs(value) > 10**100:
        raise ValueError("Number is too large.")

    return value


def evaluate_expression(node):
    """Evaluate only permitted arithmetic expressions."""

    # Numeric constants
    if isinstance(node, ast.Constant):
        return validate_number(node.value)

    # Binary arithmetic operations
    if isinstance(node, ast.BinOp):
        operator_type = type(node.op)

        if operator_type not in OPERATORS:
            raise ValueError("Unsupported arithmetic operator.")

        left = evaluate_expression(node.left)
        right = evaluate_expression(node.right)

        # Prevent excessively large exponent calculations
        if operator_type is ast.Pow:
            if abs(right) > 100 or abs(left) > 10**6:
                raise ValueError(
                    "Exponent calculation is too large."
                )

        result = OPERATORS[operator_type](left, right)

        return validate_number(result)

    # Unary operations: positive and negative numbers
    if isinstance(node, ast.UnaryOp):
        operator_type = type(node.op)

        if operator_type not in UNARY_OPERATORS:
            raise ValueError("Unsupported unary operator.")

        result = UNARY_OPERATORS[operator_type](
            evaluate_expression(node.operand)
        )

        return validate_number(result)

    raise ValueError("Invalid arithmetic expression.")


@tool
def calculator(expression: str) -> str:
    """Calculate a mathematical expression using Python.

    Supports addition, subtraction, multiplication, division,
    floor division, modulo, powers, parentheses, and negative numbers.
    Example: (245 * 36) + 10
    """

    try:
        expression = expression.strip()

        if not expression or len(expression) > 200:
            return (
                "Error: Enter a non-empty expression "
                "of at most 200 characters."
            )

        tree = ast.parse(expression, mode="eval")
        result = evaluate_expression(tree.body)

        return str(result)

    except ZeroDivisionError:
        return "Error: Division by zero is not allowed."

    except (ValueError, SyntaxError, OverflowError):
        return "Error: Invalid or unsupported arithmetic expression."

    except Exception:
        return "Error: Could not calculate this expression."


@tool
def current_datetime() -> str:
    """Get the current date and time in India."""

    now = datetime.now(ZoneInfo("Asia/Kolkata"))

    return now.strftime(
        "%A, %d %B %Y, %I:%M:%S %p IST"
    )
