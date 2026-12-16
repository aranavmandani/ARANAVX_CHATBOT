
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

database_url = os.getenv("DATABASE_URL")

if not database_url:
    raise ValueError("DATABASE_URL is missing from .env")

try:
    with psycopg.connect(database_url, connect_timeout=15) as connection:
        with connection.cursor() as cursor:

            cursor.execute("SELECT version();")
            version = cursor.fetchone()

            cursor.execute("SELECT current_database();")
            database = cursor.fetchone()

            cursor.execute("SELECT 1;")
            result = cursor.fetchone()

            print("Database connection successful!")
            print("PostgreSQL Version:", version[0])
            print("Database Name:", database[0])
            print("Test Query Result:", result[0])

except psycopg.Error as error:
    print("Database connection failed!")
    print("Error Type:", type(error).__name__)
    raise SystemExit(1)
