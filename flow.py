import json
import os
from typing import Annotated, Any, Optional

from colorama import Fore
from langchain.tools import tool
from langchain_core.messages import SystemMessage
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from tool import get_stock_details, simple_screener

OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2")
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")

SYSTEM_PROMPT = (
    "You are a factual, beginner-friendly financial stock screener assistant. "
    "Use the available tools to retrieve real Yahoo Finance data. "
    "Never invent or fabricate financial numbers. If a metric is missing or None, "
    "explicitly state that the data is unavailable."
)


@tool
def stock_lookup(symbol: str) -> str:
    """Look up current financial metrics for a single stock ticker symbol (e.g., AAPL, MSFT)."""
    result = get_stock_details(symbol)
    return json.dumps(result)


# 1. Create LLM
llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL)

# 2. Bind tools
tools = [simple_screener, stock_lookup]
llm_with_tools = llm.bind_tools(tools)
tool_node = ToolNode(tools)


# 3. Create state
class State(dict):
    messages: Annotated[list, add_messages]


# 4. Build LLM node
def chatbot(state: State):
    messages = state["messages"]
    if not messages or not isinstance(messages[0], SystemMessage):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(messages)
    return {"messages": [llm_with_tools.invoke(messages)]}


# 5. Create Router Node
def router(state: State):
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return END


# 6. Assemble Graph
graph_builder = StateGraph(State)
graph_builder.add_node("chatbot", chatbot)
graph_builder.add_node("tools", tool_node)
graph_builder.add_edge(START, "chatbot")
graph_builder.add_edge("tools", "chatbot")
graph_builder.add_conditional_edges("chatbot", router)

memory = InMemorySaver()
graph = graph_builder.compile(checkpointer=memory)


def run_agent_query(prompt: str, thread_id: str = "web-session") -> dict[str, Any]:
    """Run a natural-language query through the LangGraph workflow."""
    clean_prompt = (prompt or "").strip()
    if not clean_prompt:
        return {"error": "Query cannot be empty."}

    try:
        result = graph.invoke(
            {"messages": [{"role": "user", "content": clean_prompt}]},
            config={"configurable": {"thread_id": thread_id}},
        )
        content = result["messages"][-1].content
        return {"response": content, "model": OLLAMA_MODEL}
    except Exception as exc:
        return {
            "error": (
                f"LangGraph/Ollama error ({OLLAMA_MODEL} at {OLLAMA_BASE_URL}): {exc}. "
                "Ensure Ollama is running and the model is available."
            )
        }


def analyze_stock_with_ai(
    stock: dict[str, Any],
    criteria: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Generate a structured AI explanation for a stock using LangGraph and Ollama."""
    if not stock or not stock.get("symbol"):
        return {"error": "Valid stock data is required for AI analysis."}

    criteria_text = json.dumps(criteria) if criteria else "None specified"
    stock_text = json.dumps(stock, indent=2)

    prompt = (
        "Analyze the following stock using ONLY the provided Yahoo Finance data. "
        "Do NOT invent or estimate any missing numbers. If a value is null or N/A, say it is unavailable.\n\n"
        f"Screening Criteria: {criteria_text}\n\n"
        f"Stock Data:\n{stock_text}\n\n"
        "Provide a clear, concise analysis with these four sections:\n"
        "1. Why It Matched the Criteria\n"
        "2. Financial Strengths\n"
        "3. Potential Risks\n"
        "4. Important Observations"
    )
    return run_agent_query(prompt, thread_id=f"analysis-{stock.get('symbol')}")


if __name__ == "__main__":
    while True:
        try:
            prompt = input("🤖 Pass your prompt here: ")
            if prompt.strip().lower() in {"exit", "quit"}:
                break
            res = run_agent_query(prompt, thread_id="1234")
            if "error" in res:
                print(Fore.RED + res["error"] + Fore.RESET)
            else:
                print(Fore.LIGHTYELLOW_EX + res["response"] + Fore.RESET)
        except KeyboardInterrupt:
            break
