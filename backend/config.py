
import os

from urllib.parse import urlsplit
from dotenv import load_dotenv


load_dotenv()


VALID_ENVIRONMENTS = {
    "development",
    "testing",
    "production",
}


def validate_config(
    app_env,
    app_origin,
    cookie_secure
):

    if app_env not in VALID_ENVIRONMENTS:

        raise RuntimeError(
            "Invalid application environment."
        )

    origin = urlsplit(app_origin)

    if (
        origin.scheme not in {"http", "https"}
        or not origin.hostname
        or origin.username is not None
        or origin.password is not None
        or origin.path not in {"", "/"}
        or origin.query
        or origin.fragment
    ):

        raise RuntimeError(
            "Invalid APP_ORIGIN configuration."
        )

    if app_env == "production":

        if origin.scheme != "https":

            raise RuntimeError(
                "Production requires an HTTPS origin."
            )

        if not cookie_secure:

            raise RuntimeError(
                "Production requires secure cookies."
            )

        if origin.hostname in {
            "localhost",
            "127.0.0.1",
            "::1",
        }:

            raise RuntimeError(
                "Production cannot use a localhost origin."
            )


# =========================================================
# Application settings
# =========================================================

APP_ENV = os.getenv(
    "APP_ENV",
    "development"
).strip().lower()


APP_ORIGIN = os.getenv(
    "APP_ORIGIN",
    "http://localhost:8080"
).strip().rstrip("/")


COOKIE_SECURE_VALUE = os.getenv(
    "COOKIE_SECURE",
    "true"
).strip().lower()


if COOKIE_SECURE_VALUE not in {"true", "false"}:

    raise RuntimeError(
        "COOKIE_SECURE must be true or false."
    )


COOKIE_SECURE = COOKIE_SECURE_VALUE == "true"


# Validate settings during application startup.
validate_config(
    APP_ENV,
    APP_ORIGIN,
    COOKIE_SECURE
)
