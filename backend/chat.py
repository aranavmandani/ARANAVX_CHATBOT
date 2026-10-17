from backend.memory import ChatHistory


# Each chat conversation has {chat_id, title, chat_history}
class Chat:

    def __init__(self, chat_id, title="New Chat"):

        # Unique id for the conversation
        self.id = chat_id

        # Title display in the sidebar
        self.title = title

        # Conversation history
        self.history = ChatHistory()

        # RAG system belonging to this conversation
        self.rag = None

        # Track uploaded PDFs for this conversation
        self.pdf_hashes = {}
    

    def set_title(self, title):

        # Update the conversation title
        self.title = title