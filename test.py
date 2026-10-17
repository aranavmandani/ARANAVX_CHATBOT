from backend.rag.document_loader import DocumentLoader
from backend.rag.vector_store import VectorStore
from backend.rag.rag import RAG


loader = DocumentLoader()

documents = loader.load_pdf(
    "documents/ML.pdf"
)

chunks = loader.split_documents(
    documents
)

vector_store = VectorStore()

vector_store.create_vector_store(
    chunks
)

rag = RAG(vector_store)


question = "What is machine learning?"

print("\nAnswer:\n")

for chunk in rag.stream_answer(question):

    print(
        chunk,
        end="",
        flush=True
    )

