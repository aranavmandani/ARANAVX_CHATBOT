from langchain_cohere import CohereEmbeddings
from dotenv import load_dotenv

load_dotenv()

class EmbeddingModel:

    def __init__(self):

        self.embeddings = CohereEmbeddings(
            model="embed-english-v3.0"
        )

    def get_embeddings(self):

        return self.embeddings