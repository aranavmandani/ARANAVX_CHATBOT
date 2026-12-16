
import asyncio
import logging

from contextlib import asynccontextmanager, suppress

from backend.session_manager import (
    cleanup_expired_sessions
)


logger = logging.getLogger(__name__)


CLEANUP_INTERVAL_SECONDS = 24 * 60 * 60


# =========================================================
# Execute session cleanup
# =========================================================

async def run_session_cleanup():

    try:

        deleted_count = await asyncio.to_thread(
            cleanup_expired_sessions
        )

        logger.info(
            "Expired session cleanup completed. "
            "Deleted sessions: %s",
            deleted_count
        )

        return deleted_count

    except Exception as error:

        logger.error(
            "Session cleanup failed: %s",
            type(error).__name__
        )

        return None


# =========================================================
# Periodic maintenance task
# =========================================================

async def periodic_session_cleanup():

    while True:

        await run_session_cleanup()

        await asyncio.sleep(
            CLEANUP_INTERVAL_SECONDS
        )


# =========================================================
# FastAPI lifespan
# =========================================================

@asynccontextmanager
async def lifespan(app):

    cleanup_task = asyncio.create_task(
        periodic_session_cleanup()
    )

    try:

        yield

    finally:

        cleanup_task.cancel()

        with suppress(asyncio.CancelledError):

            await cleanup_task
