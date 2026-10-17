from langchain_community.vectorstores import FAISS
from backend.rag.embeddings import EmbeddingModel

class VectorStore:

    def __init__(self):

        # Get Cohere embedding models
        self.embedding_model = (EmbeddingModel().get_embeddings())

        # Initially no vector store
        self.vector_store = None

    def create_vector_store(self, documents):

        # Create FAISS vector store from documents
        self.vector_store = FAISS.from_documents(
            documents,
            self.embedding_model
        )

        return self.vector_store

    def add_documents(self, documents):

        # Add new documents to the existing vector store
        if self.vector_store is None:
            return self.create_vector_store(documents)
        
        self.vector_store.add_documents(documents)

        return self.vector_store


    def save(self, path):

        if self.vector_store is not None:
            self.vector_store.save_local(path)


    def load(self, path):

        self.vector_store = FAISS.load_local(
            path,
            self.embedding_model,
            allow_dangerous_deserialization=True
        )

        return self.vector_store

    def search(self, query, k=3):

        if self.vector_store is None:
            return []

        # Search for similar documents
        results = self.vector_store.similarity_search(
            query,
            k=k
        )

        return results
