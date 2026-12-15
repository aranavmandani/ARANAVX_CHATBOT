
import pytest

from unittest.mock import MagicMock

from backend.llm import LLM


def test_missing_api_key(monkeypatch):

    monkeypatch.delenv(
        "GROQ_API_KEY",
        raising=False
    )

    with pytest.raises(
        ValueError,
        match="GROQ_API_KEY is missing"
    ):

        LLM().model()


def test_model_initialization(monkeypatch):

    monkeypatch.setenv(
        "GROQ_API_KEY",
        "fake-test-api-key"
    )

    mock_groq = MagicMock()

    monkeypatch.setattr(
        "backend.llm.ChatGroq",
        mock_groq
    )

    model = LLM().model()

    mock_groq.assert_called_once_with(
        model="openai/gpt-oss-20b",
        api_key="fake-test-api-key"
    )

    assert model is mock_groq.return_value
