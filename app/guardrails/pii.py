"""Deterministic PII redaction for common identifiers."""
import re
from dataclasses import dataclass

_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("EMAIL", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("CARD_NUMBER", re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")),
    ("PHONE", re.compile(r"(?<!\d)(?:\+?91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?!\d)")),
    ("AADHAAR", re.compile(r"(?<!\d)[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}(?!\d)")),
    ("PAN", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")),
]


@dataclass(frozen=True)
class RedactionResult:
    text: str
    found: tuple[str, ...]  # PII types found, never the values themselves


def redact_pii(text: str) -> RedactionResult:
    found: list[str] = []
    for label, pattern in _PATTERNS:
        text, count = pattern.subn(f"[REDACTED_{label}]", text)
        if count:
            found.append(label)
    return RedactionResult(text=text, found=tuple(found))