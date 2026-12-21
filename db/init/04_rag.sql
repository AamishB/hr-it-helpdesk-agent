CREATE SCHEMA IF NOT EXISTS rag;

CREATE TABLE rag.policy_chunks (
    id           BIGSERIAL PRIMARY KEY,
    doc_title    TEXT NOT NULL,
    source_file  TEXT NOT NULL,
    section      TEXT NOT NULL,
    content      TEXT NOT NULL,
    embedding    vector(384) NOT NULL,
    UNIQUE (source_file, section)
);

CREATE INDEX policy_chunks_embedding_idx
    ON rag.policy_chunks USING hnsw (embedding vector_cosine_ops);