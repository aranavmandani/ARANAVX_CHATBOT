
import pytest

from fastapi.testclient import TestClient

from backend import auth_api
from backend.auth_api import app
from backend.auth_database import UserSession
from backend.session_manager import (
    hash_token,
    validate_session,
)

from unittest.mock import AsyncMock

# =========================================================
# Configuration
# =========================================================

BASE_URL = "http://localhost:8080"

HEADERS = {
    "Origin": BASE_URL
}

COOKIE_NAME = "aranavx_session"

EMAIL = "user1@example.com"

PASSWORD = "password123"


# =========================================================
# Shared fixtures
# =========================================================

@pytest.fixture
def client(clean_database, monkeypatch):

    monkeypatch.setattr(
        "backend.maintenance.periodic_session_cleanup",
        AsyncMock()
    )

    auth_api.limiter.reset()

    try:

        with TestClient(
            app,
            base_url=BASE_URL
        ) as test_client:

            yield test_client

    finally:

        auth_api.limiter.reset()


@pytest.fixture
def registered_client(client, test_users):

    return client


@pytest.fixture
def logged_in_client(registered_client):

    response = registered_client.post(
        "/auth/login",
        json={
            "email": EMAIL,
            "password": PASSWORD,
            "remember_me": True
        },
        headers=HEADERS
    )

    assert response.status_code == 200

    return registered_client


# =========================================================
# Test 1: Health check
# =========================================================

def test_health_check(client):

    response = client.get("/auth/health")

    assert response.status_code == 200

    assert response.json()["status"] == "healthy"


# =========================================================
# Test 2: Successful signup
# =========================================================

def test_successful_signup(client):

    response = client.post(
        "/auth/signup",
        json={
            "email": "new@example.com",
            "password": "password123"
        },
        headers=HEADERS
    )

    assert response.status_code == 201

    assert response.json()["success"] is True


# =========================================================
# Test 3: Duplicate signup
# =========================================================

def test_duplicate_signup(registered_client):

    response = registered_client.post(
        "/auth/signup",
        json={
            "email": EMAIL,
            "password": PASSWORD
        },
        headers=HEADERS
    )

    assert response.status_code == 400

    assert "already exists" in (
        response.json()["detail"].lower()
    )


# =========================================================
# Test 4: Short password rejection
# =========================================================

def test_short_password(client):

    response = client.post(
        "/auth/signup",
        json={
            "email": "new@example.com",
            "password": "123"
        },
        headers=HEADERS
    )

    assert response.status_code == 400


# =========================================================
# Test 5: Successful login
# =========================================================

def test_successful_login(registered_client):

    response = registered_client.post(
        "/auth/login",
        json={
            "email": EMAIL,
            "password": PASSWORD
        },
        headers=HEADERS
    )

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True

    assert data["user"]["email"] == EMAIL

    assert "password_hash" not in data["user"]

    assert "token" not in data

    assert registered_client.cookies.get(
        COOKIE_NAME
    ) is not None


# =========================================================
# Test 6: Incorrect password
# =========================================================

def test_incorrect_password(registered_client):

    response = registered_client.post(
        "/auth/login",
        json={
            "email": EMAIL,
            "password": "wrongpassword"
        },
        headers=HEADERS
    )

    assert response.status_code == 401

    assert COOKIE_NAME not in response.cookies


# =========================================================
# Test 7: Nonexistent account
# =========================================================

def test_nonexistent_account(client):

    response = client.post(
        "/auth/login",
        json={
            "email": "unknown@example.com",
            "password": PASSWORD
        },
        headers=HEADERS
    )

    assert response.status_code == 401


# =========================================================
# Test 8: HttpOnly cookie
# =========================================================

def test_httponly_cookie(registered_client):

    response = registered_client.post(
        "/auth/login",
        json={
            "email": EMAIL,
            "password": PASSWORD
        },
        headers=HEADERS
    )

    cookie = response.headers["set-cookie"].lower()

    assert "httponly" in cookie

    assert "samesite=lax" in cookie

    assert "path=/" in cookie


