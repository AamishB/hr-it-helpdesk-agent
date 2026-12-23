from app.voice import TTS_MAX_CHARS, split_for_tts, to_speakable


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