
import pytest

from sqlalchemy import text
from backend.database import Database


# =========================================================
# Database fixture
# =========================================================

@pytest.fixture
def db(test_database):

    test_database.save_conversation(
        "chat-1",
        "First Chat",
        user_id=1
    )

    return test_database


# =========================================================
# Conversation creation
# =========================================================

def test_conversation_creation(db):

    assert db.get_conversations(
        user_id=1
    ) == [
        ("chat-1", "First Chat")
    ]


# =========================================================
# Message persistence
# =========================================================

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


# =========================================================
# User data isolation
# =========================================================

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


# =========================================================
# Unauthorized ownership change
# =========================================================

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


# =========================================================
# Rename conversation
# =========================================================

def test_rename_conversation(db):

    # Unauthorized rename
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

    # Authorized rename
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


# =========================================================
# Delete conversation and cascade messages
# =========================================================

def test_delete_conversation(db, test_engine):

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

    # Verify cascade deletion directly in PostgreSQL.
    with test_engine.connect() as connection:

        count = connection.execute(
            text(
                """
                SELECT COUNT(*)
                FROM messages
                WHERE conversation_id = :chat_id
                """
            ),
            {"chat_id": "chat-1"}
        ).scalar_one()

    assert count == 0


# =========================================================
# NEW TEST: Conversation upsert
# =========================================================

def test_conversation_upsert(db):

    db.save_conversation(
        "chat-1",
        "Updated Title",
        user_id=1
    )

    conversations = db.get_conversations(
        user_id=1
    )

    assert conversations == [
        ("chat-1", "Updated Title")
    ]


# =========================================================
# NEW TEST: Message ordering
# =========================================================

def test_message_ordering(db):

    expected_messages = [
        ("user", "What is AI?"),
        ("assistant", "Artificial Intelligence"),
        ("user", "Explain machine learning"),
        ("assistant", "Machine learning is a subset of AI")
    ]

    for role, content in expected_messages:

        db.save_message(
            "chat-1",
            role,
            content,
            user_id=1
        )

    assert db.get_messages(
        "chat-1",
        user_id=1
    ) == expected_messages


# =========================================================
# NEW TEST: Persistence across database instances
# =========================================================

def test_persistence_across_instances(db, test_engine):

    db.save_message(
        "chat-1",
        "user",
        "Persistent message",
        user_id=1
    )

    # Create a new Database instance.
    restored_db = Database(
        db_engine=test_engine
    )

    assert restored_db.get_conversations(
        user_id=1
    ) == [
        ("chat-1", "First Chat")
    ]

    assert restored_db.get_messages(
        "chat-1",
        user_id=1
    ) == [
        ("user", "Persistent message")
    ]


# =========================================================
# NEW TEST: Multiple user conversations
# =========================================================

def test_multiple_user_conversations(db):

    db.save_conversation(
        "chat-2",
        "Second User Chat",
        user_id=2
    )

    db.save_message(
        "chat-1",
        "user",
        "User 1 private message",
        user_id=1
    )

    db.save_message(
        "chat-2",
        "user",
        "User 2 private message",
        user_id=2
    )

    assert db.get_conversations(
        user_id=1
    ) == [
        ("chat-1", "First Chat")
    ]

    assert db.get_conversations(
        user_id=2
    ) == [
        ("chat-2", "Second User Chat")
    ]

    assert db.get_messages(
        "chat-1",
        user_id=2
    ) == []

    assert db.get_messages(
        "chat-2",
        user_id=1
    ) == []

    assert db.get_messages(
        "chat-1",
        user_id=1
    ) == [
        ("user", "User 1 private message")
    ]

    assert db.get_messages(
        "chat-2",
        user_id=2
    ) == [
        ("user", "User 2 private message")
    ]


def test_cross_user_message_read(db):

    db.save_message(
        "chat-1",
        "user",
        "Private message",
        user_id=1
    )

    messages = db.get_messages(
        "chat-1",
        user_id=2
    )

    assert messages == []


def test_cross_user_message_write(db):

    with pytest.raises(PermissionError):

        db.save_message(
            "chat-1",
            "user",
            "Unauthorized message",
            user_id=2
        )

    assert db.get_messages(
        "chat-1",
        user_id=1
    ) == []


def test_cross_user_conversation_overwrite(db):

    with pytest.raises(PermissionError):

        db.save_conversation(
            "chat-1",
            "Unauthorized title",
            user_id=2
        )

    conversations = db.get_conversations(
        user_id=1
    )

    assert ("chat-1", "First Chat") in conversations


def test_cross_user_conversation_rename(db):

    db.rename_conversation(
        "chat-1",
        "Unauthorized title",
        user_id=2
    )

    conversations = db.get_conversations(
        user_id=1
    )

    assert ("chat-1", "First Chat") in conversations


def test_cross_user_conversation_delete(db):

    db.delete_conversation(
        "chat-1",
        user_id=2
    )

    assert db.owns_conversation(
        "chat-1",
        1
    ) is True
