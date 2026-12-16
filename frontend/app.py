
import sys
import os
import re
import hashlib
import json

from backend.error_handler import handle_api_error

# Ensure project root is in sys.path for backend imports
sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
)

import streamlit as st
from langchain_core.messages import HumanMessage

from backend.chatbot import ChatBot
from backend.chat_manager import ChatManager
from backend.llm import LLM

from backend.rag.document_loader import DocumentLoader
from backend.rag.vector_store import VectorStore
from backend.rag.rag import RAG

from backend.session_manager import validate_session
from backend.access_control import (
    get_chat_storage_paths,
    require_conversation_owner,
    safe_child_path,
)


# =========================================================
# Math rendering helpers
# =========================================================

def prepare_math_for_streamlit(content):
    """Normalize common LaTeX expressions for Streamlit."""

    if not isinstance(content, str):
        return str(content)

    content = content.replace(r"\displaystyle", "")

    # Convert \[ ... \] to display math.
    content = re.sub(
        r"\\\[(.*?)\\\]",
        lambda match: "$$\n" + match.group(1) + "\n$$",
        content,
        flags=re.DOTALL,
    )

    # Convert \( ... \) to inline math.
    content = re.sub(
        r"\\\((.*?)\\\)",
        lambda match: "$" + match.group(1) + "$",
        content,
        flags=re.DOTALL,
    )

    # Handle a bare LaTeX fraction without math delimiters.
    if r"\frac" in content and "$" not in content:
        expression = content.strip()

        if expression.startswith("(") and expression.endswith(")"):
            expression = expression[1:-1].strip()

        content = f"${expression}$"

    return content


def display_chat_message(content):
    """Render a complete message as Markdown."""

    st.markdown(prepare_math_for_streamlit(content))


def stream_and_render(generator):
    """Stream response chunks and render accumulated Markdown."""

    placeholder = st.empty()
    full_response = ""

    for chunk in generator:
        if not isinstance(chunk, str):
            chunk = str(chunk)

        full_response += chunk

        placeholder.markdown(
            prepare_math_for_streamlit(full_response)
        )

    return full_response


# =========================================================
# Authorized conversation storage
# =========================================================


def authorized_storage_paths(chat, chat_manager):
    user_id = st.session_state.authenticated_user["id"]
    if chat_manager.user_id != user_id:
        raise PermissionError("Conversation access denied.")
    return get_chat_storage_paths(chat_manager.db, user_id, chat.id)


def restore_chat_rag(chat, model, chat_manager):
    _, folder = authorized_storage_paths(chat, chat_manager)
    vectorstore_path = safe_child_path(folder, "combined_index")
    index_file = safe_child_path(vectorstore_path, "index.faiss")
    metadata_file = safe_child_path(vectorstore_path, "index.pkl")
    if not index_file.is_file() or not metadata_file.is_file():
        return None
    vector_store = VectorStore()
    vector_store.load(str(vectorstore_path))
    return RAG(vector_store, model)


# =========================================================
# Authentication
# =========================================================

def clear_user_state():
    """Remove all previous user session data."""

    for key in list(st.session_state.keys()):

        del st.session_state[key]


# Read the HttpOnly cookie from the browser request.
session_token = st.context.cookies.get(
    "aranavx_session"
)

# Validate the session against PostgreSQL.
try:
    authenticated_user = validate_session(session_token)

except Exception:
    clear_user_state()

    st.error(
        "Authentication service is temporarily unavailable."
    )

    st.stop()


# Stop unauthorized users.
if authenticated_user is None:

    clear_user_state()

    st.title("🤖 ARANAVX CHATBOT")

    st.subheader("Welcome to your AI assistant")

    st.info("Please log in or create an account to continue.")

    st.link_button(
        "Login / Create Account",
        "/auth/page",
        use_container_width=True
    )

    st.stop()


# Clear previous user data if the account changes.
previous_user = st.session_state.get(
    "authenticated_user"
)

if (
    previous_user is not None
    and previous_user["id"] != authenticated_user["id"]
):
    clear_user_state()


