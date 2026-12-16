# ARANAVX V2 — Agentic AI Chatbot

An agentic conversational AI application combining LangGraph tool orchestration, document-grounded question answering, web search, and persistent PostgreSQL conversation history and session-based authentication.

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?logo=streamlit)
![LangGraph](https://img.shields.io/badge/LangGraph-Agent-16803C)
![FAISS](https://img.shields.io/badge/FAISS-Vector_Search-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Authentication-009688?logo=fastapi)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?logo=postgresql)
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker)
![Tests](https://img.shields.io/badge/tests-304_passed-brightgreen)
[![Live Demo](https://img.shields.io/badge/Live_Demo-Render-46E3B7?logo=render)](https://aranavx-chatbot.onrender.com)

**Live demo:** 
[Launch ARANAVX Chatbot](https://aranavx-chatbot.onrender.com)
> Hosted on Render's free tier. The initial request may take longer if the service is inactive.

## Features

- **Agentic AI:** LangGraph selects tools for PDF questions, web search, arithmetic, and current date/time.
- **Multi-PDF RAG:** Upload documents, split text, generate embeddings, and retrieve relevant chunks using FAISS.
- **Source citations:** Display document names and page references when available.
- **Streaming responses:** Incrementally render assistant text using LangGraph message streaming.
- **Conversation management:** Create, switch, rename, and delete chats with automatic titles.
- **Authentication:** FastAPI signup and login, Argon2 password hashing, HttpOnly session cookies, 30-day remember-me option, session expiration and revocation.
- **Access controls:** User-scoped conversations and document storage, request-origin checks, input validation and authentication rate limiting.
- **History management:** Neon PostgreSQL persistence and bounded conversation context for model requests.
- **Error handling:** User-friendly API error messages and fallback conversation titles.
- **Automated testing:** 304 passing tests in the reported local regression baseline.
- **Cloud deployment:** Docker packages Streamlit, FastAPI and Caddy into one Render web service.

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
| Database | Neon PostgreSQL, SQLAlchemy, psycopg |
| Authentication API | FastAPI, Uvicorn |
| Rate limiting | SlowAPI |
| Password hashing | Argon2 |
| Testing | Pytest, pytest-cov |
| Reverse proxy | Caddy |
| Containerization | Docker |
| Deployment | Render |

## System Architecture

```mermaid
flowchart TD
    U[User Browser] --> HTTPS[Render HTTPS]
    HTTPS --> P[Caddy Reverse Proxy]
    P -->|Application routes| UI[Streamlit UI]
    P -->|Auth routes| AUTH[FastAPI Authentication]
    AUTH --> DB[(Neon PostgreSQL)]
    UI -->|Validate session| DB
    UI --> C[ChatBot Controller]
    C --> H[Bounded Conversation History]
    H --> A[LangGraph Agent]
    A <--> L[Groq LLM]
    A <--> R[PDF RAG Tool]
    A <--> W[Tavily Web Search]
    A <--> M[Calculator]
    A <--> T[Date and Time]
    R <--> F[(User-scoped FAISS Index)]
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
│   ├── access_control.py
│   ├── auth.py
│   ├── auth_api.py
│   ├── auth_error_handler.py
│   ├── auth_database.py
│   ├── chat.py
│   ├── chat_manager.py
│   ├── chatbot.py
│   ├── config.py
│   ├── database.py
│   ├── error_handler.py
│   ├── llm.py
│   ├── maintenance.py
│   ├── memory.py
│   ├── rate_limiter.py
│   ├── session_manager.py
│   ├── validators.py
│   ├── tools.py
│   └── rag/
│       ├── document_loader.py
│       ├── embeddings.py
│       ├── rag.py
│       └── vector_store.py
├── frontend/
│   ├── app.py
│   └── templates/
│       ├── auth.html
│       └── logout.html
├── tests/
├── Dockerfile
├── .dockerignore
├── Caddyfile
├── Caddyfile.production
├── start.sh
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
DATABASE_URL=postgresql+psycopg://username:password@hostname/database?sslmode=require
APP_ENV=development
APP_ORIGIN=http://localhost:8080
COOKIE_SECURE=false
```

Never commit real API keys. Internet access and valid provider credentials are required for live AI features.

### 5. Run the application with Docker (recommended)

Install Docker Desktop or Docker Engine. From the repository root, run:

```bash
docker build -t aranavx-chatbot:v2 .
docker run --rm --name aranavx-chatbot --env-file .env -e PORT=8080 -p 127.0.0.1:8080:8080 aranavx-chatbot:v2
```

Open [http://localhost:8080](http://localhost:8080). Keep environment values unquoted for Docker's `--env-file` parser. Use a dedicated development database rather than production credentials when experimenting.

### Alternative: Run without Docker

Install Caddy and start the following commands in three separate terminals, using the project virtual environment for Python commands:

```bash
python -m uvicorn backend.auth_api:app --host 127.0.0.1 --port 8000
```

```bash
python -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8501
```

```bash
caddy run --config Caddyfile --adapter caddyfile
```

Access the application through Caddy at `http://localhost:8080`, not the internal Streamlit port.

## Example Usage

| Feature | Example prompt |
|---|---|
| General conversation | Explain machine learning with an example. |
| PDF question answering | Summarize the uploaded document. |
| Web search | What are the latest developments in AI? |
| Calculator | Calculate (245 * 36) + 10. |
| Date and time | What is the current time in India? |

## Automated Testing

The reported local regression baseline is **304 passing tests**. Tests cover agent tools, conversation management, RAG components, PostgreSQL operations, authentication, sessions, validation, error handling and access controls. This is a local result, not a live CI badge. Current coverage has not been remeasured for this README.

Install development dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

Configure a dedicated local PostgreSQL test database and `.env.test` before running tests. The test configuration uses a database named `aranavx_test` and a user named `aranavx_test_user`:

```env
DATABASE_URL=postgresql+psycopg://aranavx_test_user:local_test_password@127.0.0.1:5432/aranavx_test
APP_ENV=testing
APP_ORIGIN=http://localhost:8080
COOKIE_SECURE=false
```

Never point the test suite at production: test fixtures clear test tables.

```bash
python -m pytest
python -m pytest --cov=backend --cov-report=term-missing --cov-report=html --cov-fail-under=80
```

Mocked AI tests do not establish live API reliability, retrieval accuracy or answer faithfulness.

## Render Deployment

**Live application:** https://aranavx-chatbot.onrender.com

The application runs as a Docker web service with Caddy routing requests to Streamlit and FastAPI. Render terminates public HTTPS; the container listens on the assigned `PORT`.

| Setting | Value |
|---|---|
| Runtime | Docker |
| Branch | `main` |
| Dockerfile path | `./Dockerfile` |
| Docker build context | `.` |
| Docker command | Default Dockerfile CMD |
| Recommended health check | `/auth/health` |

Set the three API keys and `DATABASE_URL` in Render's environment settings, along with:

```env
APP_ENV=production
APP_ORIGIN=https://aranavx-chatbot.onrender.com
COOKIE_SECURE=true
```

Do not commit credentials or bake them into the image. Let Render supply `PORT`. Verify login, streaming, chat persistence, document retrieval and tool execution after deployment. The authentication health endpoint confirms API responsiveness, not full application health.

## Limitations and Data Handling

- Accounts, sessions, conversations and messages are stored in Neon PostgreSQL. Uploaded PDFs and FAISS indexes still use the container filesystem and may be lost after restarts or redeployments on Render.
- PDF source metadata is not separately persisted in PostgreSQL.
- API quotas and large tool responses can affect availability and latency; history trimming does not guarantee avoidance of rate limits.
- Streaming filters structured tool-call and reasoning events, but does not guarantee final-answer-only text for every model behavior.
- Only load trusted, application-generated FAISS indexes because local index loading permits pickle deserialization.
- Documents and queries may be processed by external AI providers. Avoid uploading sensitive documents to a public demo.
- Formal RAG quality evaluation and an independent production security audit have not been completed.
- Authentication rate limits use in-memory storage and reset on process restart. Filesystem cleanup and database operations are not atomic.

## Future Improvements

- RAG retrieval and generation evaluation.
- Hybrid retrieval and reranking.
- Persistent cloud object storage for PDFs and FAISS indexes.
- Distributed rate limiting and improved production monitoring.
- Agent tracing and monitoring.
- Continuous integration for automated tests.

## Author

**Arnav Mandani** — AI-ML Engineering Student interested in Machine Learning, NLP, Generative AI, and AI Agents.

[GitHub Profile](https://github.com/aranavmandani) · [Project Repository](https://github.com/aranavmandani/ARANAVX_CHATBOT)
