from backend.chat import Chat
from backend.database import Database
import uuid

class ChatManager:

    def __init__(self, user_id):

        # store user_id for associating conversations with a specific user
        self.user_id = user_id

        # Store all Conversation -> {chat_id: history}
        self.chats = {}

        # ID of the currently active conversation
        self.current_chat_id = None

        # Database for persistent storage
        self.db = Database()

    def create_chat(self, title = "New Chat"):

        # Generate a unique id
        chat_id = str(uuid.uuid4())

        # Create a new chat object
        chat = Chat(chat_id, title)

        # Store the chat
        self.chats[chat_id] = chat

        # Mart the new chat active
        self.current_chat_id = chat_id

        # Save the conversation to the database
        self.db.save_conversation(
            chat_id,
            title,
            self.user_id
        )

        return chat

    def get_current_chat(self):

        if self.current_chat_id is None:
            return None

        return self.chats[self.current_chat_id]

    def switch_chat(self, chat_id):

        # Switch to selected conversation
        if chat_id in self.chats:
            self.current_chat_id = chat_id
        
    def save_user_message(self, message):

        chat = self.get_current_chat()

        self.db.save_message(
            chat.id,
            "user",
            message,
            self.user_id
        )

    def save_ai_message(self, message):

        chat = self.get_current_chat()

        self.db.save_message(
            chat.id,
            "assistant",
            message,
            self.user_id
        )

    def load_chats(self):

        # Get conversations from database
        conversations = self.db.get_conversations(self.user_id)

        for chat_id, title in conversations:

            # Create chat object
            chat = Chat(chat_id, title)

            # Get messages for this conversations
            messages = self.db.get_messages(chat_id, self.user_id)

            # Restore message into ChatHistory
            for role, content in messages:

                if role == 'user':
                    chat.history.add_user_message(content)
                elif role == 'assistant':
                    chat.history.add_ai_message(content)

            # Store chat in ChatManager

            self.chats[chat_id] = chat

        # Restore an active conversation after app restart
        if conversations:
            self.current_chat_id = conversations[-1][0]
        else:
            self.current_chat_id = None

    def delete_chat(self, chat_id):

        # Check whether chat exits
        if chat_id not in self.chats:
            return

        # Delete from database
        self.db.delete_conversation(chat_id, self.user_id)

        # Delete from memory
        del self.chats[chat_id]

        # If deleted chat was active
        if self.current_chat_id == chat_id:

            # select another available chat
            if self.chats:
                self.current_chat_id = next(iter(self.chats))

            else:
                self.current_chat_id = None

    def rename_chat(self, chat_id, new_title):

        if chat_id not in self.chats:
            return

        # Update title in memory
        self.chats[chat_id].set_title(new_title)

        # Update title in database
        self.db.rename_conversation(chat_id, new_title, self.user_id)