# Store the verified user.
st.session_state.authenticated_user = authenticated_user


# =========================================================
# Authenticated user
# =========================================================

st.sidebar.success(
    f"Logged in as {authenticated_user['email']}"
)

st.sidebar.link_button(
    "Logout",
    "/auth/logout-page",
    use_container_width=True
)



# =========================================================
# LLM
# =========================================================

model = LLM().model()


# =========================================================
# Session state and chat initialization
# =========================================================

current_user_id = st.session_state.authenticated_user["id"]

# Create/load a manager when the user changes or on first run.
if (
    "chat_manager_user_id" not in st.session_state
    or st.session_state.chat_manager_user_id != current_user_id
    or "chat_manager" not in st.session_state
):

    st.session_state.chat_manager = ChatManager(
        user_id=current_user_id
    )

    st.session_state.chat_manager.load_chats()

    st.session_state.chat_manager_user_id = current_user_id


chat_manager = st.session_state.chat_manager

# Ensure the user has at least one conversation.
if not chat_manager.chats:
    chat_manager.create_chat()

# Ensure a valid active conversation is selected.
current_chat = chat_manager.get_current_chat()

if current_chat is None and chat_manager.chats:

    first_chat_id = next(iter(chat_manager.chats))

    chat_manager.switch_chat(first_chat_id)

    current_chat = chat_manager.get_current_chat()

if current_chat is None:
    st.error(
        "Could not initialize a conversation. "
        "Please try creating a new chat."
    )
    st.stop()


try:
    require_conversation_owner(chat_manager.db, current_chat.id, current_user_id)
except PermissionError:
    st.error("Conversation access denied.")
    st.stop()
except Exception:
    st.error("Could not verify conversation access.")
    st.stop()


# Initialize the chatbot before PDF upload or chat operations.
if (
    "chatbot" not in st.session_state
    or st.session_state.get("chatbot_user_id") != current_user_id
):

    # Restore the PDF index for the active cponversation.
    if current_chat.rag is None:
        current_chat.rag = restore_chat_rag(
            current_chat,
            model,
            chat_manager
        )
    # Initialize the chatbot with the restored RAG object.
    st.session_state.chatbot = ChatBot(
        model,
        current_chat,
        chat_manager
    )
    st.session_state.chatbot.set_rag(current_chat.rag)
    st.session_state.chatbot_user_id = current_user_id

else:
    # Keep the chatbot attached to the current conversation.
    st.session_state.chatbot.set_chat(current_chat)
    st.session_state.chatbot.set_rag(current_chat.rag)


# =========================================================
# Sidebar: Knowledge base and PDF upload
# =========================================================

st.sidebar.title("🤖 ARANAVX")
st.sidebar.subheader("📄 Knowledge Base")

uploaded_file = st.sidebar.file_uploader(
    "Upload a PDF",
    type=["pdf"],
    key=f"pdf_uploader_{chat_manager.current_chat_id}"
)

current_chat = chat_manager.get_current_chat()

if current_chat is None:
    st.error("No active conversation found.")
    st.stop()


