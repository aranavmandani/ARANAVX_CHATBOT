from langchain_core.messages import HumanMessage, AIMessage, BaseMessage

class ChatHistory:

    def __init__(self):
        # Store all user message and AI message in conversation history
        self.messages: list[BaseMessage] = []

        # Store all souces
        self.sources = []

    def add_user_message(self, message: str):
        # Add the user's message to the chat history
        self.messages.append(
            HumanMessage(content=message)
        )

    def add_ai_message(self, message: str, sources=None):
        # Add the AI's message to the chat history
        self.messages.append(
            AIMessage(content=message)
        )

        if sources is not None:
            self.sources.append(sources)
        else:
            self.sources.append([])
            

    def get_messages(self):
        # Return the complete conversation history
        return self.messages

    def get_sources(self):
        # Return the sources
        return self.sources

    def clear(self):
        # Clear all messages to start a new conversation
        self.messages = []

        self.sources = []
        