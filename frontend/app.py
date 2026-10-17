import sys
import os

# Ensure project root is in sys.path for backend imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import streamlit as st
from langchain_core.messages import HumanMessage

from backend.chatbot import ChatBot
from backend.chat_manager import ChatManager
from backend.llm import LLM

from backend.rag.document_loader import DocumentLoader
from backend.rag.vector_store import VectorStore
from backend.rag.rag import RAG

from backend.auth import signup_user, login_user

import hashlib
import json

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

DOCUMENT_FOLDER = os.path.join(ROOT_DIR, "documents")

os.makedirs(
    DOCUMENT_FOLDER,
    exist_ok=True
)

VECTORSTORE_FOLDER = os.path.join(ROOT_DIR, "vectorstore")

os.makedirs(
    VECTORSTORE_FOLDER,
    exist_ok=True
)

if "authenticated_user" not in st.session_state:
    st.session_state["authenticated_user"] = None


if st.session_state.authenticated_user is None:

    st.title("🤖 ARANAVX CHATBOT")
    st.subheader("Welcome! Please log in or create an account.")

    login_tab, signup_tab = st.tabs(["Login", "Sign Up"])

    # Login form
    with login_tab:

        with st.form("login_form"):

            login_email = st.text_input("Email")
            login_password = st.text_input(
                "Password",
                type="password"
            )

            login_submitted = st.form_submit_button(
                "Login",
                use_container_width=True
            )

        if login_submitted:

            if not login_email.strip() or not login_password:
                st.error("Please enter your email and password.")

            else:
                user = login_user(login_email, login_password)

                if user:
                    st.session_state.authenticated_user = user
                    st.rerun()
                else:
                    st.error("Invalid email or password.")

    # Signup form
    with signup_tab:

        with st.form("signup_form"):

            signup_email = st.text_input("Email address")
            signup_password = st.text_input(
                "Create password",
                type="password"
            )
            confirm_password = st.text_input(
                "Confirm password",
                type="password"
            )

            signup_submitted = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

        if signup_submitted:

            if not signup_email.strip():
                st.error("Please enter your email.")

            elif signup_password != confirm_password:
                st.error("Passwords do not match.")

            else:
                success, message = signup_user(
                    signup_email,
                    signup_password
                )

                if success:
                    st.success(
                        "Account created! Please log in."
                    )
                else:
                    st.error(message)

    # Stop here until the user logs in.
    st.stop()


# -----------------------------
# Authenticated User
# -----------------------------

st.sidebar.success(
    f"Logged in as {st.session_state.authenticated_user['email']}"
)

if st.sidebar.button("Logout"):

    st.session_state.authenticated_user = None
    st.rerun()




# -----------------------------
# LLM
# -----------------------------

model = LLM().model()


# -----------------------------
# Session State
# -----------------------------

# Initialize chat manager for the authenticated user
current_user_id = st.session_state.authenticated_user["id"]

# Create/load a manager when the user changes or this is the first run.
if (
    "chat_manager_user_id" not in st.session_state
    or st.session_state.chat_manager_user_id != current_user_id
    or "chat_manager" not in st.session_state
):
    st.session_state.chat_manager = ChatManager(user_id=current_user_id)
    st.session_state.chat_manager.load_chats()
    st.session_state.chat_manager_user_id = current_user_id

chat_manager = st.session_state.chat_manager

# Ensure that this user has at least one conversation.
if not chat_manager.chats:
    chat_manager.create_chat()

# Ensure a valid active conversation is selected.
current_chat = chat_manager.get_current_chat()

if current_chat is None and chat_manager.chats:
    first_chat_id = next(iter(chat_manager.chats))
    chat_manager.switch_chat(first_chat_id)
    current_chat = chat_manager.get_current_chat()

if current_chat is None:
    st.error("Could not initialize a conversation. Please try creating a new chat.")
    st.stop()

# Initialize the chatbot before any PDF or sidebar code uses it.
# This also repairs session state if the chatbot key is missing.
if (
    "chatbot" not in st.session_state
    or st.session_state.get("chatbot_user_id") != current_user_id
):
    st.session_state.chatbot = ChatBot(
        model,
        current_chat,
        chat_manager
    )
    st.session_state.chatbot_user_id = current_user_id

