"""Smoke test: connect to the MCP server, list its tools, call a few."""
import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

URL = "http://127.0.0.1:8001/mcp"

CALLS = [
    ("get_leave_balance", {"employee_id": "E102"}),
    ("get_assigned_assets", {"employee_id": "E102"}),
    ("get_employee_profile", {"employee_id": "E999"}),                     # unknown employee
    ("get_leave_balance", {"employee_id": "E102; DROP TABLE employees"}),  # injection attempt
]


async def main() -> None:
    async with streamablehttp_client(URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("Tools:", [t.name for t in tools.tools])

            for name, args in CALLS:
                result = await session.call_tool(name, args)
                print(f"\n{name}({args})  isError={result.isError}")
                for block in result.content:
                    print(block.text)


if __name__ == "__main__":
    asyncio.run(main())