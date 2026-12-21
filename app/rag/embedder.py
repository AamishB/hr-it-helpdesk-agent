"""Local embedding model (no API key, runs on CPU)."""
from functools import lru_cache

from fastembed import TextEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBEDDING_DIM = 384


@lru_cache(maxsize=1)
def get_model() -> TextEmbedding:
    return TextEmbedding(MODEL_NAME)


def embed_passages(texts: list[str]) -> list:
    return list(get_model().passage_embed(texts))


def embed_query(text: str):
    return next(iter(get_model().query_embed(text)))