
from langchain_core.messages import (
    HumanMessage,
    AIMessage
)

from langchain_core.messages.utils import (
    count_tokens_approximately
)

from backend.agent import (
    AIAgent,
    MAX_HISTORY_TOKENS,
    MAX_HISTORY_MESSAGES
)


def create_agent():

    # Create an agent without initializing
    # external API clients.
    return AIAgent.__new__(AIAgent)


def test_empty_history():

    agent = create_agent()

    assert agent.prepare_history([]) == []


def test_none_history():

    agent = create_agent()

    assert agent.prepare_history(None) == []


def test_short_history():

    agent = create_agent()

    history = [
        HumanMessage(content="Hello"),
        AIMessage(content="Hi!")
    ]

    result = agent.prepare_history(history)

    assert result == history


def test_message_limit():

    agent = create_agent()

    history = []

    for i in range(50):

        history.append(
            HumanMessage(content=f"Question {i}")
        )

        history.append(
            AIMessage(content=f"Answer {i}")
        )

    result = agent.prepare_history(history)

    assert len(result) <= MAX_HISTORY_MESSAGES


def test_token_limit():

    agent = create_agent()

    history = []

    for i in range(20):

        history.append(
            HumanMessage(
                content="Explain machine learning."
            )
        )

        history.append(
            AIMessage(
                content="Machine learning is a branch of AI. " * 100
            )
        )

    result = agent.prepare_history(history)

    assert count_tokens_approximately(
        result
    ) <= MAX_HISTORY_TOKENS


def test_original_history_unchanged():

    agent = create_agent()

    history = [
        HumanMessage(content="Hello"),
        AIMessage(content="Hi!")
    ] * 20

    original = history.copy()

    agent.prepare_history(history)

    assert history == original


def test_history_starts_with_human():

    agent = create_agent()

    history = [
        AIMessage(content="Previous answer"),
        HumanMessage(content="New question"),
        AIMessage(content="New answer")
    ]

    result = agent.prepare_history(history)

    assert result
    assert isinstance(result[0], HumanMessage)


def test_recent_history_preserved():

    agent = create_agent()

    history = []

    for i in range(30):

        history.append(
            HumanMessage(content=f"Question {i}")
        )

        history.append(
            AIMessage(content=f"Answer {i}")
        )

    result = agent.prepare_history(history)

    assert result[-1].content == "Answer 29"
