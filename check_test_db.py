
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url


env_path = Path(__file__).resolve().parent / ".env.test"

config = dotenv_values(env_path)

database_url = config.get("DATABASE_URL")

if not database_url:
    raise ValueError("Test DATABASE_URL is missing.")

url = make_url(database_url)

# Safety checks: never connect to the production database.
if (
    url.drivername != "postgresql+psycopg"
    or url.host != "127.0.0.1"
    or url.port != 5432
    or url.database != "aranavx_test"
    or url.username != "aranavx_test_user"
    or url.query
):
    raise RuntimeError("Unsafe test database configuration.")

engine = create_engine(
    url,
    connect_args={"connect_timeout": 5}
)

try:
    with engine.connect() as connection:

        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

        database_user = connection.execute(
            text("SELECT current_user")
        ).scalar_one()

        version = connection.execute(
            text("SELECT version()")
        ).scalar_one()

        print("Database:", database_name)
        print("User:", database_user)
        print("Version:", version)

        assert database_name == "aranavx_test"
        assert database_user == "aranavx_test_user"

        print("\nTest database connected successfully!")

finally:
    engine.dispose()
