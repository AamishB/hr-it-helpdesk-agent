"""LangGraph agent: an LLM that loops between reasoning and tool calls."""
import os

from langchain_core.messages import SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from app.agent.prompts import SYSTEM_PROMPT


def build_graph(tools: list):
    llm = ChatGroq(model=os.environ["GROQ_MODEL"], temperature=0, max_tokens=512, reasoning_effort="none").bind_tools(tools)

    async def agent(state: MessagesState) -> dict:
        messages = [SystemMessage(SYSTEM_PROMPT), *state["messages"]]
        response = await llm.ainvoke(messages)
        return {"messages": [response]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)  # tool call → "tools", else → END
    graph.add_edge("tools", "agent")
    return graph.compile()