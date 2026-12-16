
import os
from pathlib import Path
from fastapi.responses import FileResponse

from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel
from dotenv import load_dotenv

from backend.config import (
    APP_ORIGIN,
    COOKIE_SECURE,
)

from backend.auth_error_handler import (
    register_auth_error_handlers
)

from backend.auth import signup_user, login_user

from backend.session_manager import (
    create_session,
    validate_session,
    revoke_session,
    SESSION_DURATION_DAYS
)

from backend.maintenance import lifespan

from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from backend.rate_limiter import (
    limiter,
    LOGIN_RATE_LIMIT,
    SIGNUP_RATE_LIMIT,
)

load_dotenv()

app = FastAPI(
    title="ARANAVX Authentication API",
    version="1.0.0",
    lifespan=lifespan
)

register_auth_error_handlers(app)

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

COOKIE_NAME = "aranavx_session"

COOKIE_MAX_AGE = SESSION_DURATION_DAYS * 24 * 60 * 60

AUTH_PAGE = (
    Path(__file__).resolve().parent.parent
    / "frontend"
    / "templates"
    / "auth.html"
)

LOGOUT_PAGE = (
    Path(__file__).resolve().parent.parent
    / "frontend"
    / "templates"
    / "logout.html"
)

class SignupRequest(BaseModel):
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str
    remember_me: bool = False


def verify_origin(request: Request):
    """Reject cross-origin authentication requests."""

    if request.headers.get("origin") != APP_ORIGIN:
        raise HTTPException(
            status_code=403,
            detail="Request origin not allowed."
        )


@app.get("/auth/health")
def health_check():

    return {
        "status": "healthy",
        "service": "ARANAVX Authentication API"
    }


@app.post("/auth/signup", status_code=201)
@limiter.limit(SIGNUP_RATE_LIMIT)
def signup(data: SignupRequest, request: Request):

    verify_origin(request)

    success, message = signup_user(
        data.email,
        data.password
    )

    if not success:
        raise HTTPException(
            status_code=400,
            detail=message
        )

    return {
        "success": True,
        "message": message
    }


@app.post("/auth/login")
@limiter.limit(LOGIN_RATE_LIMIT)
def login(
    data: LoginRequest,
    request: Request,
    response: Response
):

    verify_origin(request)

    user = login_user(
        data.email,
        data.password
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    # Revoke any previous session in this browser.
    old_token = request.cookies.get(COOKIE_NAME)

    if old_token:
        revoke_session(old_token)

    # Generate a new session token.
    token = create_session(user["id"])

    # Store the token in an HttpOnly cookie.
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=(
            COOKIE_MAX_AGE
            if data.remember_me
            else None
        ),
        path="/"
    )

    response.headers["Cache-Control"] = "no-store"

    return {
        "success": True,
        "message": "Login successful.",
        "user": user
    }


@app.get("/auth/me")
def get_current_user(
    request: Request,
    response: Response
):

    token = request.cookies.get(COOKIE_NAME)

    user = validate_session(token)

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required."
        )

    response.headers["Cache-Control"] = "no-store"

    return {
        "authenticated": True,
        "user": user
    }


@app.post("/auth/logout")
def logout(
    request: Request,
    response: Response
):

    verify_origin(request)

    token = request.cookies.get(COOKIE_NAME)

    if token:
        revoke_session(token)

    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax"
    )

    response.headers["Cache-Control"] = "no-store"

    return {
        "success": True,
        "message": "Logout successful."
    }

@app.get("/auth/page")
def authentication_page():

    return FileResponse(
        AUTH_PAGE,
        media_type="text/html",
        headers={
            "Cache-Control": "no-store"
        }
    )
    
@app.get("/auth/logout-page")
def logout_page():

    return FileResponse(
        LOGOUT_PAGE,
        media_type="text/html",
        headers={
            "Cache-Control": "no-store"
        }
    )