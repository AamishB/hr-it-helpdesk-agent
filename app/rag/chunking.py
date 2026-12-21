"""Split markdown policy documents into one chunk per '## ' section."""
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Chunk:
    doc_title: str
    source_file: str
    section: str
    content: str

    @property
    def text_for_embedding(self) -> str:
        # Prefix the title and section so each chunk carries its own context.
        return f"{self.doc_title} — {self.section}\n\n{self.content}"


def chunk_markdown(path: Path) -> list[Chunk]:
    doc_title = path.stem.replace("_", " ").title()
    chunks: list[Chunk] = []
    section: str | None = None
    lines: list[str] = []

    def flush() -> None:
        body = "\n".join(lines).strip()
        if section and body:
            chunks.append(Chunk(doc_title, path.name, section, body))

    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            doc_title = line[2:].strip()
        elif line.startswith("## "):
            flush()
            section = line[3:].strip()
            lines = []
        elif section:
            lines.append(line)
    flush()
    return chunks