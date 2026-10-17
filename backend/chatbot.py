from backend.memory import ChatHistory
from langchain_core.messages import SystemMessage

class ChatBot:

    def __init__(self, model, chat, chat_manager, rag=None):

        # Store the LLM model used to generate responses
        self.model = model

        # Store the current chat conversation
        self.chat = chat

        # Store chat manager
        self.chat_manager = chat_manager

        # Store rag
        self.rag = rag

        # Define the system instruction for AI assistant
        self.system_message = SystemMessage(content = "You are a helpful AI Assistant.")


    def set_chat(self, chat):
        self.chat = chat

    def set_rag(self, rag):
            self.rag = rag

    def generate_title(self, user_input):

        prompt = f"""
        Generate a short title for a conversationbased on the user's message.

        Rules:
        - Maximum 5 words
        - Keep it concise
        - Do not use quotes
        - Return only thee title

        User message:
        {user_input}
        """

        response = self.model.invoke(prompt)

        return response.content.strip()


    def stream_chat(self, user_input):

        # Generate title only if the first message
        if self.chat.title == "New Chat":

            title = self.generate_title(user_input)

            self.chat.set_title(title)

            # Update the title in database
            self.chat_manager.db.save_conversation(
                self.chat.id,
                title,
                user_id=self.chat_manager.user_id
            )

        # Add user message to the chat history
        self.chat.history.add_user_message(user_input)

        # Save user message to the database
        self.chat_manager.db.save_message(
            self.chat.id,
            "user",
            user_input,
            user_id=self.chat_manager.user_id
        )

        # Complete conversation including system message and previous messages
        messages = [
            self.system_message,
            *self.chat.history.get_messages()
        ]

        # Store complete response

        full_response = ""

        # Stream response chunk from LLM
        for chunk in self.model.stream(messages):

            # Get text from the current chunk
            content = chunk.content

            # Add chunk to the complete response
            full_response += content

            # Yield chunk to streamlit
            yield content

        # Save complete AI response to chat history
        self.chat.history.add_ai_message(full_response)

        # Save AI message to the database
        self.chat_manager.db.save_message(
            self.chat.id,
            "assistant",
            full_response,
            user_id=self.chat_manager.user_id
        )


    def rag_chat(self, user_input):

        # Check if RAG is available
        if self.rag is None:
            return "Please upload a pdf"

        # Generate answer using uploaded pdf
        response = self.rag.answer(user_input)

        return response

    def stream_rag_chat(self, user_input):

        # Generate title only if the first message
        if self.chat.title == "New Chat":
    
            title = self.generate_title(user_input)
        
            self.chat.set_title(title)
        
            # Update the title in database
            self.chat_manager.db.save_conversation(
                self.chat.id,
                title,
                user_id=self.chat_manager.user_id
            )

        # Check if RAG is available
        if self.rag is None:
            yield "Please upload a PDF first."
            return

        # Save existing history before adding current question
        history = self.chat.history.get_messages()

        # Add user message to chat history
        self.chat.history.add_user_message(
            user_input
        )

        # Save user message to database
        self.chat_manager.db.save_message(
            self.chat.id,
            "user",
            user_input,
            user_id=self.chat_manager.user_id
        )

        # Store complete response
        full_response = ""

        # Stream RAG response
        for chunk in self.rag.stream_answer(
            user_input,
            history
        ):

            # Add chunk to complete response
            full_response += chunk

            # Send chunk to Streamlit
            yield chunk


        # Save complete AI response and Sources to chat history
        self.chat.history.add_ai_message(
            full_response,
            self.rag.last_sources
        )

        # Save AI response to database
        self.chat_manager.db.save_message(
            self.chat.id,
            "assistant",
            full_response,
            user_id=self.chat_manager.user_id
        )


    def clear_history(self):

        # Clear all previous messages and start new conversation
        self.chat.history.clear()