if uploaded_file is not None:

    pdf_bytes = uploaded_file.getvalue()

    pdf_hash = hashlib.sha256(pdf_bytes).hexdigest()

    # Verify ownership and obtain authorized paths.
    try:
        chat_document_folder, chat_vectorstore_folder = authorized_storage_paths(
            current_chat, chat_manager
        )
        chat_document_folder.mkdir(parents=True, exist_ok=True)
        chat_vectorstore_folder.mkdir(parents=True, exist_ok=True)
        vectorstore_path = str(safe_child_path(chat_vectorstore_folder, "combined_index"))
        manifest_path = safe_child_path(chat_vectorstore_folder, "pdf_manifest.json")
        safe_child_path(vectorstore_path, "index.faiss")
        safe_child_path(vectorstore_path, "index.pkl")
    except PermissionError:
        st.sidebar.error("Knowledge base access denied.")
        st.stop()
    except Exception:
        st.sidebar.error("Could not initialize knowledge base storage.")
        st.stop()

    # Restore uploaded PDF hashes after an app restart.
    if os.path.exists(manifest_path):

        with open(manifest_path, "r") as file:
            saved_hashes = json.load(file)

        current_chat.pdf_hashes.update(saved_hashes)


    if pdf_hash not in current_chat.pdf_hashes:

        # Validate the original filename before adding its content hash.
        try:
            filename = uploaded_file.name
            if not filename.lower().endswith(".pdf"):
                raise ValueError("Invalid PDF filename.")
            if len(filename.encode("utf-8")) > 180:
                raise ValueError("Filename is too long.")
            if any(ord(char) < 32 for char in filename):
                raise ValueError("Invalid PDF filename.")
            safe_child_path(chat_document_folder, filename)
            stored_filename = f"{pdf_hash}_{filename}"
            pdf_path = str(safe_child_path(chat_document_folder, stored_filename))
        except (ValueError, PermissionError):
            st.sidebar.error("Invalid PDF filename.")
            st.stop()

        with open(pdf_path, "wb") as file:
            file.write(pdf_bytes)

        # Load the existing combined index if available.
        vector_store = VectorStore()

        index_file = os.path.join(
            vectorstore_path,
            "index.faiss"
        )

        if os.path.exists(index_file):
            vector_store.load(vectorstore_path)

        # Extract and split only the new PDF.
        loader = DocumentLoader()

        documents = loader.load_pdf(pdf_path)

        for document in documents:
            document.metadata["source"] = uploaded_file.name

        chunks = loader.split_documents(documents)

        # Add documents to the existing index or create a new one.
        vector_store.add_documents(chunks)

        # Save the updated combined index.
        vector_store.save(vectorstore_path)

        # Attach the combined index to this chat's RAG.
        current_chat.rag = RAG(vector_store, model)

        # Remember this PDF.
        current_chat.pdf_hashes[pdf_hash] = {
            "name": uploaded_file.name,
            "path": vectorstore_path
        }

        # Persist uploaded PDF hashes.
        with open(manifest_path, "w") as file:
            json.dump(
                current_chat.pdf_hashes,
                file,
                indent=4
            )

        # Connect the chatbot to this chat's RAG.
        st.session_state.chatbot.set_chat(current_chat)
        st.session_state.chatbot.set_rag(current_chat.rag)

        st.sidebar.success(
            f"'{uploaded_file.name}' added to this chat's knowledge base."
        )

    else:

        # Load the combined index if it has not been loaded yet.
        if current_chat.rag is None:

            index_file = os.path.join(
                vectorstore_path,
                "index.faiss"
            )

            if os.path.exists(index_file):

                vector_store = VectorStore()
                vector_store.load(vectorstore_path)

                current_chat.rag = RAG(vector_store, model)

                st.session_state.chatbot.set_chat(current_chat)
                st.session_state.chatbot.set_rag(current_chat.rag)

        st.sidebar.info(
            "This PDF is already indexed in this chat."
        )


# =========================================================
# New chat
# =========================================================

if st.sidebar.button("➕ New Chat"):

    new_chat = chat_manager.create_chat()

    st.session_state.chatbot.set_chat(new_chat)
    st.session_state.chatbot.set_rag(None)

    st.rerun()


# =========================================================
# Conversation list
# =========================================================

st.sidebar.subheader("💬 Conversations")

