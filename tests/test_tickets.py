import pytest

from mcp_server import tickets

TICKET = {"ticket_ref": "TKT-00042", "status": "open", "category": "IT",
          "priority": "high", "created_at": "2026-12-30"}


@pytest.fixture
def monday_columns(monkeypatch):
    for key, value in {"MONDAY_COL_EMPLOYEE": "emp", "MONDAY_COL_CATEGORY": "cat",
                       "MONDAY_COL_PRIORITY": "pri", "MONDAY_COL_SUMMARY": "sum"}.items():
        monkeypatch.setenv(key, value)


def test_column_values_match_board_labels(monday_columns) -> None:
    values = tickets.column_values("E102", "IT", "high", "Monitor shows lines")
    assert values == {"emp": "E102", "cat": {"label": "IT"},
                      "pri": {"label": "High"}, "sum": {"text": "Monitor shows lines"}}


def test_postgres_backend_never_calls_monday(monkeypatch) -> None:
    monkeypatch.setenv("TICKET_BACKEND", "postgres")
    monkeypatch.setattr(tickets, "_save_locally", lambda *args: dict(TICKET))
    monkeypatch.setattr(tickets, "_mirror_to_monday",
                        lambda *args: pytest.fail("monday.com must not be called"))
    assert tickets.create("E102", "IT", "Monitor shows lines", "high") == TICKET


def test_monday_success_adds_url(monkeypatch) -> None:
    monkeypatch.setenv("TICKET_BACKEND", "monday")
    monkeypatch.setattr(tickets, "_save_locally", lambda *args: dict(TICKET))
    monkeypatch.setattr(tickets, "_mirror_to_monday", lambda *args: "https://example.monday.com/item/1")
    result = tickets.create("E102", "IT", "Monitor shows lines", "high")
    assert result["monday_sync"] == "ok"
    assert result["monday_url"].startswith("https://")


def test_monday_failure_keeps_local_ticket(monkeypatch) -> None:
    monkeypatch.setenv("TICKET_BACKEND", "monday")
    monkeypatch.setattr(tickets, "_save_locally", lambda *args: dict(TICKET))

    def monday_down(*args):
        raise RuntimeError("monday.com unavailable")

    monkeypatch.setattr(tickets, "_mirror_to_monday", monday_down)
    result = tickets.create("E102", "IT", "Monitor shows lines", "high")
    assert result["ticket_ref"] == "TKT-00042"
    assert result["monday_sync"] == "failed"