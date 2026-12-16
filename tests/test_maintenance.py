
import asyncio
import logging

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend import maintenance

from backend.auth_database import UserSession

from backend.session_manager import (
    create_session,
    validate_session,
    hash_token,
)


# =========================================================
# Test 1: Cleanup interval
# =========================================================

def test_cleanup_interval():

    assert maintenance.CLEANUP_INTERVAL_SECONDS == 86400


# =========================================================
# Test 2: Successful cleanup
# =========================================================

def test_successful_cleanup(monkeypatch):

    mock_cleanup = MagicMock(return_value=5)

    monkeypatch.setattr(
        maintenance,
        "cleanup_expired_sessions",
        mock_cleanup
    )

    result = asyncio.run(
        maintenance.run_session_cleanup()
    )

    assert result == 5

    mock_cleanup.assert_called_once()


# =========================================================
# Test 3: No expired sessions
# =========================================================

def test_no_expired_sessions(monkeypatch):

    monkeypatch.setattr(
        maintenance,
        "cleanup_expired_sessions",
        MagicMock(return_value=0)
    )

    result = asyncio.run(
        maintenance.run_session_cleanup()
    )

    assert result == 0


# =========================================================
# Test 4: Cleanup failure handling
# =========================================================

def test_cleanup_failure(monkeypatch, caplog):

    monkeypatch.setattr(
        maintenance,
        "cleanup_expired_sessions",
        MagicMock(
            side_effect=RuntimeError(
                "Database unavailable"
            )
        )
    )

    with caplog.at_level(logging.ERROR):

        result = asyncio.run(
            maintenance.run_session_cleanup()
        )

    assert result is None

    assert "Session cleanup failed" in caplog.text

    assert "RuntimeError" in caplog.text


# =========================================================
# Test 5: Successful cleanup logging
# =========================================================

def test_cleanup_logging(monkeypatch, caplog):

    monkeypatch.setattr(
        maintenance,
        "cleanup_expired_sessions",
        MagicMock(return_value=3)
    )

    with caplog.at_level(logging.INFO):

        asyncio.run(
            maintenance.run_session_cleanup()
        )

    assert "Deleted sessions: 3" in caplog.text


# =========================================================
# Test 6: Periodic cleanup execution
# =========================================================

def test_periodic_cleanup(monkeypatch):

    mock_cleanup = AsyncMock(return_value=2)

    mock_sleep = AsyncMock(
        side_effect=asyncio.CancelledError
    )

    monkeypatch.setattr(
        maintenance,
        "run_session_cleanup",
        mock_cleanup
    )

    monkeypatch.setattr(
        maintenance.asyncio,
        "sleep",
        mock_sleep
    )

    with pytest.raises(asyncio.CancelledError):

        asyncio.run(
            maintenance.periodic_session_cleanup()
        )

    mock_cleanup.assert_awaited_once()

    mock_sleep.assert_awaited_once_with(
        maintenance.CLEANUP_INTERVAL_SECONDS
    )


# =========================================================
# Test 7: Background task startup and shutdown
# =========================================================

def test_lifespan(monkeypatch):

    async def verify_lifespan():

        started = asyncio.Event()

        stopped = asyncio.Event()

        async def fake_periodic_cleanup():

            started.set()

            try:

                await asyncio.Future()

            finally:

                stopped.set()

        monkeypatch.setattr(
            maintenance,
            "periodic_session_cleanup",
            fake_periodic_cleanup
        )

        async with maintenance.lifespan(None):

            await asyncio.wait_for(
                started.wait(),
                timeout=2
            )

            assert not stopped.is_set()

        assert stopped.is_set()

    asyncio.run(verify_lifespan())


# =========================================================
# Test 8: Real PostgreSQL cleanup integration
# =========================================================

def test_postgresql_cleanup(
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

    deleted_count = asyncio.run(
        maintenance.run_session_cleanup()
    )

    assert deleted_count == 1

    assert validate_session(expired_token) is None

    assert validate_session(valid_token) is not None

    with auth_session() as db:

        assert db.query(UserSession).count() == 1
