"""Print the monday.com board's columns (ids + types), to wire them into the ticket backend."""
import os

import httpx
from dotenv import load_dotenv

load_dotenv()

QUERY = """
query ($ids: [ID!]) {
  boards(ids: $ids) {
    name
    columns { id title type }
  }
}
"""

response = httpx.post(
    "https://api.monday.com/v2",
    headers={
        "Authorization": os.environ["MONDAY_API_TOKEN"],
        "API-Version": os.getenv("MONDAY_API_VERSION", "2026-01"),
        "Content-Type": "application/json",
    },
    json={"query": QUERY, "variables": {"ids": [os.environ["MONDAY_BOARD_ID"]]}},
    timeout=30,
)
response.raise_for_status()
body = response.json()
if "errors" in body:
    raise SystemExit(f"monday.com API error: {body['errors']}")

board = body["data"]["boards"][0]
print(f"Board: {board['name']}")
for col in board["columns"]:
    print(f"  {col['id']:<24} {col['type']:<10} {col['title']}")