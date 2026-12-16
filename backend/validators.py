
from email_validator import (
    validate_email,
    EmailNotValidError,
)


MAX_EMAIL_LENGTH = 254

MIN_PASSWORD_LENGTH = 8

MAX_PASSWORD_LENGTH = 128


# =========================================================
# Email validation
# =========================================================

def normalize_email(email):

    if not isinstance(email, str):
        return None

    email = email.strip().lower()

    if not email or len(email) > MAX_EMAIL_LENGTH:
        return None

    try:

        validated_email = validate_email(
            email,
            check_deliverability=False
        )

        normalized = validated_email.normalized.lower()

        if len(normalized) > MAX_EMAIL_LENGTH:
            return None

        return normalized

    except EmailNotValidError:

        return None


# =========================================================
# Password validation
# =========================================================

def validate_password(password):

    if not isinstance(password, str) or not password:

        return False, "Password is required."

    if len(password) < MIN_PASSWORD_LENGTH:

        return (
            False,
            f"Password must contain at least "
            f"{MIN_PASSWORD_LENGTH} characters."
        )

    if len(password) > MAX_PASSWORD_LENGTH:

        return (
            False,
            f"Password must not exceed "
            f"{MAX_PASSWORD_LENGTH} characters."
        )

    if not password.strip():

        return False, "Password cannot contain only spaces."

    return True, "Valid password."
