
import logging

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from pydantic import BaseModel

from sqlalchemy.exc import (
    SQLAlchemyError,
    OperationalError,
)

from backend.auth_error_handler import (
    register_auth_error_handlers
)


# =========================================================
# Testing application
# =========================================================

class LoginData(BaseModel):

    email: str
    password: str


@pytest.fixture
def error_client():

    app = FastAPI()

    register_auth_error_handlers(app)

    @app.get("/database-error")
    def database_error():

        raise SQLAlchemyError(
            "Sensitive database information"
        )

    @app.get("/connection-error")
    def connection_error():

        raise OperationalError(
            "SELECT * FROM users",
            {},
            Exception("Sensitive database credentials")
        )

    @app.get("/unexpected-error")
    def unexpected_error():

        raise RuntimeError(
            "Sensitive internal information"
        )

    @app.post("/validation-error")
    def validation_error(data: LoginData):

        return {"success": True}

    @app.get("/success")
    def success():

        return {"success": True}

    with TestClient(
        app,
        raise_server_exceptions=False
    ) as client:

        yield client


# =========================================================
# Test 1: Database error response
# =========================================================

def test_database_error(error_client):

    response = error_client.get("/database-error")

    assert response.status_code == 503

    assert "temporarily unavailable" in (
        response.json()["detail"]
    )


# =========================================================
# Test 2: Database information protection
# =========================================================

def test_database_error_information_hidden(
    error_client
):

    response = error_client.get("/connection-error")

    assert response.status_code == 503

    assert "SELECT" not in response.text

    assert "credentials" not in response.text

    assert "OperationalError" not in response.text


# =========================================================
# Test 3: Unexpected server error
# =========================================================

def test_unexpected_error(error_client):

    response = error_client.get("/unexpected-error")

    assert response.status_code == 500

    assert "unexpected error" in (
        response.json()["detail"]
    )


# =========================================================
# Test 4: Internal error information protection
# =========================================================

def test_internal_information_hidden(error_client):

    response = error_client.get("/unexpected-error")

    assert "Sensitive internal information" not in (
        response.text
    )

    assert "RuntimeError" not in response.text


# =========================================================
# Test 5: Invalid request data
# =========================================================

def test_invalid_request_data(error_client):

    response = error_client.post(
        "/validation-error",
        json={
            "email": "test@example.com"
        }
    )

    assert response.status_code == 422

    assert response.json() == {
        "detail": "Invalid request data."
    }


# =========================================================
# Test 6: Password information protection
# =========================================================

def test_validation_hides_password(error_client):

    response = error_client.post(
        "/validation-error",
        json={
            "password": "private-password123"
        }
    )

    assert response.status_code == 422

    assert "private-password123" not in response.text


# =========================================================
# Test 7: Error response cache protection
# =========================================================

@pytest.mark.parametrize(
    "endpoint",
    [
        "/database-error",
        "/connection-error",
        "/unexpected-error",
    ]
)
def test_error_cache_control(error_client, endpoint):

    response = error_client.get(endpoint)

    assert response.headers["cache-control"] == (
        "no-store"
    )


# =========================================================
# Test 8: Safe database error logging
# =========================================================

def test_database_error_logging(error_client, caplog):

    with caplog.at_level(
        logging.ERROR,
        logger="backend.auth_error_handler"
    ):

        error_client.get("/connection-error")

    records = [
        record.getMessage()
        for record in caplog.records
        if record.name == "backend.auth_error_handler"
    ]

    logs = " ".join(records)

    assert "OperationalError" in logs

    assert "Sensitive database credentials" not in logs

    assert "SELECT" not in logs


# =========================================================
# Test 9: Normal requests remain unaffected
# =========================================================

def test_successful_request(error_client):

    response = error_client.get("/success")

    assert response.status_code == 200

    assert response.json()["success"] is True
