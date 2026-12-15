
from unittest.mock import MagicMock

from backend.rag.embeddings import EmbeddingModel


def test_embedding_initialization(monkeypatch):

    mock_cohere = MagicMock()

    monkeypatch.setattr(
        "backend.rag.embeddings.CohereEmbeddings",
        mock_cohere
    )

    model = EmbeddingModel()

    mock_cohere.assert_called_once_with(
        model="embed-english-v3.0"
    )

    assert model.get_embeddings() is (
        mock_cohere.return_value
    )
