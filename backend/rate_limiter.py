
from slowapi import Limiter
from slowapi.util import get_remote_address


LOGIN_RATE_LIMIT = "5/minute"

SIGNUP_RATE_LIMIT = "3/minute"


limiter = Limiter(
    key_func=get_remote_address,
    storage_uri="memory://"
)
