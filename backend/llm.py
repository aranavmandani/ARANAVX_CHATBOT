import os
from dotenv import load_dotenv
load_dotenv()
from langchain_groq import ChatGroq
api_key = os.getenv("GROQ_API_KEY")

class LLM:

    def model(self):
        llm = ChatGroq(model='openai/gpt-oss-20b')
        return llm
