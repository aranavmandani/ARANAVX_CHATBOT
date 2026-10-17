
from sqlalchemy.exc import IntegrityError
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError

from backend.auth_database import SessionLocal, User

password_hasher = PasswordHasher()


def signup_user(email: str, password: str):
    """Register a new user with a securely hashed password."""

    email = email.strip().lower()

    if not email or not password:
        return False, "Email and password are required."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    db = SessionLocal()

    try:
        existing_user = (
            db.query(User)
            .filter(User.email == email)
            .first()
        )

        if existing_user:
            return False, "An account with this email already exists."

        hashed_password = password_hasher.hash(password)

        user = User(
            email=email,
            password_hash=hashed_password,
        )

        db.add(user)
        db.commit()

        return True, "Account created successfully."

    except IntegrityError:
        db.rollback()
        return False, "An account with this email already exists."

    finally:
        db.close()


def login_user(email: str, password: str):
    """Verify a user's email and password."""

    email = email.strip().lower()

    db = SessionLocal()

    try:
        user = (
            db.query(User)
            .filter(User.email == email)
            .first()
        )

        if not user:
            return None

        try:
            password_hasher.verify(
                user.password_hash,
                password,
            )
        except (VerifyMismatchError, VerificationError):
            return None

        if password_hasher.check_needs_rehash(user.password_hash):
            user.password_hash = password_hasher.hash(password)
            db.commit()

        return {
            "id": user.id,
            "email": user.email,
        }

    finally:
        db.close()
