from backend.llm import LLM
from backend.agent import AIAgent

agent = AIAgent(LLM().model())

print(agent.run("Calculate 245 * 36"))
print(agent.run("What is the current date and time in India?"))
print(agent.run("Summarize my uploaded PDF"))