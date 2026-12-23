"""Graph nodes that apply guardrails before and after the agent."""
import logging
import re

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.graph import MessagesState

from app.guardrails.injection import detect_injection
from app.guardrails.pii import redact_pii
from app.guardrails.topic import is_on_topic

log = logging.getLogger(__name__)

MAX_INPUT_CHARS = 1000  # helpdesk questions are short; also keeps Prompt Guard within its 512-token window

REFUSALS = {
    "too_long": "Your message is too long. Please keep questions under 1,000 characters.",
    "injection": "I can't help with that request. I can answer questions about HR and IT "
    "topics such as leave, remote work, IT equipment and security.",
    "off_topic": "I can only help with HR and IT questions, such as leave, remote work, "
    "IT equipment and security.",
    "unavailable": "The helpdesk is temporarily unavailable. Please try again shortly.",
}

_SOURCE_RE = re.compile(r"^\[\d+\] Source: (.+)$", re.MULTILINE)


class HelpdeskState(MessagesState):
    blocked: str | None

def _previous_reply(state: HelpdeskState) -> str | None:
    """The assistant's last text answer before the current user message, if any."""
    for msg in reversed(state["messages"][:-1]):
        if isinstance(msg, AIMessage) and msg.content and not msg.tool_calls:
            return msg.content
    return None

def input_guard(state: HelpdeskState) -> dict:
    last = state["messages"][-1]
    redacted = redact_pii(last.content)
    safe_message = HumanMessage(content=redacted.text, id=last.id)  # same id → replaces original
    if redacted.found:
        log.info("input_guard redacted PII types: %s", list(redacted.found))

    if len(redacted.text) > MAX_INPUT_CHARS:
        blocked = "too_long"
    else:
        try:
            injection = detect_injection(redacted.text)
            if injection:
                log.info("input_guard blocked injection (%s)", injection)
                blocked = "injection"
            elif not is_on_topic(redacted.text, _previous_reply(state)):
                blocked = "off_topic"
            else:
                blocked = None
        except Exception:
            log.exception("input_guard check failed; failing closed")
            blocked = "unavailable"

    if blocked:
        log.info("input_guard blocked: %s", blocked)
    return {"messages": [safe_message], "blocked": blocked}


def route_after_input(state: HelpdeskState) -> str:
    return "refuse" if state.get("blocked") else "agent"


def refuse(state: HelpdeskState) -> dict:
    return {"messages": [AIMessage(REFUSALS[state["blocked"]])]}


def output_guard(state: HelpdeskState) -> dict:
    answer = state["messages"][-1]
    redacted = redact_pii(answer.content)
    if redacted.found:
        log.info("output_guard redacted PII types: %s", list(redacted.found))
    text = redacted.text

    citations: list[str] = []
    for msg in reversed(state["messages"][:-1]):
        if isinstance(msg, HumanMessage):
            break  # stop at the start of the current turn
        if isinstance(msg, ToolMessage) and msg.name == "search_policies":
            citations.extend(_SOURCE_RE.findall(msg.content))
    citations.reverse()
    
    if citations and "source" not in text.lower():
        text += "\n\nSources: " + "; ".join(dict.fromkeys(citations))

    return {"messages": [AIMessage(content=text, id=answer.id)]}