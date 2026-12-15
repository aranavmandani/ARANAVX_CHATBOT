
import logging

from groq import (
    RateLimitError,
    AuthenticationError,
    APIConnectionError,
    APITimeoutError,
    BadRequestError,
    InternalServerError,
    PermissionDeniedError,
    NotFoundError,
)


logger = logging.getLogger(__name__)


def handle_api_error(error: Exception) -> str:
    """Convert technical API errors into user-friendly messages."""

    # Log the error type without exposing credentials
    # or private request contents.
    logger.error(
        "AI request failed: %s",
        type(error).__name__
    )

    status_code = getattr(error, "status_code", None)

    # Rate limit errors
    if isinstance(error, RateLimitError) or status_code == 429:
        return (
            "The AI service is currently busy or has reached "
            "its usage limit. Please wait a moment and try again."
        )

    # Invalid API key
    if isinstance(error, AuthenticationError) or status_code == 401:
        return (
            "The AI service is currently unavailable due to "
            "an authentication issue. Please contact the administrator."
        )

    # Request too large
    if status_code == 413:
        return (
            "Your request is too large for the AI service. "
            "Please shorten your question or start a new conversation."
        )

    # Request timeout
    if isinstance(error, (APITimeoutError, TimeoutError)):
        return (
            "The AI service took too long to respond. "
            "Please try again."
        )

    # Network connection errors
    if isinstance(error, (APIConnectionError, ConnectionError)):
        return (
            "Unable to connect to the AI service. "
            "Please try again later."
        )

    # Permission errors
    if isinstance(error, PermissionDeniedError) or status_code == 403:
        return (
            "The requested AI service is not currently accessible."
        )

    # Model or resource not found
    if isinstance(error, NotFoundError) or status_code == 404:
        return (
            "The requested AI model or resource is currently unavailable."
        )

    # Invalid requests
    if isinstance(error, BadRequestError) or status_code == 400:
        return (
            "The AI service could not process your request. "
            "Please try rephrasing your question."
        )

    # Server errors
    if isinstance(error, InternalServerError) or (
        isinstance(status_code, int) and status_code >= 500
    ):
        return (
            "The AI service is temporarily unavailable. "
            "Please try again later."
        )

    # Unexpected errors
    return (
        "Something went wrong while generating your response. "
        "Please try again."
    )
