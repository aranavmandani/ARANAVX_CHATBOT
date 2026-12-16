
import logging

from fastapi import Request, FastAPI

from fastapi.responses import JSONResponse

from fastapi.exceptions import RequestValidationError

from sqlalchemy.exc import SQLAlchemyError


logger = logging.getLogger(__name__)


# =========================================================
# Database error handler
# =========================================================

async def database_error_handler(
    request: Request,
    exc: SQLAlchemyError
):

    logger.error(
        "Authentication database error: %s",
        type(exc).__name__
    )

    return JSONResponse(
        status_code=503,
        content={
            "detail": (
                "Authentication service temporarily "
                "unavailable. Please try again later."
            )
        },
        headers={
            "Cache-Control": "no-store"
        }
    )


# =========================================================
# Request validation error handler
# =========================================================

async def validation_error_handler(
    request: Request,
    exc: RequestValidationError
):

    logger.warning(
        "Invalid authentication request data."
    )

    return JSONResponse(
        status_code=422,
        content={
            "detail": "Invalid request data."
        },
        headers={
            "Cache-Control": "no-store"
        }
    )


# =========================================================
# Unexpected error handler
# =========================================================

async def unexpected_error_handler(
    request: Request,
    exc: Exception
):

    logger.error(
        "Unexpected authentication error: %s",
        type(exc).__name__
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": (
                "An unexpected error occurred. "
                "Please try again later."
            )
        },
        headers={
            "Cache-Control": "no-store"
        }
    )


# =========================================================
# Register authentication error handlers
# =========================================================

def register_auth_error_handlers(app: FastAPI):

    app.add_exception_handler(
        SQLAlchemyError,
        database_error_handler
    )

    app.add_exception_handler(
        RequestValidationError,
        validation_error_handler
    )

    app.add_exception_handler(
        Exception,
        unexpected_error_handler
    )
