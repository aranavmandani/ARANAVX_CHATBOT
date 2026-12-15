
from langgraph.prebuilt import create_react_agent
from langchain_core.tools import tool
from langchain_tavily import TavilySearch
from langchain_core.messages import HumanMessage
from langchain_core.messages.utils import (
    trim_messages,
    count_tokens_approximately
)

from backend.tools import calculator, current_datetime
from backend.error_handler import handle_api_error

from dotenv import load_dotenv

load_dotenv()

# Maximum approximate tokens for conversation history
MAX_HISTORY_TOKENS = 2000

# Maximum number of previous messages
MAX_HISTORY_MESSAGES = 12

class AIAgent:

    def __init__(self, model):
        self.model = model
        self.rag = None

        # Create a tool that uses this agent's own RAG instance
        @tool
        def search_uploaded_pdf(question: str) -> str:
            """Search the current user's uploaded PDF documents."""

            if self.rag is None:
                return (
                    "No PDF is currently available. "
                    "Please upload a PDF first."
                )

            try:
                answer = self.rag.answer(question)
                sources = self.rag.last_sources or []

                if sources:
                    source_lines = []

                    for source in sources:
                        name = source.get("source", "Unknown")
                        page = source.get("page")

                        if page is not None:
                            source_lines.append(
                                f"- {name}, page {page}"
                            )
                        else:
                            source_lines.append(f"- {name}")

                    return (
                        f"{answer}\n\nSources:\n"
                        + "\n".join(source_lines)
                    )

                return answer

            except Exception as error:

                if self.rag is not None:
                    self.rag.last_sources = []

                return (
                    "PDF search failed. "
                    + handle_api_error(error)
                )

        # Web search tool
        web_search = TavilySearch(
            max_results=3,
            search_depth="basic",
            include_answers=False,
            include_raw_content=False
        )

        # All tools available to the LangGraph agent
        self.tools = [
            calculator,
            current_datetime,
            search_uploaded_pdf,
            web_search
        ]

        # Initialize LangGraph ReAct agent
        self.graph = create_react_agent(
            model=self.model,
            tools=self.tools,
            prompt=(
                """Tool selection rules:

                - Use web search for current events, recent news,
                  latest releases, and questions requiring
                  up-to-date online information.

                - Use the PDF search tool for questions about
                  the user's uploaded PDFs.

                - Use the calculator for mathematical calculations.

                - Use the date/time tool for current date and time.

                - When using web search, base your answer on
                  the returned results.

                - If the results are insufficient, clearly
                  state the limitation.

                - Never invent URLs or claim you searched
                  the web when you did not.

                - For PDF follow-up questions, use conversation
                  history to formulate a complete standalone
                  search question.

                - Explain mathematical results clearly.

                - Use readable mathematical expressions.

                - Avoid raw LaTeX commands when plain text
                  is sufficient.
                """
            )
        )

    def prepare_history(self, history=None):
        """Limit conversation history sent to LLM."""

        messages = list(history or [])

        if not messages:
            return []

        # Keep only recent messages
        messages = messages[-MAX_HISTORY_MESSAGES:]

        # Trim history based on approximate token count
        messages = trim_messages(
            messages,
            max_tokens=MAX_HISTORY_TOKENS,
            strategy="last",
            token_counter=count_tokens_approximately,
            start_on="human",
            allow_partial=False
        )

        return messages

    def set_rag(self, rag):
        """Set the current RAG instance."""

        self.rag = rag

    def run(self, user_input, history=None):
        """Execute the AI agent and return its response."""

        # Clear previous PDF sources
        if self.rag is not None:
            self.rag.last_sources = []

        # Prepare limited conversation history
        messages = self.prepare_history(history)

        # Add the current user question exactly once
        messages.append(
            HumanMessage(content=user_input)
        )

        # Run the LangGraph agent
        result = self.graph.invoke({
            "messages": messages
        })

        # Return the latest assistant response
        for message in reversed(result["messages"]):

            if message.type == "ai" and message.content:
                return message.content

        return "Sorry, I couldn't generate a response."