# -----------------------------
# Sidebar
# -----------------------------

st.sidebar.title("🤖 ARANAVX ")

st.sidebar.subheader("📄 Knowledge Base")


uploaded_file = st.sidebar.file_uploader(
    "Upload a PDF",
    type=["pdf"],
    key=f"pdf_uploader_{st.session_state.chat_manager.current_chat_id}"
)

current_chat = st.session_state.chat_manager.get_current_chat()

if uploaded_file is not None:

    pdf_bytes = uploaded_file.getvalue()
    pdf_hash = hashlib.md5(pdf_bytes).hexdigest()

    # Separate folders for the current chat
    chat_document_folder = os.path.join(
        DOCUMENT_FOLDER, current_chat.id
    )

    chat_vectorstore_folder = os.path.join(
        VECTORSTORE_FOLDER, current_chat.id
    )

    os.makedirs(chat_document_folder, exist_ok=True)
    os.makedirs(chat_vectorstore_folder, exist_ok=True)

    # One combined index for all PDFs in this chat
    vectorstore_path = os.path.join(
        chat_vectorstore_folder, "combined_index"
    )

    manifest_path = os.path.join(
        chat_vectorstore_folder, "pdf_manifest.json"
    )

    # Restore uploaded PDF hashes after an app restart
    if os.path.exists(manifest_path):
        with open(manifest_path, "r") as file:
            saved_hashes = json.load(file)

        current_chat.pdf_hashes.update(saved_hashes)

    if pdf_hash not in current_chat.pdf_hashes:

        # Save the uploaded PDF
        pdf_path = os.path.join(
            chat_document_folder, uploaded_file.name
        )

        with open(pdf_path, "wb") as file:
            file.write(pdf_bytes)

        # Load the existing combined index, if available
        vector_store = VectorStore()

        index_file = os.path.join(
            vectorstore_path, "index.faiss"
        )

        if os.path.exists(index_file):
            vector_store.load(vectorstore_path)

        # Extract and split only the new PDF
        loader = DocumentLoader()

        documents = loader.load_pdf(pdf_path)
        
        chunks = loader.split_documents(documents)

        # Create the index or append to the existing index
        vector_store.add_documents(chunks)

        # Save the updated combined index
        vector_store.save(vectorstore_path)

        # Attach the combined index to this chat's RAG
        current_chat.rag = RAG(vector_store, model)

        # Remember this PDF
        current_chat.pdf_hashes[pdf_hash] = {
            "name": uploaded_file.name,
            "path": vectorstore_path
        }

        # Persist the PDF hashes
        with open(manifest_path, "w") as file:
            json.dump(current_chat.pdf_hashes, file, indent=4)

        # Connect the chatbot to the current chat's RAG
        st.session_state.chatbot.set_rag(current_chat.rag)

        st.sidebar.success(
            f"'{uploaded_file.name}' added to this chat's knowledge base."
        )

    else:
        # If this chat already has a combined index, load it
        if current_chat.rag is None:
            index_file = os.path.join(
                vectorstore_path, "index.faiss"
            )

            if os.path.exists(index_file):
                vector_store = VectorStore()
                vector_store.load(vectorstore_path)

                current_chat.rag = RAG(vector_store, model)
                st.session_state.chatbot.set_rag(current_chat.rag)

        st.sidebar.info("This PDF is already indexed in this chat.")


# New Chat Option
if st.sidebar.button("➕ New Chat"):

    # Create a new conversation
    new_chat = st.session_state.chat_manager.create_chat()

    # Tell chatbot to use the new conversation
    st.session_state.chatbot.set_chat(new_chat)

    # New Chat start withot PDF
    st.session_state.chatbot.set_rag(None)

    st.rerun()

# Conversation option

st.sidebar.subheader("💬 Conversations")