# =========================================================
# Test 9: Remember Me enabled
# =========================================================

def test_remember_me_enabled(registered_client):

    response = registered_client.post(
        "/auth/login",
        json={
            "email": EMAIL,
            "password": PASSWORD,
            "remember_me": True
        },
        headers=HEADERS
    )

    assert response.status_code == 200

    cookie = response.headers["set-cookie"].lower()

    assert "max-age=2592000" in cookie


# =========================================================
# Test 10: Remember Me disabled
# =========================================================

def test_remember_me_disabled(registered_client):

    response = registered_client.post(
        "/auth/login",
        json={
            "email": EMAIL,
            "password": PASSWORD,
            "remember_me": False
        },
        headers=HEADERS
    )

    assert response.status_code == 200

    cookie = response.headers["set-cookie"].lower()

    assert "max-age=" not in cookie

    assert "expires=" not in cookie


# =========================================================
# Test 11: Production Secure cookie
# =========================================================

def test_secure_cookie(registered_client, monkeypatch):

    monkeypatch.setattr(
        auth_api,
        "COOKIE_SECURE",
        True
    )

    response = registered_client.post(
        "/auth/login",
        json={
            "email": EMAIL,
            "password": PASSWORD,
            "remember_me": True
        },
        headers=HEADERS
    )

    assert response.status_code == 200

    cookie = response.headers["set-cookie"].lower()

    attributes = {
        item.strip()
        for item in cookie.split(";")[1:]
    }

    assert "secure" in attributes

    assert "httponly" in attributes


# =========================================================
# Test 12: Authenticated user
# =========================================================

def test_authenticated_user(logged_in_client):

    response = logged_in_client.get("/auth/me")

    assert response.status_code == 200

    data = response.json()

    assert data["authenticated"] is True

    assert data["user"]["email"] == EMAIL

    assert data["user"]["id"] == 1


# =========================================================
# Test 13: Unauthorized user
# =========================================================

def test_unauthorized_user(client):

    response = client.get("/auth/me")

    assert response.status_code == 401


# =========================================================
# Test 14: Invalid session cookie
# =========================================================

def test_invalid_session_cookie(client):

    client.cookies.set(
        COOKIE_NAME,
        "a" * 43
    )

    response = client.get("/auth/me")

    assert response.status_code == 401


# =========================================================
# Test 15: Logout
# =========================================================

def test_logout(logged_in_client):

    response = logged_in_client.post(
        "/auth/logout",
        headers=HEADERS
    )

    assert response.status_code == 200

    assert response.json()["success"] is True

    assert logged_in_client.cookies.get(
        COOKIE_NAME
    ) is None

    response = logged_in_client.get("/auth/me")

    assert response.status_code == 401


# =========================================================
# Test 16: Logout revokes database session
# =========================================================

def test_logout_revokes_session(
    logged_in_client,
    auth_session
):

    token = logged_in_client.cookies.get(
        COOKIE_NAME
    )

    assert validate_session(token) is not None

    response = logged_in_client.post(
        "/auth/logout",
        headers=HEADERS
    )

    assert response.status_code == 200

    assert validate_session(token) is None

    with auth_session() as db:

        session = db.query(UserSession).filter(
            UserSession.token_hash == hash_token(token)
        ).first()

        assert session is None


# =========================================================
# Test 17: Revoked cookie cannot be reused
# =========================================================

def test_revoked_cookie_rejected(logged_in_client):

    token = logged_in_client.cookies.get(
        COOKIE_NAME
    )

    response = logged_in_client.post(
        "/auth/logout",
        headers=HEADERS
    )

    assert response.status_code == 200

    # Simulate replaying the old authentication cookie.
    logged_in_client.cookies.set(
        COOKIE_NAME,
        token
    )

    response = logged_in_client.get("/auth/me")

    assert response.status_code == 401


