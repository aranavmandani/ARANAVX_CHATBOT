
from unittest.mock import MagicMock

from langchain_core.documents import Document

from backend.rag.document_loader import DocumentLoader


def test_load_pdf(monkeypatch):

    documents = [
        Document(
            page_content="Machine learning introduction",
            metadata={"page": 0}
        )
    ]

    mock_loader = MagicMock()

    mock_loader.return_value.load.return_value = (
        documents
    )

    monkeypatch.setattr(
        "backend.rag.document_loader.PyPDFLoader",
        mock_loader
    )

    loader = DocumentLoader()

    result = loader.load_pdf("sample.pdf")

    mock_loader.assert_called_once_with(
        "sample.pdf"
    )

    mock_loader.return_value.load.assert_called_once()

    assert result == documents


def test_split_long_document():

    documents = [
        Document(
            page_content="Machine learning " * 500
        )
    ]

    loader = DocumentLoader()

    chunks = loader.split_documents(documents)

    assert len(chunks) > 1

    assert all(
        len(chunk.page_content) <= 1000
        for chunk in chunks
    )


def test_metadata_preserved():

    documents = [
        Document(
            page_content="Artificial intelligence " * 200,
            metadata={
                "source": "ai.pdf",
                "page": 2
            }
        )
    ]

    loader = DocumentLoader()

    chunks = loader.split_documents(documents)

    assert len(chunks) > 1

    for chunk in chunks:

        assert chunk.metadata["source"] == "ai.pdf"
        assert chunk.metadata["page"] == 2
