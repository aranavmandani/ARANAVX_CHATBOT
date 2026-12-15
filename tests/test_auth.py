
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import auth
from backend.auth_database import Base, User


@pytest.fixture
def auth_db(tmp_path, monkeypatch):

    engine = create_engine(
        f"sqlite:///{tmp_path / 'test_users.db'}"
    )

    Base.metadata.create_all(bind=engine)

    session_factory = sessionmaker(bind=engine)

    monkeypatch.setattr(
        auth,
        "SessionLocal",
        session_factory
    )

    yield session_factory

    engine.dispose()


def test_successful_signup(auth_db):

    success, message = auth.signup_user(
        "test@example.com",
        "password123"
    )

    assert success is True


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


def test_short_password(auth_db):

    success, message = auth.signup_user(
        "test@example.com",
        "123"
    )

    assert success is False
    assert "8 characters" in message


def test_empty_email(auth_db):

    success, message = auth.signup_user(
        "",
        "password123"
    )

    assert success is False


def test_empty_password(auth_db):

    success, message = auth.signup_user(
        "test@example.com",
        ""
    )

    assert success is False


def test_password_is_hashed(auth_db):

    password = "password123"

    auth.signup_user(
        "test@example.com",
        password
    )

    with auth_db() as db:

        user = db.query(User).first()

        assert user.password_hash != password

        assert auth.password_hasher.verify(
            user.password_hash,
            password
        )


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


def test_nonexistent_user(auth_db):

    result = auth.login_user(
        "unknown@example.com",
        "password123"
    )

    assert result is None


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
