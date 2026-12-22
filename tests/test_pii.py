import pytest

from app.guardrails.pii import redact_pii


@pytest.mark.parametrize(
    ("text", "label"),
    [
        ("mail me at rahul.verma@gmail.com", "EMAIL"),
        ("call 9876543210", "PHONE"),
        ("call +91-98765-43210", "PHONE"),
        ("call +91 98765 43210", "PHONE"),
        ("aadhaar 2345 6789 0123", "AADHAAR"),
        ("PAN is ABCDE1234F", "PAN"),
        ("card 4111 1111 1111 1111", "CARD_NUMBER"),
    ],
)
def test_redacts_pii(text: str, label: str) -> None:
    result = redact_pii(text)
    assert f"[REDACTED_{label}]" in result.text
    assert label in result.found


@pytest.mark.parametrize(
    "text",
    [
        "How many leave days does E102 have?",
        "Warranty ends 2026-07-10",
        "Home office allowance is ₹10,000",
        "Asset LT-0412 assigned to Rahul Verma",
        "Response time is 4 business hours",
    ],
)
def test_leaves_normal_text_alone(text: str) -> None:
    result = redact_pii(text)
    assert result.text == text
    assert result.found == ()


def test_found_never_contains_values() -> None:
    result = redact_pii("email a@b.com phone 9876543210")
    assert "a@b.com" not in result.found
    assert set(result.found) == {"EMAIL", "PHONE"}