
from sqlalchemy.exc import IntegrityError

from argon2 import PasswordHasher

from argon2.exceptions import (
    VerifyMismatchError,
    VerificationError,
)

from backend.auth_database import (
    SessionLocal,
    User,
)

from backend.validators import (
    normalize_email,
    validate_password,
    MAX_PASSWORD_LENGTH,
)


password_hasher = PasswordHasher()


# =========================================================
# User registration
# =========================================================

def signup_user(email, password):

    email = normalize_email(email)

    if email is None:

        return False, "Please enter a valid email address."

    valid_password, message = validate_password(password)

    if not valid_password:

        return False, message

    db = SessionLocal()

    try:

        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if existing_user:

            return (
                False,
                "An account with this email already exists."
            )

        user = User(
            email=email,
            password_hash=password_hasher.hash(password)
        )

        db.add(user)

        db.commit()

        return True, "Account created successfully."

    except IntegrityError:

        db.rollback()

        return (
            False,
            "An account with this email already exists."
        )

    finally:

        db.close()


# =========================================================
# User authentication
# =========================================================

def login_user(email, password):

    email = normalize_email(email)

    if email is None:

        return None

    if not isinstance(password, str):

        return None

    if not password or len(password) > MAX_PASSWORD_LENGTH:

        return None

    db = SessionLocal()

    try:

        user = db.query(User).filter(
            User.email == email
        ).first()

        if not user:

            return None

        try:

            password_hasher.verify(
                user.password_hash,
                password
            )

        except (VerifyMismatchError, VerificationError):

            return None

        # Upgrade password hashing when necessary.
        if password_hasher.check_needs_rehash(
            user.password_hash
        ):

            user.password_hash = password_hasher.hash(
                password
            )

            db.commit()

        return {
            "id": user.id,
            "email": user.email
        }

    finally:

        db.close()