for chat_id, chat in list(chat_manager.chats.items()):

    col1, col2 = st.sidebar.columns([5, 1])

    # Open conversation.
    with col1:

        if st.button(
            chat.title,
            key=f"open_{chat_id}",
            use_container_width=True
        ):

            try:
                require_conversation_owner(chat_manager.db, chat_id, current_user_id)
            except Exception:
                st.error("Could not verify conversation access.")
                st.stop()

            try:

                chat_manager.switch_chat(chat_id)

            except PermissionError:

                st.error("Conversation access denied.")
                st.stop()

            except Exception:

                st.error("Could not open conversation.")
                st.stop()

            selected_chat = chat_manager.get_current_chat()

            # Load the saved PDF index if it is not already in memory.
            if selected_chat.rag is None:
                selected_chat.rag = restore_chat_rag(
                    selected_chat,
                    model,
                    chat_manager
                )

            # Attach the selected conversation and its own RAG object.
            st.session_state.chatbot.set_chat(selected_chat)
            st.session_state.chatbot.set_rag(selected_chat.rag)

            st.rerun()


    # Rename/delete conversation.
    with col2:

        with st.popover("⋮"):

            new_title = st.text_input(
                "Chat title",
                value=chat.title,
                key=f"title_{chat_id}"
            )

            if st.button(
                "✏️ Rename",
                key=f"rename_{chat_id}",
                use_container_width=True
            ):

                new_title = new_title.strip()

                if new_title:

                    try:

                        chat_manager.rename_chat(
                            chat_id,
                            new_title
                        )

                    except PermissionError:

                        st.error("Conversation access denied.")
                        st.stop()

                    except Exception:

                        st.error("Could not rename conversation.")
                        st.stop()

                    st.rerun()

            st.divider()

            if st.button(
                "🗑️ Delete",
                key=f"delete_{chat_id}",
                use_container_width=True
            ):

                try:

                    chat_manager.delete_chat(chat_id)

                except PermissionError:

                    st.error("Conversation access denied.")
                    st.stop()

                except Exception:

                    st.error(
                        "Could not completely delete conversation. "
                        "Please try again."
                    )

                    st.stop()

                # Create a new chat if no conversations remain.
                if not chat_manager.chats:

                    new_chat = chat_manager.create_chat()

                    st.session_state.chatbot.set_chat(new_chat)
                    st.session_state.chatbot.set_rag(new_chat.rag)

                else:

                    current_chat = chat_manager.get_current_chat()

                    if current_chat is not None:

                        st.session_state.chatbot.set_chat(current_chat)

                        st.session_state.chatbot.set_rag(
                            current_chat.rag
                        )

                st.rerun()


# =========================================================
# Main UI
# =========================================================

st.header("ARANAVX CHATBOT 🤖")

user_input = st.chat_input(
    "I am Helpful AI Assistant. How can I help you?"
)


# =========================================================
# Display chat history
# =========================================================

current_chat = chat_manager.get_current_chat()

if current_chat is None:
    st.error(
        "No active conversation found. Please create a new chat."
    )
    st.stop()

messages = current_chat.history.get_messages()
all_sources = current_chat.history.get_sources()

source_index = 0

for message in messages:

    # User message.
    if isinstance(message, HumanMessage):

        with st.chat_message("user"):
            st.write(message.content)

    # Assistant message.
    else:

        with st.chat_message("assistant"):

            display_chat_message(message.content)

            # Get sources associated with this assistant message.
            if source_index < len(all_sources):
                sources = all_sources[source_index]
            else:
                sources = []

            # Display source citations.
            if sources:

                with st.expander("📚 Sources"):

                    for source in sources:

                        file_name = os.path.basename(
                            source["source"]
                        )

                        page = source.get("page")

                        if page is not None:
                            st.write(
                                f"📄 {file_name} — Page {page + 1}"
                            )
                        else:
                            st.write(f"📄 {file_name}")

            source_index += 1


# =========================================================
# Chat response
# =========================================================

if user_input:
    with st.chat_message("user"):
        st.write(user_input)

    with st.chat_message("assistant"):
        try:
            # Use the LangGraph agent for all questions.
            stream_and_render(
                st.session_state.chatbot.stream_agent_chat(user_input)
            )

            # Display PDF sources used by the agent.
            current_chat = chat_manager.get_current_chat()
            sources = (
                current_chat.rag.last_sources
                if current_chat and current_chat.rag
                else []
            )

            if sources:
                with st.expander("📚 Sources"):
                    for source in sources:
                        file_name = os.path.basename(
                            source.get("source", "Unknown")
                        )
                        page = source.get("page")

                        if page is not None:
                            st.write(
                                f"📄 {file_name} — Page {page + 1}"
                            )
                        else:
                            st.write(f"📄 {file_name}")

        except Exception as error:
            st.error(handle_api_error(error))
