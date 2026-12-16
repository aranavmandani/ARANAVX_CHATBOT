
import os

from sqlalchemy import text
from sqlalchemy.engine import make_url


def test_environment_configuration():

    url = make_url(os.environ["DATABASE_URL"])

    assert url.host == "127.0.0.1"
    assert url.database == "aranavx_test"
    assert url.username == "aranavx_test_user"


def test_database_connection(test_engine):

    with test_engine.connect() as connection:

        result = connection.execute(
            text("SELECT 1")
        ).scalar_one()

        assert result == 1


def test_database_tables(test_engine):

    from sqlalchemy import inspect

    tables = inspect(test_engine).get_table_names()

    assert "users" in tables
    assert "user_sessions" in tables
    assert "conversations" in tables
    assert "messages" in tables


def test_temporary_users(test_users, auth_session):

    from backend.auth_database import User

    with auth_session() as session:

        users = session.query(User).all()

        assert len(users) == 2

        assert {user.id for user in users} == {1, 2}


def test_database_cleanup(clean_database):

    with clean_database.connect() as connection:

        count = connection.execute(
            text("SELECT COUNT(*) FROM users")
        ).scalar_one()

        assert count == 0


def test_conversation_database(test_database):

    test_database.save_conversation(
        "test-chat-1",
        "Testing Chat",
        user_id=1
    )

    conversations = test_database.get_conversations(
        user_id=1
    )

    assert conversations == [
        ("test-chat-1", "Testing Chat")
    ]