# =========================================================
# Test 18: Login rotates session token
# =========================================================

def test_login_rotates_session(logged_in_client):

    old_token = logged_in_client.cookies.get(
        COOKIE_NAME
    )

    response = logged_in_client.post(
        "/auth/login",
        json={
            "email": EMAIL,
            "password": PASSWORD,
            "remember_me": True
        },
        headers=HEADERS
    )

    assert response.status_code == 200

    new_token = logged_in_client.cookies.get(
        COOKIE_NAME
    )

    assert old_token != new_token

    assert validate_session(old_token) is None

    assert validate_session(new_token) is not None


# =========================================================
# Test 19: Cross-origin request rejection
# =========================================================

@pytest.mark.parametrize(
    "endpoint,payload",
    [
        (
            "/auth/signup",
            {
                "email": "new@example.com",
                "password": PASSWORD
            }
        ),
        (
            "/auth/login",
            {
                "email": EMAIL,
                "password": PASSWORD
            }
        ),
        (
            "/auth/logout",
            {}
        )
    ]
)
def test_cross_origin_rejected(
    registered_client,
    endpoint,
    payload
):

    response = registered_client.post(
        endpoint,
        json=payload,
        headers={
            "Origin": "https://untrusted.example"
        }
    )

    assert response.status_code == 403


# =========================================================
# Test 20: Missing Origin header
# =========================================================

def test_missing_origin_rejected(registered_client):

    response = registered_client.post(
        "/auth/login",
        json={
            "email": EMAIL,
            "password": PASSWORD
        }
    )

    assert response.status_code == 403


# =========================================================
# Test 21: Cross-origin logout preserves session
# =========================================================

def test_cross_origin_logout_preserves_session(
    logged_in_client
):

    response = logged_in_client.post(
        "/auth/logout",
        headers={
            "Origin": "https://untrusted.example"
        }
    )

    assert response.status_code == 403

    response = logged_in_client.get("/auth/me")

    assert response.status_code == 200


# =========================================================
# Test 22: Authentication page
# =========================================================

def test_authentication_page(client):

    response = client.get("/auth/page")

    assert response.status_code == 200

    assert "text/html" in (
        response.headers["content-type"]
    )

    assert response.headers["cache-control"] == (
        "no-store"
    )


# =========================================================
# Test 23: Logout page
# =========================================================

def test_logout_page(logged_in_client):

    response = logged_in_client.get(
        "/auth/logout-page"
    )

    assert response.status_code == 200

    assert "text/html" in (
        response.headers["content-type"]
    )

    assert response.headers["cache-control"] == (
        "no-store"
    )

    # Visiting the page must not revoke the session.
    response = logged_in_client.get("/auth/me")

    assert response.status_code == 200


# =========================================================
# Test 24: Authentication response cache protection
# =========================================================

def test_authentication_cache_control(logged_in_client):

    response = logged_in_client.get("/auth/me")

    assert response.status_code == 200

    assert response.headers["cache-control"] == (
        "no-store"
    )


# =========================================================
# Test 25: Persistent login in another client
# =========================================================

def test_persistent_login(logged_in_client):

    token = logged_in_client.cookies.get(
        COOKIE_NAME
    )

    with TestClient(
        app,
        base_url=BASE_URL
    ) as restored_client:

        restored_client.cookies.set(
            COOKIE_NAME,
            token
        )

        response = restored_client.get("/auth/me")

        assert response.status_code == 200

        assert response.json()["user"]["email"] == EMAIL


# =========================================================
# Test 26: Repeated logout
# =========================================================

def test_repeated_logout(logged_in_client):

    first_response = logged_in_client.post(
        "/auth/logout",
        headers=HEADERS
    )

    second_response = logged_in_client.post(
        "/auth/logout",
        headers=HEADERS
    )

    assert first_response.status_code == 200

    assert second_response.status_code == 200

    assert logged_in_client.get(
        "/auth/me"
    ).status_code == 401

