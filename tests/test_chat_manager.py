import pytest

from backend.chat_manager import ChatManager


@pytest.fixture
def manager(test_database, monkeypatch):

    monkeypatch.setattr(
        "backend.chat_manager.Database",
        lambda: test_database
    )

    return ChatManager(user_id=1)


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
    
def test_restore_chats_new_manager(manager):

    chat = manager.create_chat("Persistent Chat")

    manager.save_user_message("What is AI?")

    manager.save_ai_message(
        "AI stands for Artificial Intelligence."
    )

    restored_manager = ChatManager(user_id=1)

    restored_manager.load_chats()

    restored_chat = restored_manager.get_current_chat()

    assert restored_chat is not None

    assert restored_chat.id == chat.id

    assert restored_chat.title == "Persistent Chat"

    messages = restored_chat.history.get_messages()

    assert len(messages) == 2

    assert messages[0].content == "What is AI?"

    assert messages[1].content == (
        "AI stands for Artificial Intelligence."
    )

def test_multiple_user_isolation(manager):

    first_chat = manager.create_chat("User 1 Chat")

    manager.save_user_message("Private user 1 message")

    second_manager = ChatManager(user_id=2)

    second_chat = second_manager.create_chat(
        "User 2 Chat"
    )

    second_manager.save_user_message(
        "Private user 2 message"
    )

    manager.load_chats()

    second_manager.load_chats()

    assert set(manager.chats) == {first_chat.id}

    assert set(second_manager.chats) == {second_chat.id}

    assert second_chat.id not in manager.chats

    assert first_chat.id not in second_manager.chats

def test_unauthorized_chat_switch(manager):

    first_chat = manager.create_chat("User 1 Chat")

    second_manager = ChatManager(user_id=2)

    second_chat = second_manager.create_chat(
        "User 2 Chat"
    )

    manager.switch_chat(second_chat.id)

    assert manager.current_chat_id == first_chat.id

    assert manager.get_current_chat() == first_chat
    
def test_renamed_chat_persistence(manager):

    chat = manager.create_chat("Original Title")

    manager.rename_chat(
        chat.id,
        "Updated Title"
    )

    restored_manager = ChatManager(user_id=1)

    restored_manager.load_chats()

    assert restored_manager.chats[chat.id].title == (
        "Updated Title"
    )
    
def test_deleted_chat_not_restored(manager):

    chat = manager.create_chat("Delete This Chat")

    manager.save_user_message("Temporary message")

    manager.delete_chat(chat.id)

    restored_manager = ChatManager(user_id=1)

    restored_manager.load_chats()

    assert chat.id not in restored_manager.chats

    assert restored_manager.get_current_chat() is None

    assert restored_manager.db.get_messages(
        chat.id,
        user_id=1
    ) == []
