"""Shared Groq client for guardrail classifiers."""
from functools import lru_cache

from groq import Groq


@lru_cache(maxsize=1)
def get_groq_client() -> Groq:
    return Groq()