def test_login_rate_limit(registered_client):

    for _ in range(5):

        response = registered_client.post(
            "/auth/login",
            json={
                "email": EMAIL,
                "password": "wrongpassword"
            },
            headers=HEADERS
        )

        assert response.status_code == 401

    response = registered_client.post(
        "/auth/login",
        json={
            "email": EMAIL,
            "password": "wrongpassword"
        },
        headers=HEADERS
    )

    assert response.status_code == 429
    
def test_signup_rate_limit(client):

    for i in range(3):

        response = client.post(
            "/auth/signup",
            json={
                "email": f"new{i}@example.com",
                "password": "password123"
            },
            headers=HEADERS
        )

        assert response.status_code == 201

    response = client.post(
        "/auth/signup",
        json={
            "email": "blocked@example.com",
            "password": "password123"
        },
        headers=HEADERS
    )

    assert response.status_code == 429

def test_valid_login_within_rate_limit(
    registered_client
):

    for _ in range(4):

        response = registered_client.post(
            "/auth/login",
            json={
                "email": EMAIL,
                "password": "wrongpassword"
            },
            headers=HEADERS
        )

        assert response.status_code == 401

    response = registered_client.post(
        "/auth/login",
        json={
            "email": EMAIL,
            "password": PASSWORD
        },
        headers=HEADERS
    )

    assert response.status_code == 200

def test_rate_limit_preserves_session(
    logged_in_client
):

    for _ in range(4):

        response = logged_in_client.post(
            "/auth/login",
            json={
                "email": EMAIL,
                "password": "wrongpassword"
            },
            headers=HEADERS
        )

        assert response.status_code == 401

    response = logged_in_client.post(
        "/auth/login",
        json={
            "email": EMAIL,
            "password": "wrongpassword"
        },
        headers=HEADERS
    )

    assert response.status_code == 429

    response = logged_in_client.get("/auth/me")

    assert response.status_code == 200


def test_signup_invalid_email(client):

    response = client.post(
        "/auth/signup",
        json={
            "email": "invalidemail",
            "password": "password123"
        },
        headers=HEADERS
    )

    assert response.status_code == 400


def test_signup_oversized_password(client):

    response = client.post(
        "/auth/signup",
        json={
            "email": "new@example.com",
            "password": "a" * 129
        },
        headers=HEADERS
    )

    assert response.status_code == 400


def test_login_invalid_email(client):

    response = client.post(
        "/auth/login",
        json={
            "email": "invalidemail",
            "password": "password123"
        },
        headers=HEADERS
    )

    assert response.status_code == 401


def test_login_database_failure(client, monkeypatch):

    from sqlalchemy.exc import SQLAlchemyError

    def failing_login(*args, **kwargs):

        raise SQLAlchemyError(
            "Sensitive database information"
        )

    monkeypatch.setattr(
        auth_api,
        "login_user",
        failing_login
    )

    response = client.post(
        "/auth/login",
        json={
            "email": EMAIL,
            "password": PASSWORD
        },
        headers=HEADERS
    )

    assert response.status_code == 503

    assert "Sensitive database information" not in (
        response.text
    )


def test_signup_database_failure(client, monkeypatch):

    from sqlalchemy.exc import SQLAlchemyError

    def failing_signup(*args, **kwargs):

        raise SQLAlchemyError(
            "Sensitive database information"
        )

    monkeypatch.setattr(
        auth_api,
        "signup_user",
        failing_signup
    )

    response = client.post(
        "/auth/signup",
        json={
            "email": "new@example.com",
            "password": PASSWORD
        },
        headers=HEADERS
    )

    assert response.status_code == 503

    assert "Sensitive database information" not in (
        response.text
    )


def test_invalid_login_request(client):

    response = client.post(
        "/auth/login",
        json={
            "password": PASSWORD
        },
        headers=HEADERS
    )

    assert response.status_code == 422

    assert response.json()["detail"] == (
        "Invalid request data."
    )

    assert PASSWORD not in response.text
