
import pytest

from backend import auth
from backend.auth_database import User


# =========================================================
# Authentication fixture
# =========================================================

@pytest.fixture
def auth_db(auth_session):

    return auth_session


# =========================================================
# Successful signup
# =========================================================

def test_successful_signup(auth_db):

    success, message = auth.signup_user(
        "test@example.com",
        "password123"
    )

    assert success is True


# =========================================================
# Duplicate email
# =========================================================

def test_duplicate_email(auth_db):

    auth.signup_user(
        "test@example.com",
        "password123"
    )

    success, message = auth.signup_user(
        "test@example.com",
        "password456"
    )

    assert success is False

    assert "already exists" in message.lower()


# =========================================================
# Short password
# =========================================================

def test_short_password(auth_db):

    success, message = auth.signup_user(
        "test@example.com",
        "123"
    )

    assert success is False

    assert "8 characters" in message


# =========================================================
# Empty email
# =========================================================

def test_empty_email(auth_db):

    success, message = auth.signup_user(
        "",
        "password123"
    )

    assert success is False


# =========================================================
# Empty password
# =========================================================

def test_empty_password(auth_db):

    success, message = auth.signup_user(
        "test@example.com",
        ""
    )

    assert success is False


# =========================================================
# Password hashing
# =========================================================

def test_password_is_hashed(auth_db):

    password = "password123"

    auth.signup_user(
        "test@example.com",
        password
    )

    with auth_db() as db:

        user = db.query(User).first()

        assert user is not None

        assert user.password_hash != password

        assert auth.password_hasher.verify(
            user.password_hash,
            password
        )


# =========================================================
# Successful login
# =========================================================

def test_successful_login(auth_db):

    auth.signup_user(
        "test@example.com",
        "password123"
    )

    user = auth.login_user(
        "test@example.com",
        "password123"
    )

    assert user is not None

    assert user["email"] == "test@example.com"

    assert "id" in user

    assert "password_hash" not in user


# =========================================================
# Incorrect password
# =========================================================

def test_incorrect_password(auth_db):

    auth.signup_user(
        "test@example.com",
        "password123"
    )

    result = auth.login_user(
        "test@example.com",
        "wrongpassword"
    )

    assert result is None


# =========================================================
# Nonexistent user
# =========================================================

def test_nonexistent_user(auth_db):

    result = auth.login_user(
        "unknown@example.com",
        "password123"
    )

    assert result is None


# =========================================================
# Email normalization
# =========================================================

def test_email_normalization(auth_db):

    auth.signup_user(
        "  TEST@EXAMPLE.COM  ",
        "password123"
    )

    result = auth.login_user(
        "test@example.com",
        "password123"
    )

    assert result is not None

    assert result["email"] == "test@example.com"


# =========================================================
# NEW TEST: Case-insensitive duplicate email
# =========================================================

def test_case_insensitive_duplicate_email(auth_db):

    auth.signup_user(
        "test@example.com",
        "password123"
    )

    success, message = auth.signup_user(
        "  TEST@EXAMPLE.COM  ",
        "password456"
    )

    assert success is False

    with auth_db() as db:

        assert db.query(User).count() == 1


# =========================================================
# NEW TEST: Unique user IDs
# =========================================================

def test_unique_user_ids(auth_db):

    auth.signup_user(
        "user1@example.com",
        "password123"
    )

    auth.signup_user(
        "user2@example.com",
        "password456"
    )

    first_user = auth.login_user(
        "user1@example.com",
        "password123"
    )

    second_user = auth.login_user(
        "user2@example.com",
        "password456"
    )

    assert first_user is not None

    assert second_user is not None

    assert first_user["id"] != second_user["id"]


# =========================================================
# NEW TEST: Unique password hashes
# =========================================================

def test_unique_password_hashes(auth_db):

    password = "samepassword123"

    auth.signup_user(
        "user1@example.com",
        password
    )

    auth.signup_user(
        "user2@example.com",
        password
    )

    with auth_db() as db:

        users = db.query(User).all()

        assert len(users) == 2

        assert (
            users[0].password_hash
            != users[1].password_hash
        )

        for user in users:

            assert auth.password_hasher.verify(
                user.password_hash,
                password
            )


# =========================================================
# NEW TEST: Persistent user account
# =========================================================

def test_persistent_user_account(auth_db):

    success, _ = auth.signup_user(
        "persistent@example.com",
        "password123"
    )

    assert success is True

    # Read the user using a separate database session.
    with auth_db() as db:

        user = db.query(User).filter(
            User.email == "persistent@example.com"
        ).first()

        assert user is not None

        user_id = user.id

    # Login using another database session.
    restored_user = auth.login_user(
        "persistent@example.com",
        "password123"
    )

    assert restored_user is not None

    assert restored_user["id"] == user_id


# =========================================================
# NEW TEST: Failed signup does not create user
# =========================================================

def test_failed_signup_no_user_created(auth_db):

    success, _ = auth.signup_user(
        "invalid@example.com",
        "123"
    )

    assert success is False

    with auth_db() as db:

        assert db.query(User).count() == 0


def test_signup_invalid_email(auth_db):

    success, message = auth.signup_user(
        "invalidemail",
        "password123"
    )

    assert success is False

    assert "valid email" in message.lower()

    with auth_db() as db:

        assert db.query(User).count() == 0


def test_signup_oversized_password(auth_db):

    success, message = auth.signup_user(
        "test@example.com",
        "a" * 129
    )

    assert success is False

    with auth_db() as db:

        assert db.query(User).count() == 0


def test_signup_whitespace_password(auth_db):

    success, message = auth.signup_user(
        "test@example.com",
        " " * 10
    )

    assert success is False


def test_login_invalid_email(auth_db):

    result = auth.login_user(
        "invalidemail",
        "password123"
    )

    assert result is None


def test_login_oversized_password(auth_db):

    auth.signup_user(
        "test@example.com",
        "password123"
    )

    result = auth.login_user(
        "test@example.com",
        "a" * 129
    )

    assert result is None
