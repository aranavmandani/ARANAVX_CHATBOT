# ARANAVX — Agentic AI Chatbot

An agentic conversational AI application combining LangGraph tool orchestration, document-grounded question answering, web search, and persistent local conversation history.

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?logo=streamlit)
![LangGraph](https://img.shields.io/badge/LangGraph-Agent-16803C)
![FAISS](https://img.shields.io/badge/FAISS-Vector_Search-blue)
![Tests](https://img.shields.io/badge/tests-118_passed-brightgreen)
![Coverage](https://img.shields.io/badge/backend_coverage-84%25-brightgreen)

**Live demo:** 
[Launch ARANAVX Chatbot](https://aranavx-chatbot.onrender.com)
> Hosted on Render's free tier. The initial request may take longer if the service is inactive.

> Hosted on Render's free tier. The initial request may take longer if the service is inactive.

## Features

- **Agentic AI:** LangGraph selects tools for PDF questions, web search, arithmetic, and current date/time.
- **Multi-PDF RAG:** Upload documents, split text, generate embeddings, and retrieve relevant chunks using FAISS.
- **Source citations:** Display document names and page references when available.
- **Streaming responses:** Incrementally render assistant text using LangGraph message streaming.
- **Conversation management:** Create, switch, rename, and delete chats with automatic titles.
- **Authentication:** Signup and login with Argon2 password hashing and user-scoped conversation storage.
- **History management:** SQLite persistence and bounded conversation context for model requests.
- **Error handling:** User-friendly API error messages and fallback conversation titles.
- **Automated testing:** 118 passing tests across 13 test modules.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.12 |
| Frontend | Streamlit |
| Agent orchestration | LangGraph, LangChain |
| Language model | Groq — `openai/gpt-oss-20b` |
| Embeddings | Cohere — `embed-english-v3.0` |
| Vector search | FAISS CPU |
| PDF processing | PyPDFLoader, pypdf, RecursiveCharacterTextSplitter |
| Web search | Tavily |
| Database | SQLite, SQLAlchemy |
| Password hashing | Argon2 |
| Testing | Pytest, pytest-cov |
| Deployment target | Render |

## System Architecture

```mermaid
flowchart TD
    U[User] --> UI[Streamlit UI]
    UI --> AUTH[Authentication]
    AUTH --> DB[(SQLite)]
    UI --> C[ChatBot Controller]
    C --> H[Bounded Conversation History]
    H --> A[LangGraph Agent]
    A <--> L[Groq LLM]
    A <--> R[PDF RAG Tool]
    A <--> W[Tavily Web Search]
    A <--> M[Calculator]
    A <--> T[Date and Time]
    R <--> F[(FAISS Index)]
    R --> E[Cohere Embeddings]
    R --> L
    A --> S[Streamed Assistant Text]
    S --> UI
    C --> DB
```

## RAG Pipeline

```mermaid
flowchart TD
    P[Uploaded PDFs] --> D[Extract PDF Pages]
    D --> C[Chunk Text: 1000 characters, 200 overlap]
    C --> E[Cohere Document Embeddings]
    E --> F[(FAISS Index)]
    Q[User Question] --> QE[Cohere Query Embedding]
    QE --> F
    F --> K[Retrieve Top 3 Chunks]
    K --> PR[Context and Question Prompt]
    Q --> PR
    PR --> L[Groq LLM]
    L --> A[Document-grounded Answer]
    K --> S[Source and Page Metadata]
    A --> O[Chat Response]
    S --> O
```

The agent can call the PDF retrieval tool when a question requires information from uploaded documents. The RAG prompt instructs the model to answer using retrieved context and acknowledge missing information.

## Project Structure

```text
ARANAVX_CHATBOT/
├── backend/
│   ├── agent.py
│   ├── auth.py
│   ├── auth_database.py
│   ├── chat.py
│   ├── chat_manager.py
│   ├── chatbot.py
│   ├── database.py
│   ├── error_handler.py
│   ├── llm.py
│   ├── memory.py
│   ├── tools.py
│   └── rag/
│       ├── document_loader.py
│       ├── embeddings.py
│       ├── rag.py
│       └── vector_store.py
├── frontend/
│   └── app.py
├── tests/                     # 13 test modules
├── .env.example
├── .gitignore
├── .python-version
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Local Installation

### 1. Clone the repository

```bash
git clone https://github.com/aranavmandani/ARANAVX_CHATBOT.git
cd ARANAVX_CHATBOT
```

### 2. Create a virtual environment

macOS / Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` (`cp .env.example .env` on macOS/Linux or `Copy-Item .env.example .env` in PowerShell), then enter your own API keys.

```env
GROQ_API_KEY=your_groq_api_key_here
COHERE_API_KEY=your_cohere_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here
```

Never commit real API keys. Internet access and valid provider credentials are required for live AI features.

### 5. Run the application

```bash
python -m streamlit run frontend/app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`).

## Example Usage

| Feature | Example prompt |
|---|---|
| General conversation | Explain machine learning with an example. |
| PDF question answering | Summarize the uploaded document. |
| Web search | What are the latest developments in AI? |
| Calculator | Calculate (245 * 36) + 10. |
| Date and time | What is the current time in India? |

## Automated Testing

The latest local test run reported **118 passed, 1 warning in 0.98 seconds**, using Python 3.12.13. A separate coverage report measured **84% backend statement coverage**.

| Test module | Tests |
|---|---:|
| Agent | 8 |
| Authentication | 10 |
| Chat manager | 15 |
| Chatbot | 8 |
| Database | 6 |
| Document loader | 3 |
| Embeddings | 1 |
| Error handler | 12 |
| History | 8 |
| LLM | 2 |
| RAG | 8 |
| Tools | 28 |
| Vector store | 9 |
| **Total** | **118** |

Install development dependencies and run tests:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

Generate a coverage report with an 80% minimum threshold:

```bash
python -m pytest --cov=backend --cov-report=term-missing --cov-report=html --cov-fail-under=80
```

Tests use mocked AI services and temporary databases for test operations. They do not establish live API reliability, retrieval accuracy, or answer faithfulness. Badges above reflect local results, not a live CI status.

## Render Deployment

Create a Python Web Service connected to the repository and configure:

| Setting | Value |
|---|---|
| Branch | `main` |
| Build command | `pip install -r requirements.txt` |
| Start command | `streamlit run frontend/app.py --server.address 0.0.0.0 --server.port $PORT` |
| Python version | 3.12.13 (project version file) |

Set the three API keys in the Render environment settings. Verify authentication, chat management, PDF retrieval, citations, streaming, and tool execution after deployment.

## Limitations and Data Handling

- SQLite databases (`users.db`, `chatbot.db`), uploaded documents, and FAISS indexes use local filesystem storage. On ephemeral hosting such as Render's free web service, these may be lost after restarts or redeployments.
- PDF source metadata is not separately persisted in SQLite.
- API quotas and large tool responses can affect availability and latency; history trimming does not guarantee avoidance of rate limits.
- Streaming filters structured tool-call and reasoning events, but does not guarantee final-answer-only text for every model behavior.
- Only load trusted, application-generated FAISS indexes because local index loading permits pickle deserialization.
- Documents and queries may be processed by external AI providers. Avoid uploading sensitive documents to a public demo.
- Formal RAG quality evaluation and production security validation have not been completed.

## Future Improvements

- RAG retrieval and generation evaluation.
- Hybrid retrieval and reranking.
- Persistent cloud database and document storage.
- Agent tracing and monitoring.
- Continuous integration for automated tests.

## Author

**Arnav Mandani** — AI-ML Engineering Student interested in Machine Learning, NLP, Generative AI, and AI Agents.

[GitHub Profile](https://github.com/aranavmandani) · [Project Repository](https://github.com/aranavmandani/ARANAVX_CHATBOT)
