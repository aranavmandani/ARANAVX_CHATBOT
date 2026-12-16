
import pytest

from backend.config import (
    validate_config,
    APP_ENV,
    APP_ORIGIN,
    COOKIE_SECURE,
)


# =========================================================
# Valid configurations
# =========================================================

@pytest.mark.parametrize(
    "environment, origin, secure",
    [
        (
            "development",
            "http://localhost:8080",
            False
        ),
        (
            "testing",
            "http://localhost:8080",
            False
        ),
        (
            "production",
            "https://aranavx-chatbot.onrender.com",
            True
        ),
    ]
)
def test_valid_config(environment, origin, secure):

    validate_config(
        environment,
        origin,
        secure
    )


# =========================================================
# Invalid application environment
# =========================================================

def test_invalid_environment():

    with pytest.raises(RuntimeError):

        validate_config(
            "invalid",
            "http://localhost:8080",
            False
        )


# =========================================================
# Production HTTPS requirement
# =========================================================

def test_production_requires_https():

    with pytest.raises(
        RuntimeError,
        match="HTTPS"
    ):

        validate_config(
            "production",
            "http://aranavx-chatbot.onrender.com",
            True
        )


# =========================================================
# Production secure cookie requirement
# =========================================================

def test_production_requires_secure_cookies():

    with pytest.raises(
        RuntimeError,
        match="secure cookies"
    ):

        validate_config(
            "production",
            "https://aranavx-chatbot.onrender.com",
            False
        )


# =========================================================
# Production localhost rejection
# =========================================================

@pytest.mark.parametrize(
    "origin",
    [
        "https://localhost",
        "https://127.0.0.1",
        "https://[::1]",
    ]
)
def test_production_rejects_localhost(origin):

    with pytest.raises(
        RuntimeError,
        match="localhost"
    ):

        validate_config(
            "production",
            origin,
            True
        )


# =========================================================
# Invalid application origins
# =========================================================

@pytest.mark.parametrize(
    "origin",
    [
        "",
        "invalid-url",
        "ftp://example.com",
        "https://",
        "https://example.com/auth",
        "https://example.com?key=value",
        "https://example.com#section",
        "https://user:password@example.com",
    ]
)
def test_invalid_origin(origin):

    with pytest.raises(RuntimeError):

        validate_config(
            "development",
            origin,
            False
        )


# =========================================================
# Testing environment isolation
# =========================================================

def test_testing_environment():

    assert APP_ENV == "testing"

    assert APP_ORIGIN == "http://localhost:8080"

    assert COOKIE_SECURE is False
