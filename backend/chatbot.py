from backend.memory import ChatHistory
from backend.tools import calculator
from langchain_core.messages import SystemMessage, ToolMessage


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
        self.system_message = SystemMessage(
            content="""
            You are a helpful AI assistant.

            For mathematical calculations:
            - Use the calculator tool whenever accurate arithmetic is needed.
            - Explain the result clearly.
            - Write fractions using simple text such as 14/902 = 7/451.
            - Avoid raw LaTeX commands such as \\displaystyle and \\frac.
            - Use readable plain text for mathematical expressions.
            """
        )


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
        - Return only the title

        User message:
        {user_input}
        """

        response = self.model.invoke(prompt)

        return response.content.strip()



    def stream_chat(self, user_input):

        # Generate a title only for a new conversation
        if self.chat.title == "New Chat":
            title = self.generate_title(user_input)
            self.chat.set_title(title)

            self.chat_manager.db.save_conversation(
                self.chat.id,
                title,
                user_id=self.chat_manager.user_id
            )

        # Add and persist the user's message
        self.chat.history.add_user_message(user_input)

        self.chat_manager.db.save_message(
            self.chat.id,
            "user",
            user_input,
            user_id=self.chat_manager.user_id
        )

        # Prepare conversation history
        messages = [
            self.system_message,
            *self.chat.history.get_messages()
        ]

        # Make the calculator available to the model
        tool_model = self.model.bind_tools([calculator])

        # Ask the model whether it needs a tool
        response = tool_model.invoke(messages)

        full_response = ""

        # Execute requested tool calls
        if response.tool_calls:

            # Include the model's tool request in the conversation
            messages.append(response)

            for tool_call in response.tool_calls:

                if tool_call["name"] == "calculator":
                    result = calculator.invoke(tool_call["args"])
                else:
                    result = "Error: Requested tool is unavailable."

                # Return the tool result to the model
                messages.append(
                    ToolMessage(
                        content=str(result),
                        tool_call_id=tool_call["id"]
                    )
                )

            # Generate and stream the final answer
            for chunk in self.model.stream(messages):
                content = chunk.content

                if isinstance(content, str) and content:
                    full_response += content
                    yield content

        else:
            # The model answered without needing a tool
            content = response.content

            if isinstance(content, str):
                full_response = content
                yield content

        # Save the final assistant response
        self.chat.history.add_ai_message(full_response)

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

