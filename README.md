# ARANAVX CHATBOT 🤖

A conversational AI chatbot with multi-PDF RAG (Retrieval-Augmented Generation) capabilities built using Streamlit, LangChain, Groq LLM, Cohere Embeddings, and FAISS vector stores.

## Project Structure

```text
ARANAVX-CHATBOT/
│
├── frontend/
│   └── app.py
│
├── backend/
│   ├── chatbot.py
│   ├── chat_manager.py
│   ├── chat.py
│   ├── database.py
│   ├── memory.py
│   ├── llm.py
│   └── rag/
│       ├── __init__.py
│       ├── rag.py
│       ├── document_loader.py
│       ├── embeddings.py
│       └── vector_store.py
│
├── documents/
├── vectorstore/
├── chatbot.db
├── .env
├── requirements.txt
├── .gitignore
└── README.md
```

## Running the Application

To run the application, execute:

```bash
streamlit run frontend/app.py
```
