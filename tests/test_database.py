
import pytest

from backend.database import Database


@pytest.fixture
def db(tmp_path):

    database = Database(
        str(tmp_path / "test_database.db")
    )

    database.save_conversation(
        "chat-1",
        "First Chat",
        user_id=1
    )

    yield database

    database.connection.close()


def test_conversation_creation(db):

    assert db.get_conversations(
        user_id=1
    ) == [
        ("chat-1", "First Chat")
    ]


def test_message_persistence(db):

    db.save_message(
        "chat-1",
        "user",
        "Hello",
        user_id=1
    )

    assert db.get_messages(
        "chat-1",
        user_id=1
    ) == [
        ("user", "Hello")
    ]


def test_user_data_isolation(db):

    db.save_message(
        "chat-1",
        "user",
        "Private message",
        user_id=1
    )

    assert db.get_conversations(
        user_id=2
    ) == []

    assert db.get_messages(
        "chat-1",
        user_id=2
    ) == []

    with pytest.raises(PermissionError):

        db.save_message(
            "chat-1",
            "user",
            "Unauthorized message",
            user_id=2
        )


def test_unauthorized_ownership_change(db):

    with pytest.raises(PermissionError):

        db.save_conversation(
            "chat-1",
            "Unauthorized title",
            user_id=2
        )

    assert db.get_conversations(
        user_id=1
    ) == [
        ("chat-1", "First Chat")
    ]


def test_rename_conversation(db):

    db.rename_conversation(
        "chat-1",
        "Unauthorized title",
        user_id=2
    )

    assert db.get_conversations(
        user_id=1
    ) == [
        ("chat-1", "First Chat")
    ]

    db.rename_conversation(
        "chat-1",
        "Updated Chat",
        user_id=1
    )

    assert db.get_conversations(
        user_id=1
    ) == [
        ("chat-1", "Updated Chat")
    ]


def test_delete_conversation(db):

    db.save_message(
        "chat-1",
        "user",
        "Hello",
        user_id=1
    )

    # Unauthorized deletion
    db.delete_conversation(
        "chat-1",
        user_id=2
    )

    assert len(
        db.get_conversations(user_id=1)
    ) == 1

    assert len(
        db.get_messages("chat-1", user_id=1)
    ) == 1

    # Authorized deletion
    db.delete_conversation(
        "chat-1",
        user_id=1
    )

    assert db.get_conversations(
        user_id=1
    ) == []

    assert db.get_messages(
        "chat-1",
        user_id=1
    ) == []

    count = db.connection.execute(
        """
        SELECT COUNT(*)
        FROM messages
        WHERE conversation_id = ?
        """,
        ("chat-1",)
    ).fetchone()[0]

    assert count == 0
