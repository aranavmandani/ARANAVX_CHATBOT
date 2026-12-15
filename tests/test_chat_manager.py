
import pytest

from backend.chat_manager import ChatManager
from backend.database import Database


@pytest.fixture
def manager(tmp_path, monkeypatch):

    database = Database(
        str(tmp_path / "test_manager.db")
    )

    monkeypatch.setattr(
        "backend.chat_manager.Database",
        lambda: database
    )

    manager = ChatManager(user_id=1)

    yield manager

    database.connection.close()


def test_initial_state(manager):

    assert manager.user_id == 1
    assert manager.chats == {}
    assert manager.current_chat_id is None
    assert manager.get_current_chat() is None


def test_create_chat(manager):

    chat = manager.create_chat()

    assert chat.title == "New Chat"
    assert chat.id in manager.chats
    assert manager.current_chat_id == chat.id


def test_create_custom_title(manager):

    chat = manager.create_chat("Machine Learning")

    assert chat.title == "Machine Learning"

    assert manager.db.get_conversations(1) == [
        (chat.id, "Machine Learning")
    ]


def test_unique_chat_ids(manager):

    first = manager.create_chat()
    second = manager.create_chat()

    assert first.id != second.id


def test_switch_chat(manager):

    first = manager.create_chat()
    second = manager.create_chat()

    manager.switch_chat(first.id)

    assert manager.get_current_chat() == first


def test_switch_invalid_chat(manager):

    chat = manager.create_chat()

    manager.switch_chat("invalid-id")

    assert manager.current_chat_id == chat.id


def test_save_user_message(manager):

    chat = manager.create_chat()

    manager.save_user_message("Hello")

    assert manager.db.get_messages(
        chat.id, 1
    ) == [
        ("user", "Hello")
    ]


def test_save_ai_message(manager):

    chat = manager.create_chat()

    manager.save_ai_message("Hello user")

    assert manager.db.get_messages(
        chat.id, 1
    ) == [
        ("assistant", "Hello user")
    ]


def test_load_chats(manager):

    chat = manager.create_chat("Test Chat")

    manager.save_user_message("Hello")
    manager.save_ai_message("Hi!")

    manager.chats.clear()
    manager.current_chat_id = None

    manager.load_chats()

    restored_chat = manager.get_current_chat()

    assert restored_chat.id == chat.id
    assert restored_chat.title == "Test Chat"

    messages = restored_chat.history.get_messages()

    assert len(messages) == 2
    assert messages[0].content == "Hello"
    assert messages[1].content == "Hi!"


def test_load_empty_chats(manager):

    manager.load_chats()

    assert manager.current_chat_id is None
    assert manager.chats == {}


def test_delete_active_chat(manager):

    first = manager.create_chat()
    second = manager.create_chat()

    manager.delete_chat(second.id)

    assert second.id not in manager.chats
    assert manager.current_chat_id == first.id

    assert manager.db.get_conversations(1) == [
        (first.id, first.title)
    ]


def test_delete_last_chat(manager):

    chat = manager.create_chat()

    manager.delete_chat(chat.id)

    assert manager.chats == {}
    assert manager.current_chat_id is None


def test_delete_invalid_chat(manager):

    manager.delete_chat("invalid-id")

    assert manager.chats == {}


def test_rename_chat(manager):

    chat = manager.create_chat()

    manager.rename_chat(
        chat.id,
        "Updated Title"
    )

    assert chat.title == "Updated Title"

    assert manager.db.get_conversations(1) == [
        (chat.id, "Updated Title")
    ]


def test_rename_invalid_chat(manager):

    manager.rename_chat(
        "invalid-id",
        "Updated Title"
    )

    assert manager.chats == {}
