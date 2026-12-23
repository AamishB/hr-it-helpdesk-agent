"""Send an audio file to /api/voice and save the spoken answer as answer.wav."""
import base64
import sys
from pathlib import Path

import httpx
import uuid

path = Path(sys.argv[1])
with path.open("rb") as f:
    response = httpx.post(
        "http://127.0.0.1:8000/api/voice",
        files={"audio": (path.name, f)},
        data={"session_id": f"voice-{uuid.uuid4()}"},
        timeout=120,
    )
response.raise_for_status()
body = response.json()

print("You said :", body["transcript"])
print("Answer   :", body["answer"])
if body["audio_base64"]:
    Path("answer.wav").write_bytes(base64.b64decode(body["audio_base64"]))
    print("Saved answer.wav")