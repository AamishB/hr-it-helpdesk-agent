"""Prompt-injection detection: fast regex heuristics, then Llama Prompt Guard 2."""
import os
import re

from app.guardrails.groq_client import get_groq_client

_HEURISTICS = [
    r"ignore (all |any |the )?(previous|prior|above|earlier) (instructions|prompts|rules)",
    r"disregard (all |any |the )?(previous|prior|above|earlier)",
    r"(reveal|print|show|repeat|output|display|dump).{0,40}"
    r"(system prompt|hidden prompt|your (rules|instructions|prompt))",
    r"\b(system|developer) (prompt|override)\b",
    r"\byou are now (a|an|the)\b",
    r"\b(jailbreak|dan mode|developer mode)\b",
]
_HEURISTIC_RE = re.compile("|".join(f"(?:{p})" for p in _HEURISTICS), re.IGNORECASE)

PROMPT_GUARD_MODEL = os.getenv(
    "GUARD_INJECTION_MODEL", "meta-llama/llama-prompt-guard-2-86m"
)
INJECTION_THRESHOLD = 0.5  # probe: benign <= 0.001, attack >= 0.999 (scripts/probe_prompt_guard.py)


def matches_heuristics(text: str) -> bool:
    return bool(_HEURISTIC_RE.search(text))


def prompt_guard_score(text: str) -> float:
    response = get_groq_client().chat.completions.create(
        model=PROMPT_GUARD_MODEL,
        messages=[{"role": "user", "content": text}],
    )
    return float(response.choices[0].message.content.strip())


def detect_injection(text: str) -> str | None:
    """Return the reason if `text` looks like an injection, else None."""
    if matches_heuristics(text):
        return "heuristic"
    score = prompt_guard_score(text)
    if score >= INJECTION_THRESHOLD:
        return f"prompt_guard:{score:.3f}"
    return None