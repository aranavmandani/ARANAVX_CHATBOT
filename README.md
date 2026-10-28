# ARANAVX Chatbot 🤖

A Streamlit-based conversational AI application that combines Groq-powered language models, LangGraph tool use, multi-PDF Retrieval-Augmented Generation (RAG), Cohere embeddings, FAISS vector search, and persistent SQLite conversation history.

## Features

- **User authentication:** Sign up and log in with passwords hashed using Argon2.
- **Conversation management:** Create, switch between, rename, and delete conversations.
- **Persistent chat history:** Store conversations and messages in SQLite.
- **Multi-PDF RAG:** Upload PDF documents, split them into chunks, embed them, and retrieve relevant passages using FAISS.
- **Document-grounded answers:** Ask questions about uploaded PDFs and show source/page details when available.
- **LangGraph agent:** Route questions to available tools.
- **Web search:** Use Tavily for questions that need current information.
- **Utility tools:** Calculator and current date/time in India.
- **Streamlit UI:** Interact with the chatbot in a browser.

## Technology Stack

| Area | Technology |
|---|---|
| User interface | Streamlit |
| Language model | Groq (`openai/gpt-oss-20b`) |
| Agent orchestration | LangGraph |
| LLM integration and tools | LangChain |
| Embeddings | Cohere (`embed-english-v3.0`) |
| Vector search | FAISS CPU |
| PDF loading | PyPDFLoader / pypdf |
| Conversation storage | SQLite |
| Authentication | Argon2 password hashing, SQLAlchemy |
| Web search | Tavily |
| Language | Python 3.12 recommended for the current development environment |

## Project Structure

```text
ARANAVX CHATBOT 2/
├── frontend/
│   └── app.py                 # Streamlit UI and application flow
├── backend/
│   ├── __init__.py
│   ├── agent.py               # LangGraph agent and web/PDF tools
│   ├── auth.py                # Signup/login and password hashing
│   ├── auth_database.py       # SQLite user database setup
│   ├── chatbot.py             # Chatbot orchestration
│   ├── chat.py                # Conversation model
│   ├── chat_manager.py        # Conversation lifecycle and history loading
│   ├── database.py            # SQLite chat/message persistence
│   ├── llm.py                 # Groq model configuration
│   ├── memory.py              # In-memory message history
│   ├── tools.py               # Calculator and date/time tools
│   └── rag/
│       ├── __init__.py
│       ├── document_loader.py # PDF loading and chunking
│       ├── embeddings.py      # Cohere embeddings
│       ├── rag.py             # Retrieval and answer generation
│       └── vector_store.py    # FAISS create/load/save/search
├── .env.example               # Example environment variable names
├── .gitignore
├── requirements.txt
└── README.md
```

Runtime data is stored locally in `chatbot.db`, `users.db`, `documents/`, and `vectorstore/`. These contain user/conversation data, uploaded files, and generated indexes; they should not be committed to a public repository.

## Requirements

- Python 3.12 recommended
- API keys for Groq and Cohere
- A Tavily API key for web search
- Internet access for model/API calls

## Local Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd "ARANAVX CHATBOT 2"
```

Replace `YOUR_GITHUB_REPOSITORY_URL` with your repository URL and adjust the directory name if you rename the repository.

### 2. Create and activate a virtual environment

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

If an import error reports a missing package, install and add the required package to `requirements.txt`. The current code imports `langgraph` and `langchain_tavily`, so confirm that both `langgraph` and `langchain-tavily` are included in the dependency file before deployment.

### 4. Configure API keys

Copy `.env.example` to `.env` and replace the placeholders with your own API keys:

```env
GROQ_API_KEY=your_groq_api_key
COHERE_API_KEY=your_cohere_api_key
TAVILY_API_KEY=your_tavily_api_key
```

The variable names must match the ones used by the code. Never commit `.env` or share API keys. The `.env` file should remain ignored by Git.

### 5. Run the application

From the project root:

```bash
python -m streamlit run frontend/app.py
```

Open the local URL printed in the terminal by Streamlit.

## How It Works

1. A user signs up or logs in through the Streamlit interface.
2. The application loads the user's conversations from SQLite.
3. For a PDF question, the RAG pipeline retrieves relevant chunks from the conversation's FAISS index and asks the Groq model to answer using the retrieved context.
4. For current-information questions, the LangGraph agent can use Tavily web search. It can also use the calculator and India date/time tools.
5. Chat messages and conversation metadata are saved in SQLite so they can be restored in later sessions on the same persistent filesystem.

## Deployment Notes

The app can be deployed to a Python-compatible hosting service, such as Streamlit Community Cloud, after dependencies and persistent-storage requirements have been checked.

Before deployment:

- Configure `GROQ_API_KEY`, `COHERE_API_KEY`, and `TAVILY_API_KEY` in the hosting provider's secrets settings; do not upload `.env`.
- Confirm that `requirements.txt` includes all imported packages and installs successfully in a clean environment.
- Do not commit `.venv/`, database files, uploaded PDFs, or FAISS indexes.
- Understand that local SQLite files and files written to an ephemeral cloud filesystem may be lost on rebuild/restart. For reliable multi-user use, move databases and uploaded documents/indexes to persistent storage.
- Test signup/login, conversation switching, PDF upload and retrieval, web search, calculator, and date/time after deployment.
- Keep dependencies and API usage within the free-tier limits of the hosting and API providers.

## Known Considerations

- Web search and long conversation histories can increase prompt size and may trigger provider token-rate limits. Search result count and returned content should be bounded, and long histories should be trimmed carefully.
- The current application uses local SQLite and filesystem storage; it is best treated as a demo until persistent cloud storage and production security considerations are addressed.
- Do not use real users' sensitive documents in a public demo unless data handling and storage are appropriately secured.

## Roadmap

- Improve context/token budgeting for web-search requests.
- Add automated tests for authentication, conversation storage, RAG, and agent tools.
- Add tracing and evaluation for agent/tool behavior.
- Configure persistent cloud storage for user data and uploaded documents.
- Add a deployment demo URL after a successful public deployment.

## Author

**Arnav Mandani**  
AI-ML Engineering Student | Interested in Machine Learning, NLP, Generative AI, and AI Agents.

## Links

- **Live Demo:** Add after deployment
- **GitHub Repository:** Add your repository URL
