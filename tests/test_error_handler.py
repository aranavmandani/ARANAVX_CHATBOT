
import pytest

from backend.error_handler import handle_api_error


class MockAPIError(Exception):

    def __init__(self, status_code):
        self.status_code = status_code


@pytest.mark.parametrize(
    "status_code, expected",
    [
        (400, "could not process"),
        (401, "authentication"),
        (403, "not currently accessible"),
        (404, "currently unavailable"),
        (413, "too large"),
        (429, "usage limit"),
        (500, "temporarily unavailable"),
        (503, "temporarily unavailable"),
    ]
)
def test_api_errors(status_code, expected):

    error = MockAPIError(status_code)

    result = handle_api_error(error)

    assert expected in result.lower()


def test_timeout_error():

    result = handle_api_error(
        TimeoutError()
    )

    assert "too long" in result.lower()


def test_connection_error():

    result = handle_api_error(
        ConnectionError()
    )

    assert "unable to connect" in result.lower()


def test_unknown_error():

    result = handle_api_error(
        ValueError("Sensitive internal information")
    )

    assert "something went wrong" in result.lower()


def test_sensitive_information_not_exposed():

    secret = "private-api-key-123"

    result = handle_api_error(
        Exception(secret)
    )

    assert secret not in result
