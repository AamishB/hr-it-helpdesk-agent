"""One entry point for asking the agent: used by the HTTP API (text and voice)."""
import logging
from dataclasses import dataclass

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver

from app.agent.graph import build_graph
from app.agent.tools import load_mcp_tools, search_policies

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class AskResult:
    answer: str
    blocked: str | None
    tools: list[str]


class HelpdeskAgent:
    def __init__(self, graph) -> None:
        self._graph = graph

    @classmethod
    async def create(cls) -> "HelpdeskAgent":
        tools = [search_policies, *await load_mcp_tools()]
        return cls(build_graph(tools, checkpointer=InMemorySaver()))

    async def ask(self, session_id: str, text: str) -> AskResult:
        config = {"configurable": {"thread_id": session_id}, "recursion_limit": 10}
        result = await self._graph.ainvoke({"messages": [HumanMessage(text)]}, config=config)

        turn = []
        for msg in reversed(result["messages"]):
            if isinstance(msg, HumanMessage):
                break
            turn.append(msg)
        tools = [c["name"] for m in turn for c in (getattr(m, "tool_calls", None) or [])]

        log.info("session=%s blocked=%s tools=%s", session_id[:8], result.get("blocked"), tools)
        return AskResult(result["messages"][-1].content, result.get("blocked"), tools)