for chat_id, chat in list(st.session_state.chat_manager.chats.items()):

    col1, col2 = st.sidebar.columns([5, 1])

    # Open conversation
    with col1:

        if st.button(
            f"{chat.title}",
            key=f"open_{chat_id}",
            use_container_width=True
        ):

            # Switch manager to selected chat
            st.session_state.chat_manager.switch_chat(chat_id)

            # Get selected chat
            selected_chat = st.session_state.chat_manager.get_current_chat()

            # Tell chatbot to use current chat
            st.session_state.chatbot.set_chat(selected_chat)
            st.session_state.chatbot.set_rag(selected_chat.rag)

            st.rerun()

    # Delete conversation
    with col2:

        with st.popover("⋮"):

            # Rename
            new_title = st.text_input(
                "Chat title",
                value=chat.title,
                key=f"title_{chat_id}"
            )

            if st.button(
                "✏️ Rename",
                key = f"rename_{chat_id}",
                use_container_width=True
            ):

                new_title = new_title.strip()

                if new_title:

                    st.session_state.chat_manager.rename_chat(chat_id, new_title)

                    st.rerun()


            st.divider()

            # Delete

            if st.button(
                "🗑️",
                key=f"delete_{chat_id}",
                use_container_width=True
            ):

                # Delete conversation
                st.session_state.chat_manager.delete_chat(chat_id)

                # Create a new chat if no conversations remain
                if not st.session_state.chat_manager.chats:

                    new_chat = st.session_state.chat_manager.create_chat()

                    st.session_state.chatbot.set_chat(new_chat)

                    st.session_state.chatbot.set_rag(new_chat.rag)

                else:

                    # Switch chatbot to the newly active chat
                    current_chat = st.session_state.chat_manager.get_current_chat()

                    st.session_state.chatbot.set_chat(current_chat)

                    st.session_state.chatbot.set_rag(current_chat.rag)

                st.rerun()



# -----------------------------
# Main UI
# -----------------------------

st.header("ARANAVX CHATBOT 🤖")

user_input = st.chat_input("I am Helpful AI Assistant. How can i Help you?")



# -----------------------------
# Display Chat History
# -----------------------------

current_chat = st.session_state.chat_manager.get_current_chat()

if current_chat is None:
    st.error("No active conversation found. Please create a new chat.")
    st.stop()

messages = current_chat.history.get_messages()
all_sources = current_chat.history.get_sources()

source_index = 0


for message in messages:

    # User message

    if isinstance(message, HumanMessage):

        with st.chat_message("user"):

            st.write(message.content)

    # AI message
    else:

        with st.chat_message("assistant"):

            st.write(message.content)

            # Check if source exists for this AI message
            if source_index < len(all_sources):

                sources = all_sources[source_index]

            else:

                sources = []


            # Display sources
            if sources:

                with st.expander("📚 Sources"):

                    for source in sources:

                        file_name = os.path.basename(
                            source["source"]
                        )

                        page = source["page"]

                        if page is not None:

                            st.write(
                                f"📄 {file_name} — Page {page + 1}"
                            )

                        else:

                            st.write(
                                f"📄 {file_name}"
                            )


            # Move to next AI message
            source_index += 1

# -----------------------------
# Chat
# -----------------------------

if user_input:

    # Display user message
    with st.chat_message("user"):

        st.write(user_input)

    # AI response
    with st.chat_message("assistant"):

        # PDF is uploaded -> use RAG
        if current_chat.rag is not None:

            st.write_stream(
                st.session_state.chatbot.stream_rag_chat(
                    user_input
                )
            )

            # Get sources for current response
            sources = current_chat.rag.last_sources

            # Display sources
            if sources:

                with st.expander("📚 Sources"):

                    for source in sources:

                        file_name = os.path.basename(
                            source["source"]
                        )

                        page = source["page"]

                        if page is not None:

                            st.write(
                                f"📄 {file_name} — Page {page + 1}"
                            )

                        else:

                            st.write(
                                f"📄 {file_name}"
                            )

        # NO PDF -> Normal chat
        else:

            st.write_stream(
                st.session_state.chatbot.stream_chat(
                    user_input
                )
            )