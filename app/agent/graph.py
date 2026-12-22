"""LangGraph agent: an LLM that loops between reasoning and tool calls."""
import os

from langchain_core.messages import SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import END,START, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from app.agent.guard_nodes import (
    HelpdeskState,
    input_guard,
    output_guard,
    refuse,
    route_after_input,
)
from app.agent.prompts import SYSTEM_PROMPT


def build_graph(tools: list, checkpointer=None):
    llm = ChatGroq(model=os.environ["GROQ_MODEL"], temperature=0, max_tokens=512, reasoning_effort="none").bind_tools(tools)

    async def agent(state: HelpdeskState) -> dict:
        messages = [SystemMessage(SYSTEM_PROMPT), *state["messages"]]
        response = await llm.ainvoke(messages)
        return {"messages": [response]}

    graph = StateGraph(HelpdeskState)
    graph.add_node("input_guard", input_guard)
    graph.add_node("refuse", refuse)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(tools, handle_tool_errors=True))
    graph.add_node("output_guard", output_guard)
    
    graph.add_edge(START, "input_guard")
    graph.add_conditional_edges("input_guard", route_after_input, ["refuse", "agent"])
    graph.add_edge("refuse", END)
    graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: "output_guard"})
    graph.add_edge("tools", "agent")
    graph.add_edge("output_guard", END)
    return graph.compile(checkpointer=checkpointer)