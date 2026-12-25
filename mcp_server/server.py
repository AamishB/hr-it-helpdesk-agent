"""MCP server exposing typed, read-only HR/IT tools over Postgres."""
import os
from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from mcp_server.db import fetch_all, execute_returning

EmployeeId = Annotated[
    str,
    Field(pattern=r"^E\d{3}$", description="Employee ID, e.g. E102"),
]

mcp = FastMCP(
    "hr-it-helpdesk",
    host=os.getenv("MCP_HOST", "127.0.0.1"),
    port=int(os.getenv("MCP_PORT", "8001")),
    stateless_http=True,
)


def _not_found(employee_id: str) -> dict:
    return {"error": f"No employee found with ID {employee_id}."}


def _employee_exists(employee_id: str) -> bool:
    rows = fetch_all(
        "SELECT 1 FROM helpdesk.employees WHERE employee_id = %s", (employee_id,)
    )
    return bool(rows)


@mcp.tool()
def get_employee_profile(employee_id: EmployeeId) -> dict:
    """Get an employee's work profile: name, department, job title, manager,
    location and join date. Does not return personal contact details."""
    rows = fetch_all(
        """
        SELECT e.employee_id, e.full_name, e.department, e.job_title,
               m.full_name AS manager_name, e.location,
               e.join_date::text AS join_date
        FROM helpdesk.employees e
        LEFT JOIN helpdesk.employees m ON m.employee_id = e.manager_id
        WHERE e.employee_id = %s
        """,
        (employee_id,),
    )
    return rows[0] if rows else _not_found(employee_id)


@mcp.tool()
def get_leave_balance(employee_id: EmployeeId, year: int | None = None) -> dict:
    """Get an employee's leave balance (annual, sick, casual): days entitled,
    used and remaining. If year is omitted, returns the latest year on record."""
    if not _employee_exists(employee_id):
        return _not_found(employee_id)
    rows = fetch_all(
        """
        SELECT year, leave_type, entitled, used, remaining
        FROM helpdesk.leave_balances
        WHERE employee_id = %s
          AND year = COALESCE(%s::int,
                (SELECT max(year) FROM helpdesk.leave_balances WHERE employee_id = %s))
        ORDER BY leave_type
        """,
        (employee_id, year, employee_id),
    )
    if not rows:
        return {"error": f"No leave records for {employee_id} in {year}."}
    return {
        "employee_id": employee_id,
        "year": rows[0]["year"],
        "balances": [
            {k: r[k] for k in ("leave_type", "entitled", "used", "remaining")}
            for r in rows
        ],
    }


@mcp.tool()
def get_assigned_assets(employee_id: EmployeeId) -> dict:
    """List IT assets (laptops, monitors, phones) assigned to an employee,
    including warranty end date and whether the warranty has expired."""
    if not _employee_exists(employee_id):
        return _not_found(employee_id)
    rows = fetch_all(
        """
        SELECT asset_tag, asset_type, model,
               assigned_on::text AS assigned_on,
               warranty_until::text AS warranty_until,
               warranty_until < CURRENT_DATE AS warranty_expired
        FROM helpdesk.it_assets
        WHERE employee_id = %s
        ORDER BY asset_type
        """,
        (employee_id,),
    )
    return {"employee_id": employee_id, "assets": rows}

@mcp.tool()
def create_ticket(
    employee_id: EmployeeId,
    category: Literal["HR", "IT"],
    summary: Annotated[str, Field(min_length=10, max_length=300)],
    priority: Literal["low", "medium", "high"] = "medium",
) -> dict:
    """Create an HR or IT support ticket for an employee. Only call this when the
    user explicitly asks for a ticket or agrees to one. Priority: high = unable to
    work, medium = default, low = minor issue."""
    if not _employee_exists(employee_id):
        return _not_found(employee_id)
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


if __name__ == "__main__":
    mcp.run(transport="streamable-http")