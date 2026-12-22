"""Interactive terminal chat with the agent, for manual testing."""
import asyncio

from dotenv import load_dotenv

load_dotenv()

import logging  # noqa: E402

logging.basicConfig(level=logging.WARNING, format="  [%(name)s] %(message)s")
logging.getLogger("app").setLevel(logging.INFO)

from langchain_core.messages import HumanMessage  # noqa: E402

from app.agent.graph import build_graph  # noqa: E402
from app.agent.tools import load_mcp_tools, search_policies  # noqa: E402

async def main() -> None:
    tools = [search_policies, *await load_mcp_tools()]
    graph = build_graph(tools)
    
    print(f"Loaded tools: {[t.name for t in tools]}")
    print("HR/IT Helpdesk. Type 'exit' to quit.\n")

    while True:
        question = input("You: ").strip()
        if question.lower() in {"exit", "quit"}:
            break
        if not question:
            continue

        try:
            result = await graph.ainvoke(
                {"messages": [HumanMessage(question)]},
                config={"recursion_limit": 10},
            )
        except Exception as exc:  # LLM/network failures must not kill the session
            print(f"\nAgent: Sorry, I couldn't process that right now ({type(exc).__name__}). Please try again.\n")
            continue
        
        for msg in result["messages"]:
            for call in getattr(msg, "tool_calls", None) or []:
                print(f"  [tool] {call['name']}({call['args']})")
        print(f"\nAgent: {result['messages'][-1].content}\n")
        
        
if __name__ == "__main__":
    asyncio.run(main())