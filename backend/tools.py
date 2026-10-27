import ast
import operator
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

UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.sub
}

def evaluate_expression(node):
    """Evaluate only permitted arithmetic expressions."""

    if isinstance(node, ast.Constant):
        if type(node.value) in (int, float):
            return node.value

        raise ValueError("Only Numbers are allowed")

    if isinstance(node, ast.BinOp):
        operator_type = type(node.op)

        if operator_type not in OPERATORS:
            raise ValueError("Unsupported Arithmetic operator.")

        left = evaluate_expression(node.left)
        right = evaluate_expression(node.right)

        # Prevent excessively large exponent calculations.
        if operator_type is ast.Pow:
            if abs(right) > 100 or abs(left) > 10**6:
                raise ValueError("Exponent calculation is too large.")

        result = OPERATORS[operator_type](left, right)

        # Limit the size of the result.
        if isinstance(result, (int, float)):
            if abs(result) > 10**100:
                raise ValueError("Result is too large.")

        return result

        if isinstance(node, ast.UnaryOp):
            operator_type = type(node.op)

            if operator_type not in UNARY_OPERATORS:
                raise ValueError("Unsupported unary operator.")

            return UNARY_OPERATORS[operator_type](
                evaluate_expression(node.operand)
            )

        raise ValueError("Invalid arithmetic expression.")

@tool
def calculator(expression: str) -> str:
    """Calculate a mathematical expression using Python.

    Supports addition, subtraction, multiplication, division,
    floor division, modulo, powers, parentheses, and negative numbers.
    Example: (245 * 36) + 10
    """
    try:

        if not expression.strip() or len(expression) > 200:
            return "Error: Enter a non-empty expression under 200 characters."

        tree = ast.parse(expression, mode='eval')
        result = evaluate_expression(tree.body)

        return str(result)

    except ZeroDivisionError:
        return "Error: Division by zero is not allowed."

    except (ValueError, SyntaxError, OverflowError):
        return "Error: Invalid or unsupported arithmetic expression."

    except Exception:
        return "Error: could not calculate this expression."


@tool
def current_datetime() -> str:
    """Get the current date and time in India."""
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    return now.strftime("%A, %d %B %Y, %I:%M:%S %p IST")


@tool
def search_uploaded_pdf(question: str) -> str:
    """Search uploaded PDF documents to answer questions about their contents."""
    return (
        "PDF search is not connected yet. "
        "Please connect the current user's RAG instance."
    )
