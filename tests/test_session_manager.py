
import pytest

from datetime import datetime, timedelta, timezone

from backend.auth_database import UserSession

from backend.session_manager import (
    hash_token,
    create_session,
    validate_session,
    revoke_session,
    cleanup_expired_sessions,
    SESSION_DURATION_DAYS,
)


# =========================================================
# Session fixture
# =========================================================

@pytest.fixture
def session_token(test_users):

    return create_session(user_id=1)


# =========================================================
# Test 1: Token creation
# =========================================================

def test_create_session(session_token):

    assert isinstance(session_token, str)

    assert len(session_token) == 43


# =========================================================
# Test 2: Unique session tokens
# =========================================================

def test_unique_session_tokens(test_users):

    first_token = create_session(user_id=1)

    second_token = create_session(user_id=1)

    assert first_token != second_token


# =========================================================
# Test 3: Token hashing
# =========================================================

def test_token_hashing(session_token):

    hashed_token = hash_token(session_token)

    assert len(hashed_token) == 64

    assert hashed_token != session_token

    assert hash_token(session_token) == hashed_token


# =========================================================
# Test 4: Only hashed tokens stored in database
# =========================================================

def test_session_token_stored_as_hash(
    session_token,
    auth_session
):

    with auth_session() as db:

        session = db.query(UserSession).filter(
            UserSession.user_id == 1
        ).one()

        assert session.token_hash != session_token

        assert session.token_hash == hash_token(
            session_token
        )


# =========================================================
# Test 5: Valid session
# =========================================================

def test_validate_session(session_token):

    user = validate_session(session_token)

    assert user is not None

    assert user["id"] == 1

    assert user["email"] == "user1@example.com"

    assert "password_hash" not in user


# =========================================================
# Test 6: Invalid session tokens
# =========================================================

@pytest.mark.parametrize(
    "invalid_token",
    [
        None,
        "",
        "invalid-token",
        12345,
        "a" * 43,
    ]
)
def test_invalid_session(test_users, invalid_token):

    assert validate_session(invalid_token) is None


# =========================================================
# Test 7: Session expiration duration
# =========================================================

def test_session_expiration_duration(
    test_users,
    auth_session
):

    before_creation = datetime.now(timezone.utc)

    token = create_session(user_id=1)

    after_creation = datetime.now(timezone.utc)

    with auth_session() as db:

        session = db.query(UserSession).filter(
            UserSession.token_hash == hash_token(token)
        ).one()

        minimum_expiry = before_creation + timedelta(
            days=SESSION_DURATION_DAYS
        )

        maximum_expiry = after_creation + timedelta(
            days=SESSION_DURATION_DAYS
        )

        assert SESSION_DURATION_DAYS == 30

        assert (
            minimum_expiry
            <= session.expires_at
            <= maximum_expiry
        )


# =========================================================
# Test 8: Expired session rejection
# =========================================================

def test_expired_session(
    session_token,
    auth_session
):

    with auth_session.begin() as db:

        session = db.query(UserSession).filter(
            UserSession.token_hash
            == hash_token(session_token)
        ).one()

        session.expires_at = (
            datetime.now(timezone.utc)
            - timedelta(minutes=1)
        )

    assert validate_session(session_token) is None


# =========================================================
# Test 9: Session revocation
# =========================================================

def test_revoke_session(session_token):

    assert validate_session(session_token) is not None

    revoke_session(session_token)

    assert validate_session(session_token) is None


# =========================================================
# Test 10: Revoked session removed from database
# =========================================================

def test_revoked_session_removed(
    session_token,
    auth_session
):

    revoke_session(session_token)

    with auth_session() as db:

        session = db.query(UserSession).filter(
            UserSession.token_hash
            == hash_token(session_token)
        ).first()

        assert session is None


# =========================================================
# Test 11: Repeated logout is safe
# =========================================================

def test_repeated_session_revocation(session_token):

    revoke_session(session_token)

    revoke_session(session_token)

    assert validate_session(session_token) is None


# =========================================================
# Test 12: Invalid token revocation is safe
# =========================================================

def test_revoke_invalid_token(session_token):

    revoke_session(None)

    revoke_session("")

    revoke_session("invalid-token")

    revoke_session("a" * 43)

    assert validate_session(session_token) is not None


# =========================================================
# Test 13: Multiple sessions for the same user
# =========================================================

def test_multiple_sessions(test_users):

    first_token = create_session(user_id=1)

    second_token = create_session(user_id=1)

    assert validate_session(first_token)["id"] == 1

    assert validate_session(second_token)["id"] == 1

    revoke_session(first_token)

    assert validate_session(first_token) is None

    assert validate_session(second_token) is not None


# =========================================================
# Test 14: Different user sessions
# =========================================================

def test_different_user_sessions(test_users):

    first_token = create_session(user_id=1)

    second_token = create_session(user_id=2)

    first_user = validate_session(first_token)

    second_user = validate_session(second_token)

    assert first_user["id"] == 1

    assert second_user["id"] == 2

    assert first_user["email"] != second_user["email"]

    revoke_session(first_token)

    assert validate_session(first_token) is None

    assert validate_session(second_token)["id"] == 2


# =========================================================
# Test 15: Session persistence
# =========================================================

def test_session_persistence(
    session_token,
    auth_session
):

    # Verify the session using a separate DB connection.
    with auth_session() as db:

        session = db.query(UserSession).filter(
            UserSession.token_hash
            == hash_token(session_token)
        ).one()

        assert session.user_id == 1

    # Validate after the previous DB session is closed.
    restored_user = validate_session(session_token)

    assert restored_user is not None

    assert restored_user["id"] == 1


# =========================================================
# Test 16: Cleanup expired sessions
# =========================================================

def test_cleanup_expired_sessions(
    test_users,
    auth_session
):

    expired_token = create_session(user_id=1)

    valid_token = create_session(user_id=2)

    with auth_session.begin() as db:

        session = db.query(UserSession).filter(
            UserSession.token_hash
            == hash_token(expired_token)
        ).one()

        session.expires_at = (
            datetime.now(timezone.utc)
            - timedelta(days=1)
        )

    deleted_count = cleanup_expired_sessions()

    assert deleted_count == 1

    assert validate_session(expired_token) is None

    assert validate_session(valid_token) is not None

    with auth_session() as db:

        assert db.query(UserSession).count() == 1


# =========================================================
# Test 17: Cleanup when no expired sessions exist
# =========================================================

def test_cleanup_no_expired_sessions(session_token):

    deleted_count = cleanup_expired_sessions()

    assert deleted_count == 0

    assert validate_session(session_token) is not None
