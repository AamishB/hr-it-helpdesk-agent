"""HTTP API for the helpdesk: text chat."""
import logging
import uuid
from contextlib import asynccontextmanager

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException, Request  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from app.agent.runner import HelpdeskAgent  # noqa: E402

logging.basicConfig(level=logging.WARNING, format="%(asctime)s [%(name)s] %(message)s")
logging.getLogger("app").setLevel(logging.INFO)
log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.agent = await HelpdeskAgent.create()  # connect to MCP once, at startup
    yield


app = FastAPI(title="HR/IT Helpdesk Agent", lifespan=lifespan)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()), max_length=64)


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    blocked: str | None


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, request: Request) -> ChatResponse:
    try:
        result = await request.app.state.agent.ask(req.session_id, req.message)
    except Exception:
        log.exception("chat request failed")
        raise HTTPException(status_code=503, detail="The helpdesk is temporarily unavailable.")
    return ChatResponse(session_id=req.session_id, answer=result.answer, blocked=result.blocked)