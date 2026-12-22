"""Database access for the MCP server, using the least-privilege mcp_app role."""
import os

import psycopg
from dotenv import load_dotenv
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row

load_dotenv()


def _conninfo() -> str:
    return make_conninfo(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["MCP_DB_USER"],
        password=os.environ["MCP_DB_PASSWORD"],
    )


def fetch_all(query: str, params: tuple = ()) -> list[dict]:
    """Run a parameterized query and return rows as dicts."""
    with psycopg.connect(_conninfo(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall()
        
def execute_returning(query: str, params: tuple = ()) -> list[dict]:
    """Run a write query with RETURNING; committed when the connection block exits."""
    with psycopg.connect(_conninfo(), row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall()