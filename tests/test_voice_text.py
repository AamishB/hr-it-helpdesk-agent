import io
import wave

from app.voice import TTS_MAX_CHARS, split_for_tts, to_speakable, _concat_wav


def test_speakable_drops_markdown_and_sources() -> None:
    answer = "**Annual:** 12 days\n- Casual: 2 days\n\nSources: Leave Policy › 5. Carry-forward"
    spoken = to_speakable(answer)
    assert "*" not in spoken
    assert "Sources" not in spoken
    assert spoken == "Annual: 12 days. Casual: 2 days."


def test_split_respects_limit_and_keeps_all_text() -> None:
    text = " ".join(f"Sentence number {i} is here." for i in range(30))
    chunks = split_for_tts(text)
    assert all(len(c) <= TTS_MAX_CHARS for c in chunks)
    assert " ".join(chunks) == text


def test_split_handles_one_very_long_sentence() -> None:
    text = "word " * 100  # 500 chars, no sentence break
    chunks = split_for_tts(text.strip())
    assert all(len(c) <= TTS_MAX_CHARS for c in chunks)
    assert len(chunks) >= 3
    
def _wav(frames: bytes, streaming: bool = False) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(frames)
    data = bytearray(buf.getvalue())
    if streaming:  # mimic a streamed WAV: unknown-length placeholders in the header
        data[4:8] = b"\xff\xff\xff\xff"    # RIFF chunk size
        data[40:44] = b"\xff\xff\xff\xff"  # data chunk size
    return bytes(data)


def test_concat_handles_streamed_wav_headers() -> None:
    merged = _concat_wav([_wav(b"\x01\x00" * 100, streaming=True),
                          _wav(b"\x02\x00" * 50, streaming=True)])
    with wave.open(io.BytesIO(merged)) as reader:
        assert reader.getnframes() == 150