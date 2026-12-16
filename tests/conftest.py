
import os
import sys

from pathlib import Path

import pytest

from dotenv import dotenv_values
from sqlalchemy import text
from sqlalchemy.engine import make_url
os.environ["APP_ENV"] = "testing"

# =========================================================
# Load isolated testing environment
# =========================================================

ROOT_DIR = Path(__file__).resolve().parent.parent

TEST_ENV_FILE = ROOT_DIR / ".env.test"

if not TEST_ENV_FILE.exists():
    raise RuntimeError(".env.test file is missing.")


test_config = dotenv_values(TEST_ENV_FILE)

database_url = test_config.get("DATABASE_URL")

if not database_url:
    raise RuntimeError("Test DATABASE_URL is missing.")


# =========================================================
# Database safety validation
# =========================================================

url = make_url(database_url)

if (
    url.drivername != "postgresql+psycopg"
    or url.host != "127.0.0.1"
    or url.port != 5432
    or url.database != "aranavx_test"
    or url.username != "aranavx_test_user"
    or url.query
):
    raise RuntimeError(
        "Unsafe test database configuration."
    )


# Prevent using an already initialized application database.
if "backend.auth_database" in sys.modules:
    raise RuntimeError(
        "Application database was imported before "
        "the testing environment was configured."
    )


# Override production environment variables.
os.environ["DATABASE_URL"] = database_url

os.environ["COOKIE_SECURE"] = "false"

os.environ["APP_ORIGIN"] = "http://localhost:8080"


# =========================================================
# Import backend only after configuring test environment
# =========================================================

from backend.auth_database import (
    engine,
    Base,
    SessionLocal,
    User,
)

from backend.database import Database


# =========================================================
# Database initialization
# =========================================================

@pytest.fixture(scope="session")
def test_engine():
    """Initialize the isolated PostgreSQL database."""

    with engine.connect() as connection:

        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        database_user = connection.execute(
            text("SELECT current_user")
        ).scalar_one()

        if (
            database_name != "aranavx_test"
            or database_user != "aranavx_test_user"
        ):
            raise RuntimeError(
                "Tests connected to an unexpected database."
            )

    Base.metadata.create_all(bind=engine)

    Database(db_engine=engine)

    yield engine

    engine.dispose()


# =========================================================
# Database cleanup
# =========================================================

def clear_test_tables(db_engine):
    """Remove test data and reset identity sequences."""

    with db_engine.begin() as connection:

        connection.execute(
            text(
                """
                TRUNCATE TABLE
                    messages,
                    conversations,
                    user_sessions,
                    users
                RESTART IDENTITY
                """
            )
        )


@pytest.fixture
def clean_database(test_engine):
    """Provide an empty database for each test."""

    clear_test_tables(test_engine)

    try:
        yield test_engine

    finally:
        clear_test_tables(test_engine)


# =========================================================
# Authentication database fixture
# =========================================================

@pytest.fixture
def auth_session(clean_database):
    """Provide a clean authentication session factory."""

    return SessionLocal


# =========================================================
# Test users
# =========================================================

@pytest.fixture
def test_users(clean_database):
    """Create two users for ownership and isolation tests."""

    from backend.auth import password_hasher

    with SessionLocal.begin() as session:

        users = [
            User(
                id=1,
                email="user1@example.com",
                password_hash=password_hasher.hash(
                    "password123"
                ),
            ),
            User(
                id=2,
                email="user2@example.com",
                password_hash=password_hasher.hash(
                    "password456"
                ),
            ),
        ]

        session.add_all(users)

        session.flush()

        # Synchronize the PostgreSQL user ID sequence.
        session.execute(
            text(
                """
                SELECT setval(
                    pg_get_serial_sequence('users', 'id'),
                    (SELECT MAX(id) FROM users)
                )
                """
            )
        )

    return {
        "user1": 1,
        "user2": 2,
    }


# =========================================================
# Conversation database fixture
# =========================================================

@pytest.fixture
def test_database(clean_database, test_users):
    """Provide a PostgreSQL conversation database."""

    return Database(db_engine=clean_database)
