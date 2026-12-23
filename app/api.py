"""HTTP API for the helpdesk: text chat."""
import logging
import uuid
import base64  # noqa: E402
from contextlib import asynccontextmanager

from dotenv import load_dotenv

load_dotenv()

from pathlib import Path  # noqa: E402

from fastapi import FastAPI, HTTPException, Request, File, Form, UploadFile
from fastapi.staticfiles import StaticFiles  # noqa: E402# noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from app.agent.runner import HelpdeskAgent  # noqa: E402
from app.voice import synthesize, transcribe  # noqa: E402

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
    
MAX_AUDIO_BYTES = 5 * 1024 * 1024  # ~ a few minutes of compressed speech

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


class VoiceResponse(ChatResponse):
    transcript: str
    audio_base64: str | None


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

@app.post("/api/voice", response_model=VoiceResponse)
async def voice_chat(
    request: Request,
    audio: UploadFile = File(...),
    session_id: str | None = Form(default=None, max_length=64),
) -> VoiceResponse:
    data = await audio.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty recording.")
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="Recording too long.")
    session_id = session_id or str(uuid.uuid4())

    try:
        transcript = await transcribe(data, audio.filename or "speech.webm")
        if not transcript:
            return VoiceResponse(session_id=session_id, transcript="", blocked=None,
                                 answer="Sorry, I didn't catch that. Please try again.",
                                 audio_base64=None)
        result = await request.app.state.agent.ask(session_id, transcript)
    except Exception:
        log.exception("voice request failed")
        raise HTTPException(status_code=503, detail="The helpdesk is temporarily unavailable.")

    try:
        speech = await synthesize(result.answer)
        audio_b64 = base64.b64encode(speech).decode() if speech else None
    except Exception:
        log.exception("speech synthesis failed; returning text only")
        audio_b64 = None

    return VoiceResponse(session_id=session_id, transcript=transcript, answer=result.answer,
                         blocked=result.blocked, audio_base64=audio_b64)
    
    
@app.middleware("http")
async def revalidate_static_files(request: Request, call_next):
    response = await call_next(request)
    if not request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-cache"
    return response
    
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")