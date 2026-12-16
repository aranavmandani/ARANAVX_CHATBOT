
from getpass import getpass

from backend.auth import login_user

from backend.session_manager import (
    create_session,
    validate_session,
    revoke_session
)


email = input("Enter test account email: ")
password = getpass("Enter password: ")

user = login_user(email, password)

if user is None:
    raise SystemExit("Invalid credentials")

print("Login successful")

token = create_session(user["id"])

try:
    print("Session created successfully")

    restored_user = validate_session(token)

    assert restored_user == user
    print("Session validation successful")

    assert validate_session("invalid_token") is None
    print("Invalid token rejected successfully")

finally:
    revoke_session(token)

assert validate_session(token) is None
print("Session revoked successfully")

print("\nAll session tests passed!")
