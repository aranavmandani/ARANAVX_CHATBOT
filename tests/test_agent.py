
import pytest

from types import SimpleNamespace
from unittest.mock import MagicMock

from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    AIMessageChunk,
    ToolMessage
)

from backend.agent import AIAgent


@pytest.fixture
def agent():

    agent = AIAgent.__new__(AIAgent)

    agent.rag = None
    agent.graph = MagicMock()

    return agent


def test_normal_streaming(agent):

    agent.graph.stream.return_value = iter([
        (
            AIMessageChunk(content="Hello"),
            {"langgraph_node": "agent"}
        ),
        (
            AIMessageChunk(content=" world"),
            {"langgraph_node": "agent"}
        )
    ])

    result = list(
        agent.stream("Hello")
    )

    assert result == ["Hello", " world"]


def test_tool_node_ignored(agent):

    agent.graph.stream.return_value = iter([
        (
            AIMessageChunk(content="Internal output"),
            {"langgraph_node": "tools"}
        ),
        (
            AIMessageChunk(content="Final answer"),
            {"langgraph_node": "agent"}
        )
    ])

    result = list(
        agent.stream("Question")
    )

    assert result == ["Final answer"]


def test_tool_message_ignored(agent):

    agent.graph.stream.return_value = iter([
        (
            ToolMessage(
                content="Calculator result",
                tool_call_id="call-1"
            ),
            {"langgraph_node": "agent"}
        ),
        (
            AIMessageChunk(content="The answer is 10."),
            {"langgraph_node": "agent"}
        )
    ])

    result = list(
        agent.stream("Calculate 5 + 5")
    )

    assert result == ["The answer is 10."]


def test_tool_call_chunks_ignored(agent):

    agent.graph.stream.return_value = iter([
        (
            AIMessageChunk(
                content="Tool arguments",
                tool_call_chunks=[
                    {
                        "name": "calculator",
                        "args": '{"expression":"2+2"}',
                        "id": "call-1",
                        "index": 0
                    }
                ]
            ),
            {"langgraph_node": "agent"}
        ),
        (
            AIMessageChunk(content="4"),
            {"langgraph_node": "agent"}
        )
    ])

    result = list(
        agent.stream("Calculate 2 + 2")
    )

    assert result == ["4"]


def test_structured_content(agent):

    agent.graph.stream.return_value = iter([
        (
            AIMessageChunk(
                content=[
                    {
                        "type": "reasoning",
                        "reasoning": "Internal reasoning"
                    },
                    {
                        "type": "text",
                        "text": "Visible answer"
                    }
                ]
            ),
            {"langgraph_node": "agent"}
        )
    ])

    result = list(
        agent.stream("Question")
    )

    assert result == ["Visible answer"]


def test_empty_response(agent):

    agent.graph.stream.return_value = iter([])

    result = "".join(
        agent.stream("Question")
    )

    assert "couldn't generate" in result.lower()


def test_current_question_added_once(agent):

    agent.graph.stream.return_value = iter([])

    history = [
        HumanMessage(content="Previous question"),
        AIMessage(content="Previous answer")
    ]

    list(
        agent.stream(
            "New question",
            history
        )
    )

    payload = agent.graph.stream.call_args.args[0]

    messages = payload["messages"]

    assert len(messages) == 3
    assert messages[-1].content == "New question"

    assert len(history) == 2


def test_previous_sources_cleared(agent):

    agent.rag = SimpleNamespace(
        last_sources=[
            {
                "source": "old.pdf",
                "page": 0
            }
        ]
    )

    agent.graph.stream.return_value = iter([
        (
            AIMessageChunk(content="New answer"),
            {"langgraph_node": "agent"}
        )
    ])

    list(
        agent.stream("New question")
    )

    assert agent.rag.last_sources == []
