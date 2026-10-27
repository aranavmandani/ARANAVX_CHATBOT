import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()


class LLM:

    def model(self):
        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise ValueError(
                "GROQ_API_KEY is missing. Check your .env file."
            )

        return ChatGroq(
            model="openai/gpt-oss-20b",
            api_key=api_key
        )
