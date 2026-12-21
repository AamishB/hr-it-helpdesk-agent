"""Chunk, embed and load policy documents into pgvector. Safe to re-run."""
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from psycopg.conninfo import make_conninfo

from app.rag.chunking import chunk_markdown
from app.rag.embedder import embed_passages

load_dotenv()

POLICY_DIR = Path("data/policies")


def main() -> None:
    chunks = [c for p in sorted(POLICY_DIR.glob("*.md")) for c in chunk_markdown(p)]
    print(f"Chunked {len(chunks)} sections from {POLICY_DIR}")

    vectors = embed_passages([c.text_for_embedding for c in chunks])
    print(f"Embedded {len(vectors)} chunks")

    conninfo = make_conninfo(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],          # admin: ingestion writes data
        password=os.environ["POSTGRES_PASSWORD"],
    )
    with psycopg.connect(conninfo) as conn:      # one transaction: all or nothing
        register_vector(conn)
        with conn.cursor() as cur:
            cur.execute("TRUNCATE rag.policy_chunks RESTART IDENTITY")
            cur.executemany(
                """
                INSERT INTO rag.policy_chunks
                    (doc_title, source_file, section, content, embedding)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    (c.doc_title, c.source_file, c.section, c.content, v)
                    for c, v in zip(chunks, vectors)
                ],
            )
    print(f"Loaded {len(chunks)} chunks into rag.policy_chunks")


if __name__ == "__main__":
    main()