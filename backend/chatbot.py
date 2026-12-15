from backend.error_handler import handle_api_error
from backend.agent import AIAgent


class ChatBot:

    def __init__(self, model, chat, chat_manager, rag=None):

        self.model = model
        self.chat = chat
        self.chat_manager = chat_manager
        self.rag = rag

        # Initialize the AI agent
        self.agent = AIAgent(model)
        self.agent.set_rag(rag)

    def set_chat(self, chat):
        self.chat = chat

    def set_rag(self, rag):
        self.rag = rag
        self.agent.set_rag(rag)

    def generate_title(self, user_input):

        prompt = f"""
        Generate a short title for a conversation
        based on the user's message.

        Rules:
        - Maximum 5 words
        - Keep it concise
        - Do not use quotes
        - Return only the title

        User message:
        {user_input}
        """

        try:
            response = self.model.invoke(prompt)

            title = response.content.strip()

            return " ".join(title.split()[:5]) or "Untitled Chat"

        except Exception as error:

            handle_api_error(error)

            # Generate a fallback title without an API call
            return " ".join(user_input.split()[:5]) or "Untitled Chat"


    def stream_agent_chat(self, user_input):
        """Stream agent response and save complete conversation."""

        # Generate title for a new conversation
        if self.chat.title == "New Chat":

            title = self.generate_title(user_input)

            self.chat.set_title(title)

            self.chat_manager.db.save_conversation(
                self.chat.id,
                title,
                user_id=self.chat_manager.user_id
            )

        # Capture previous conversation history
        history = self.chat.history.get_messages().copy()

        # Save user message to database
        self.chat_manager.db.save_message(
            self.chat.id,
            "user",
            user_input,
            user_id=self.chat_manager.user_id
        )

        # Save user message to memory
        self.chat.history.add_user_message(user_input)

        # Collect streamed response chunks
        response_chunks = []

        try:

            # Generate real-time response
            for chunk in self.agent.stream(
                user_input,
                history
            ):

                if chunk:

                    response_chunks.append(chunk)

                    yield chunk

        except Exception as error:

            # Clear PDF sources if generation fails
            if self.rag is not None:
                self.rag.last_sources = []

            # Generate friendly error message
            error_message = handle_api_error(error)

            # Handle errors after partial streaming
            if response_chunks:

                error_message = (
                    "\n\n**Response interrupted:** "
                    + error_message
                )

            response_chunks.append(error_message)

            yield error_message

        # Combine all chunks into one response
        full_response = "".join(response_chunks)

        # Copy PDF sources for this response
        sources = (
            [source.copy() for source in self.rag.last_sources]
            if self.rag is not None
            else []
        )

        # Persist complete assistant response
        self.chat_manager.db.save_message(
            self.chat.id,
            "assistant",
            full_response,
            user_id=self.chat_manager.user_id
        )

        # Save assistant response and sources to memory
        self.chat.history.add_ai_message(
            full_response,
            sources
        )
