"""Tools the agent can call: policy search (RAG) and HR/IT data (MCP)."""
import os

from langchain_core.tools import tool
from langchain_mcp_adapters.client import MultiServerMCPClient

from app.rag.retriever import retrieve


@tool
def search_policies(query: str) -> str:
    """Search the company's HR and IT policy documents (leave, remote work,
    IT security, IT equipment and support). Use for any question about rules,
    entitlements, procedures or deadlines. Returns numbered excerpts with sources."""
    chunks = retrieve(query)
    if not chunks:
        return "NO_RELEVANT_POLICY_FOUND"
    return "\n\n".join(
        f"[{i}] Source: {c.citation}\n{c.content}" for i, c in enumerate(chunks, 1)
    )


async def load_mcp_tools() -> list:
    """Connect to the MCP server and return its tools as LangChain tools."""
    client = MultiServerMCPClient(
        {
            "helpdesk": {
                "url": os.getenv("MCP_SERVER_URL", "http://127.0.0.1:8001/mcp"),
                "transport": "streamable_http",
            }
        }
    )
    return await client.get_tools()