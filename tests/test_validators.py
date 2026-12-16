
import pytest

from backend.validators import (
    normalize_email,
    validate_password,
)


# =========================================================
# Valid email addresses
# =========================================================

@pytest.mark.parametrize(
    "email, expected",
    [
        ("test@example.com", "test@example.com"),
        ("TEST@EXAMPLE.COM", "test@example.com"),
        ("  test@example.com  ", "test@example.com"),
        ("user+ai@example.com", "user+ai@example.com"),
        ("user.name@example.com", "user.name@example.com"),
    ]
)
def test_valid_email(email, expected):

    assert normalize_email(email) == expected


# =========================================================
# Invalid email addresses
# =========================================================

@pytest.mark.parametrize(
    "email",
    [
        None,
        12345,
        "",
        "   ",
        "invalidemail",
        "user@",
        "@example.com",
        "user@example",
        "user name@example.com",
        "user@@example.com",
        "a" * 255 + "@example.com",
    ]
)
def test_invalid_email(email):

    assert normalize_email(email) is None


# =========================================================
# Valid passwords
# =========================================================

@pytest.mark.parametrize(
    "password",
    [
        "password123",
        "12345678",
        "Strong Password 123!",
        "ગુજરાતીPassword123",
        "a" * 128,
    ]
)
def test_valid_password(password):

    success, message = validate_password(password)

    assert success is True


# =========================================================
# Invalid passwords
# =========================================================

@pytest.mark.parametrize(
    "password",
    [
        None,
        12345678,
        "",
        "123",
        "1234567",
        " " * 8,
        "a" * 129,
    ]
)
def test_invalid_password(password):

    success, message = validate_password(password)

    assert success is False


# =========================================================
# Password length boundaries
# =========================================================

def test_minimum_password_length():

    assert validate_password("a" * 7)[0] is False

    assert validate_password("a" * 8)[0] is True


def test_maximum_password_length():

    assert validate_password("a" * 128)[0] is True

    assert validate_password("a" * 129)[0] is False
