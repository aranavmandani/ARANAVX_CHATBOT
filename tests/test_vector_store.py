
import pytest

from unittest.mock import MagicMock

from langchain_core.documents import Document

from backend.rag.vector_store import VectorStore


@pytest.fixture
def store(monkeypatch):

    mock_embedding = MagicMock()

    monkeypatch.setattr(
        "backend.rag.vector_store.EmbeddingModel",
        mock_embedding
    )

    return VectorStore()


@pytest.fixture
def documents():

    return [
        Document(
            page_content="Machine learning",
            metadata={"page": 0}
        )
    ]


def test_initial_state(store):

    assert store.vector_store is None
    assert store.embedding_model is not None


def test_create_vector_store(
    store, documents, monkeypatch
):

    mock_faiss = MagicMock()

    monkeypatch.setattr(
        "backend.rag.vector_store.FAISS",
        mock_faiss
    )

    result = store.create_vector_store(documents)

    mock_faiss.from_documents.assert_called_once_with(
        documents,
        store.embedding_model
    )

    assert result is mock_faiss.from_documents.return_value

    assert store.vector_store is result


def test_add_documents_without_existing_store(
    store, documents, monkeypatch
):

    mock_faiss = MagicMock()

    monkeypatch.setattr(
        "backend.rag.vector_store.FAISS",
        mock_faiss
    )

    result = store.add_documents(documents)

    mock_faiss.from_documents.assert_called_once_with(
        documents,
        store.embedding_model
    )

    assert result is store.vector_store


def test_add_documents_existing_store(
    store, documents
):

    store.vector_store = MagicMock()

    result = store.add_documents(documents)

    store.vector_store.add_documents.assert_called_once_with(
        documents
    )

    assert result is store.vector_store


def test_save_vector_store(store, tmp_path):

    store.vector_store = MagicMock()

    path = str(tmp_path / "index")

    store.save(path)

    store.vector_store.save_local.assert_called_once_with(
        path
    )


def test_save_empty_vector_store(store, tmp_path):

    path = tmp_path / "index"

    store.save(str(path))

    assert not path.exists()


def test_load_vector_store(
    store, monkeypatch, tmp_path
):

    mock_faiss = MagicMock()

    monkeypatch.setattr(
        "backend.rag.vector_store.FAISS",
        mock_faiss
    )

    path = str(tmp_path / "index")

    result = store.load(path)

    mock_faiss.load_local.assert_called_once_with(
        path,
        store.embedding_model,
        allow_dangerous_deserialization=True
    )

    assert result is mock_faiss.load_local.return_value
    assert store.vector_store is result


def test_search_vector_store(store, documents):

    store.vector_store = MagicMock()

    store.vector_store.similarity_search.return_value = (
        documents
    )

    result = store.search(
        "What is machine learning?",
        k=3
    )

    store.vector_store.similarity_search.assert_called_once_with(
        "What is machine learning?",
        k=3
    )

    assert result == documents


def test_search_empty_vector_store(store):

    result = store.search("Question")

    assert result == []
