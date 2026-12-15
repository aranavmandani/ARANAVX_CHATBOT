from langchain_core.prompts import ChatPromptTemplate


class RAG:

    def __init__(self, vector_store, llm):

        # Store vector store
        self.vector_store = vector_store

        # Store LLM
        self.llm = llm

        # Store last sources
        self.last_sources = []

        # Prompt for answering questions
        self.prompt = ChatPromptTemplate.from_template(
            """
            You are a helpful AI assistant.

            Answer the user's question using only the provided context.

            If the answer cannot be found in the context, say:
            "I couldn't find the answer in the uploaded document."

            Context:
            {context}

            Question:
            {question}

            Answer:
            """
        )

        # Prompt for rewriting follow-up questions
        self.rewrite_prompt = ChatPromptTemplate.from_template(
            """
            Given the conversation history and the user's latest question,
            rewrite the latest question as a standalone question.

            Rules:
            - Preserve the original meaning.
            - Use information from the conversation history when necessary.
            - If the question is already standalone, return it unchanged.
            - Return only the rewritten question.
            - Do not provide an answer.

            Conversation history:
            {history}

            Latest question:
            {question}
            """
        )


    def rewrite_question(self, question, history):

        # Create rewrite prompt
        prompt_messages = self.rewrite_prompt.format_messages(
            history=history,
            question=question
        )

        # Ask LLM to rewrite question
        response = self.llm.invoke(
            prompt_messages
        )

        # Return only text
        return response.content.strip()

    def needs_rewrite(self, question):

        follow_up_words = {"it", "its", "they", "them", "this", "that", "these", "those", "he", "she", "his", "her", "their", "above", "previous", "earlier", "also", "more", "why", "how about"}

        words = set(question.lower().replace("?", "").replace(".", "").split())

        return bool(words.intersection(follow_up_words))
    
    def answer(self, question):

        # Clear previous sources
        self.last_sources = []

        # Retrieve relevant chunks
        documents = self.vector_store.search(
            question,
            k=3
        )

        # Get sources
        sources = []

        for document in documents:

            source = document.metadata.get(
                "source",
                "Unknown"
            )

            page = document.metadata.get(
                "page",
                None
            )

            sources.append({
                "source": source,
                "page": page
            })


        # Remove duplicate sources
        unique_sources = []

        for source in sources:

            if source not in unique_sources:
                unique_sources.append(source)


        # Create context
        context_parts = []

        for document in documents:

            context_parts.append(
                document.page_content
            )

        context = "\n\n".join(
            context_parts
        )


        # Create answer prompt
        prompt_messages = self.prompt.format_messages(
            context=context,
            question=question
        )


        # Generate answer
        response = self.llm.invoke(
            prompt_messages
        )

        # Store sources after sucessful answer generation
        self.last_sources = unique_sources

        return response.content


    def stream_answer(self, question, history):

        # Clear previous sources
        self.last_sources = []

        # Convert chat history to text
        history_parts = []

        for chat_message in history:

            history_parts.append(
                f"{chat_message.type}: "
                f"{chat_message.content}"
            )

        history_text = "\n".join(
            history_parts
        )


        # Rewrite question
        if self.needs_rewrite(question):
            standalone_question = self.rewrite_question(
                question,
                history_text
            )
        else:
            standalone_question = question


        # Retrieve relevant chunks
        documents = self.vector_store.search(
            standalone_question,
            k=3
        )


        # Get sources
        sources = []

        for document in documents:

            source = document.metadata.get(
                "source",
                "Unknown"
            )

            page = document.metadata.get(
                "page",
                None
            )

            sources.append({
                "source": source,
                "page": page
            })


        # Remove duplicate sources
        unique_sources = []

        for source in sources:

            if source not in unique_sources:
                unique_sources.append(source)

        self.last_sources = unique_sources


        # Combine retrieved documents
        context_parts = []

        for document in documents:

            context_parts.append(
                document.page_content
            )

        context = "\n\n".join(
            context_parts
        )

        # Create answer prompt
        prompt_messages = self.prompt.format_messages(
            context=context,
            question=standalone_question
        )


        # Stream response
        for chunk in self.llm.stream(
            prompt_messages
        ):

            content = chunk.content

            if content:

                yield content



