from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

class DocumentLoader:

    def load_pdf(self, file_path):

        # Load pdf
        loader = PyPDFLoader(file_path)

        # Extract pages
        documents = loader.load()

        return documents

    def split_documents(self, documents):

        # Create text splitter
        splitter = RecursiveCharacterTextSplitter(
            chunk_size = 1000,
            chunk_overlap = 200
        )

        # Split documents into chunks
        chunks = splitter.split_documents(documents)

        return chunks
    