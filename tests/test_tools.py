
import pytest

from datetime import datetime
from zoneinfo import ZoneInfo

from backend.tools import calculator, current_datetime


@pytest.mark.parametrize(
    "expression, expected",
    [
        ("2 + 3", "5"),
        ("10 - 4", "6"),
        ("5 * 6", "30"),
        ("20 / 4", "5.0"),
        ("10 // 3", "3"),
        ("10 % 3", "1"),
        ("2 ** 3", "8"),
        ("(2 + 3) * 4", "20"),
        ("-5 + 2", "-3"),
        ("-(5 + 3)", "-8"),
        ("+5", "5"),
        ("2 ** -2", "0.25"),
        ("(245 * 36) + 10", "8830"),
    ]
)
def test_calculator_valid(expression, expected):

    result = calculator.invoke({
        "expression": expression
    })

    assert result == expected


@pytest.mark.parametrize(
    "expression",
    [
        "10 / 0",
        "10 // 0",
        "10 % 0",
        "abc",
        "2 +",
        "",
        "2 ** 10000",
        "True + 1",
        "'hello'",
        "1e309",
        "2 ** 0.5j",
        "1" * 201,
        "__import__('os')",
        "print('hello')",
    ]
)
def test_calculator_invalid(expression):

    result = calculator.invoke({
        "expression": expression
    })

    assert result.startswith("Error:")


def test_current_datetime():

    before = datetime.now(
        ZoneInfo("Asia/Kolkata")
    )

    result = current_datetime.invoke({})

    after = datetime.now(
        ZoneInfo("Asia/Kolkata")
    )

    assert result.endswith("IST")

    expected_dates = {
        before.strftime("%d %B %Y"),
        after.strftime("%d %B %Y")
    }

    assert any(
        date in result
        for date in expected_dates
    )
