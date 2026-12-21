"""Semantic search over policy chunks, returning results with citations."""
import os
from dataclasses import dataclass


import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from pgvector.conninfo  import make_conninfo
from pgvector.rows import dict_row

from app.rag.embedder import embedded_query

load_dotenv()

TOP_K = 4
MIN_SIMILARITY = 0.0 # placeholder; tuned from measured score.

@dataclass(frozen=True)
class RetrievedChunk:
    doc_title : str
    section : str
    source_file : str
    content : str
    similarity : str

    @property
    def citation(self) -> str:
        return f"{self.doc_title} > {self.section}"
    
def _conninfo() -> str:
    return make_conninfo(
        host=os.getenv("POSTGRES_HOST","localhost"),
        port=os.getenv("POSTGRES_PORT","5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["APP_DB_USER"], # agent role
        password=os.environ["APP_DB_PASSWORD"],
    )
    
def retrive(
    question: str, top_k: int = TOP_K, min_similarity: float = MIN_SIMILARITY
) -> list[RetrievedChunk]:
    query_vec = embedded_query(question)
    with psycopg.connect(_conninfo(), row_factory=dict_row) as conn:
        register_vector(conn)
        rows = conn.execute(
            """
            SELECT doc_title, section, source_file, content
                1 - (embedding <=> %s) AS similarity
            FROM rag.policy_chunks
            ORDER BY embedding <=> %s
            LIMIT %s
            """,
            (query_vec,query_vec,top_k),
        ).fetchall()
    return [RetrievedChunk(**r) for r in rows if r["Similarity"] >= min_similarity]