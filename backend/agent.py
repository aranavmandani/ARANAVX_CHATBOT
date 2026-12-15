from langgraph.prebuilt import create_react_agent
from langchain_core.tools import tool
from langchain_tavily import TavilySearch
from backend.tools import calculator, current_datetime
from dotenv import load_dotenv
load_dotenv()

class AIAgent:
    def __init__(self, model):
        self.model = model
        self.rag = None


        # Create a tool that uses this agent's own RAG instance.
        @tool
        def search_uploaded_pdf(question: str) -> str:
            """Search the current user's uploaded PDF documents."""
            if self.rag is None:
                return "No PDF is currently available. Please upload a PDF first."

            try:
                answer = self.rag.answer(question)
                sources = self.rag.last_sources or []

                if sources:
                    source_lines = []
                    for source in sources:
                        name = source.get("source", "Unknown")
                        page = source.get("page")

                        if page is not None:
                            source_lines.append(f"- {name}, page {page}")
                        else:
                            source_lines.append(f"- {name}")

                    return f"{answer}\n\nSources:\n" + "\n".join(source_lines)

                return answer

            except Exception as error:
                return f"PDF search failed: {error}"

        # web search tool
        web_search = TavilySearch(
            max_results = 5
        )

        # All tools available to the LangGraph agent
        self.tools = [
            calculator,
            current_datetime,
            search_uploaded_pdf,
            web_search
        ]

        self.graph = create_react_agent(
            model=self.model,
            tools=self.tools,
            prompt=(
                """Tool selection rules:
                - Use web search for current events, recent news, latest releases,
                and questions requiring up-to-date online information.
                - Use the PDF search tool for questions about the user's uploaded PDFs.
                - Use the calculator for mathematical calculations.
                - Use the date/time tool for current date and time.
                - When using web search, base your answer on the returned results.
                - If the results are insufficient, clearly state the limitation.
                - Never invent URLs or claim you searched the web when you did not.
                - For PDF follow-up questions, use conversation history to formulate a 
                complete standalone search question.
                - Explain mathematical results clearly.
                - Use readable mathematical expressions.
                - Avoid raw LaTeX commands when plain text is sufficient."""
            ),
        )

    def set_rag(self, rag):
        self.rag = rag

    def run(self, user_input, history=None):
        from langchain_core.messages import HumanMessage

        #Clear PDF sources from the previous request
        if self.rag is not None:
            self.rag.last_sources = []

        # Include previous conversation messages
        messages = list(history or [])

        # Add the current user message exactly once
        messages.append(HumanMessage(content=user_input))

        # Run the agent with the conversation context
        result = self.graph.invoke({
            "messages": messages
        })

        # Return the letest assistant response
        for message in reversed(result["messages"]):
            if message.type == "ai" and message.content:
                return message.content

        return "Sorry, I couldn't generate a response."