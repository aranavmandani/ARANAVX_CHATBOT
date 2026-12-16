
import secrets
import hashlib

from datetime import datetime, timedelta, timezone

from backend.auth_database import (
    SessionLocal,
    User,
    UserSession
)


SESSION_DURATION_DAYS = 30


def hash_token(token: str) -> str:
    """Generate a SHA-256 hash of a session token."""

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def create_session(user_id: int) -> str:
    """Create a persistent login session."""

    token = secrets.token_urlsafe(32)

    token_hash = hash_token(token)

    expires_at = (
        datetime.now(timezone.utc)
        + timedelta(days=SESSION_DURATION_DAYS)
    )

    with SessionLocal.begin() as db:

        session = UserSession(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at
        )

        db.add(session)

    return token


def validate_session(token: str):
    """Validate a session and return its authenticated user."""

    if not isinstance(token, str) or len(token) != 43:
        return None

    token_hash = hash_token(token)

    with SessionLocal() as db:

        user = (
            db.query(User)
            .join(
                UserSession,
                UserSession.user_id == User.id
            )
            .filter(
                UserSession.token_hash == token_hash,
                UserSession.expires_at >
                datetime.now(timezone.utc)
            )
            .first()
        )

        if user is None:
            return None

        return {
            "id": user.id,
            "email": user.email
        }


def revoke_session(token: str):
    """Invalidate a session during logout."""

    if not isinstance(token, str) or len(token) != 43:
        return

    token_hash = hash_token(token)

    with SessionLocal.begin() as db:

        db.query(UserSession).filter(
            UserSession.token_hash == token_hash
        ).delete(synchronize_session=False)


def cleanup_expired_sessions():
    """Remove expired sessions from the database."""

    with SessionLocal.begin() as db:

        deleted_count = (
            db.query(UserSession)
            .filter(
                UserSession.expires_at <=
                datetime.now(timezone.utc)
            )
            .delete(synchronize_session=False)
        )

    return deleted_count
