
import pytest

from unittest.mock import MagicMock
from langchain_core.documents import Document
from langchain_core.messages import AIMessage

from backend.rag.rag import RAG


@pytest.fixture
def rag():

    vector_store = MagicMock()
    llm = MagicMock()

    vector_store.search.return_value = [
        Document(
            page_content="Machine learning learns from data.",
            metadata={
                "source": "ml.pdf",
                "page": 0
            }
        )
    ]

    llm.invoke.return_value = AIMessage(
        content="Machine learning learns from data."
    )

    return RAG(vector_store, llm)


def test_rag_answer(rag):

    answer = rag.answer(
        "What is machine learning?"
    )

    assert answer == (
        "Machine learning learns from data."
    )


def test_top_k_retrieval(rag):

    question = "What is ML?"

    rag.answer(question)

    rag.vector_store.search.assert_called_once_with(
        question,
        k=3
    )


def test_source_extraction(rag):

    rag.answer("What is ML?")

    assert rag.last_sources == [
        {
            "source": "ml.pdf",
            "page": 0
        }
    ]


def test_duplicate_sources_removed(rag):

    rag.vector_store.search.return_value = [
        Document(
            page_content="First chunk",
            metadata={
                "source": "ml.pdf",
                "page": 0
            }
        ),
        Document(
            page_content="Second chunk",
            metadata={
                "source": "ml.pdf",
                "page": 0
            }
        )
    ]

    rag.answer("Explain ML")

    assert len(rag.last_sources) == 1


def test_missing_source_metadata(rag):

    rag.vector_store.search.return_value = [
        Document(
            page_content="Some information"
        )
    ]

    rag.answer("Question")

    assert rag.last_sources == [
        {
            "source": "Unknown",
            "page": None
        }
    ]


def test_stale_sources_removed(rag):

    rag.last_sources = [
        {
            "source": "old.pdf",
            "page": 5
        }
    ]

    rag.answer("New question")

    assert rag.last_sources == [
        {
            "source": "ml.pdf",
            "page": 0
        }
    ]


def test_sources_cleared_on_error(rag):

    rag.last_sources = [
        {
            "source": "old.pdf",
            "page": 5
        }
    ]

    rag.llm.invoke.side_effect = RuntimeError(
        "API failure"
    )

    with pytest.raises(RuntimeError):

        rag.answer("Question")

    assert rag.last_sources == []


def test_prompt_contains_context_and_question(rag):

    question = "Explain machine learning"

    rag.answer(question)

    prompt_messages = (
        rag.llm.invoke.call_args.args[0]
    )

    prompt = "\n".join(
        message.content
        for message in prompt_messages
    )

    assert question in prompt

    assert (
        "Machine learning learns from data."
        in prompt
    )
