"""Speech-to-text (Whisper) and text-to-speech (Orpheus) via Groq."""
import io
import os
import re
import wave
from functools import lru_cache

from groq import AsyncGroq

STT_MODEL = os.getenv("STT_MODEL", "whisper-large-v3-turbo")
TTS_MODEL = os.getenv("TTS_MODEL", "canopylabs/orpheus-v1-english")
TTS_VOICE = os.getenv("TTS_VOICE", "hannah")
TTS_MAX_CHARS = 200  # Orpheus input limit (Groq docs)


@lru_cache(maxsize=1)
def _client() -> AsyncGroq:
    return AsyncGroq()


async def transcribe(audio: bytes, filename: str) -> str:
    result = await _client().audio.transcriptions.create(
        file=(filename, audio), model=STT_MODEL, language="en", temperature=0
    )
    return result.text.strip()


def to_speakable(text: str) -> str:
    """Turn a markdown answer into plain sentences; drop source lines (they're shown on screen)."""
    spoken = []
    for line in text.splitlines():
        line = re.sub(r"[*`#>]", "", line).strip()
        line = re.sub(r"^[-•]\s*", "", line)
        if not line or line.lower().startswith(("source:", "sources:")):
            continue
        if line[-1] not in ".!?:":
            line += "."
        spoken.append(line)
    return " ".join(spoken).replace("›", ",")


def split_for_tts(text: str, limit: int = TTS_MAX_CHARS) -> list[str]:
    """Split text into chunks of at most `limit` chars, preferring sentence boundaries."""
    chunks: list[str] = []
    current = ""
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        while len(sentence) > limit:  # one very long sentence: cut at the last space
            if current:
                chunks.append(current)
                current = ""
            cut = sentence.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            chunks.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        if len(current) + len(sentence) + 1 <= limit:
            current = f"{current} {sentence}".strip()
        else:
            if current:
                chunks.append(current)
            current = sentence
    if current:
        chunks.append(current)
    return chunks


async def synthesize(text: str) -> bytes:
    chunks = split_for_tts(to_speakable(text))
    if not chunks:
        return b""
    parts = []
    for chunk in chunks:  # sequential: keeps order and stays gentle on rate limits
        response = await _client().audio.speech.create(
            model=TTS_MODEL, voice=TTS_VOICE, input=chunk, response_format="wav"
        )
        parts.append(await response.read())
    return _concat_wav(parts)


def _concat_wav(parts: list[bytes]) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as writer:
        for i, part in enumerate(parts):
            with wave.open(io.BytesIO(part), "rb") as reader:
                if i == 0:
                    # Streamed WAVs carry a placeholder length; let the writer compute the real one.
                    writer.setparams(reader.getparams()._replace(nframes=0))
                writer.writeframes(reader.readframes(reader.getnframes()))
    return out.getvalue()