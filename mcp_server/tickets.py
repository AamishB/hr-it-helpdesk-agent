"""Ticket backends: Postgres (default), optionally mirrored to a monday.com board."""
import json
import logging
import os

import httpx

from mcp_server.db import execute_returning

log = logging.getLogger(__name__)

MONDAY_URL = "https://api.monday.com/v2"
CREATE_ITEM = """
mutation ($board: ID!, $name: String!, $values: JSON!) {
  create_item(board_id: $board, item_name: $name, column_values: $values) { id url }
}
"""


def _save_locally(employee_id: str, category: str, summary: str, priority: str) -> dict:
    row = execute_returning(
        """
        INSERT INTO helpdesk.tickets (employee_id, category, priority, summary)
        VALUES (%s, %s, %s, %s)
        RETURNING ticket_id, status, created_at::text AS created_at
        """,
        (employee_id, category, priority, summary),
    )[0]
    return {
        "ticket_ref": f"TKT-{row['ticket_id']:05d}",
        "status": row["status"],
        "category": category,
        "priority": priority,
        "created_at": row["created_at"],
    }


def column_values(employee_id: str, category: str, priority: str, summary: str) -> dict:
    """Map a ticket onto the board's columns (ids come from .env)."""
    return {
        os.environ["MONDAY_COL_EMPLOYEE"]: employee_id,
        os.environ["MONDAY_COL_CATEGORY"]: {"label": category},
        os.environ["MONDAY_COL_PRIORITY"]: {"label": priority.capitalize()},
        os.environ["MONDAY_COL_SUMMARY"]: {"text": summary},
    }


def _mirror_to_monday(ticket: dict, employee_id: str, summary: str) -> str:
    """Create the monday.com item and return its URL. Raises on any failure."""
    values = column_values(employee_id, ticket["category"], ticket["priority"], summary)
    response = httpx.post(
        MONDAY_URL,
        headers={
            "Authorization": os.environ["MONDAY_API_TOKEN"],
            "API-Version": os.getenv("MONDAY_API_VERSION", "2026-01"),
            "Content-Type": "application/json",
        },
        json={
            "query": CREATE_ITEM,
            "variables": {
                "board": os.environ["MONDAY_BOARD_ID"],
                "name": ticket["ticket_ref"],
                "values": json.dumps(values),
            },
        },
        timeout=15,
    )
    response.raise_for_status()
    body = response.json()
    if "errors" in body:
        raise RuntimeError(f"monday.com API error: {body['errors']}")
    return body["data"]["create_item"]["url"]


def create(employee_id: str, category: str, summary: str, priority: str) -> dict:
    ticket = _save_locally(employee_id, category, summary, priority)
    if os.getenv("TICKET_BACKEND", "postgres") != "monday":
        return ticket
    try:
        ticket["monday_url"] = _mirror_to_monday(ticket, employee_id, summary)
        ticket["monday_sync"] = "ok"
    except Exception:
        log.exception("monday.com sync failed for %s", ticket["ticket_ref"])
        ticket["monday_sync"] = "failed"
    return ticket