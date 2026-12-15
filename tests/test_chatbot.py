
import pytest

from types import SimpleNamespace
from unittest.mock import MagicMock

from backend.chatbot import ChatBot
from backend.chat import Chat
from backend.database import Database


@pytest.fixture
def bot(tmp_path, monkeypatch):

    database = Database(
        str(tmp_path / "test_chatbot.db")
    )

    chat = Chat(
        "test-chat",
        "Existing Chat"
    )

    database.save_conversation(
        chat.id,
        chat.title,
        user_id=1
    )

    manager = SimpleNamespace(
        db=database,
        user_id=1
    )

    model = MagicMock()

    agent = MagicMock()

    monkeypatch.setattr(
        "backend.chatbot.AIAgent",
        lambda model: agent
    )

    chatbot = ChatBot(
        model,
        chat,
        manager
    )

    yield chatbot

    database.connection.close()


def test_streaming_chunks(bot):

    bot.agent.stream.return_value = iter([
        "Hello",
        " world",
        "!"
    ])

    chunks = list(
        bot.stream_agent_chat("Hello")
    )

    assert chunks == [
        "Hello",
        " world",
        "!"
    ]


def test_complete_response_saved(bot):

    bot.agent.stream.return_value = iter([
        "Machine",
        " learning"
    ])

    list(
        bot.stream_agent_chat("Explain ML")
    )

    messages = bot.chat_manager.db.get_messages(
        bot.chat.id,
        user_id=1
    )

    assert messages == [
        ("user", "Explain ML"),
        ("assistant", "Machine learning")
    ]


def test_no_duplicate_messages(bot):

    bot.agent.stream.return_value = iter([
        "A", "B", "C"
    ])

    list(
        bot.stream_agent_chat("Question")
    )

    messages = bot.chat.history.get_messages()

    assert len(messages) == 2

    assert messages[0].content == "Question"
    assert messages[1].content == "ABC"


def test_title_word_limit(bot):

    bot.model.invoke.return_value = SimpleNamespace(
        content="This is a very long conversation title"
    )

    title = bot.generate_title("Question")

    assert title == "This is a very long"


def test_fallback_title(bot):

    bot.model.invoke.side_effect = RuntimeError(
        "API failure"
    )

    title = bot.generate_title(
        "Explain machine learning with examples please"
    )

    assert title == "Explain machine learning with examples"


def test_streaming_error(bot):

    bot.agent.stream.side_effect = TimeoutError()

    result = "".join(
        bot.stream_agent_chat("Question")
    )

    assert "too long" in result.lower()

    messages = bot.chat_manager.db.get_messages(
        bot.chat.id,
        user_id=1
    )

    assert messages[-1] == (
        "assistant",
        result
    )


def test_interrupted_stream(bot):

    def failing_stream(*args):

        yield "Partial response"

        raise ConnectionError()

    bot.agent.stream.side_effect = failing_stream

    result = "".join(
        bot.stream_agent_chat("Question")
    )

    assert "Partial response" in result
    assert "Response interrupted" in result

    messages = bot.chat.history.get_messages()

    assert messages[-1].content == result


def test_pdf_sources_saved(bot):

    rag = SimpleNamespace(
        last_sources=[
            {
                "source": "notes.pdf",
                "page": 0
            }
        ]
    )

    bot.set_rag(rag)

    bot.agent.stream.return_value = iter([
        "PDF answer"
    ])

    list(
        bot.stream_agent_chat("Summarize PDF")
    )

    rag.last_sources.clear()

    sources = bot.chat.history.get_sources()

    assert sources == [
        [
            {
                "source": "notes.pdf",
                "page": 0
            }
        ]
    ]
