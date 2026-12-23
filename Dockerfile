FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    FASTEMBED_CACHE_PATH=/opt/models

WORKDIR /app

# Dependencies first: this layer is cached until requirements.txt changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Bake the embedding model into the image so containers never download it at runtime.
RUN python -c "from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5')"

COPY app ./app
COPY mcp_server ./mcp_server
COPY scripts ./scripts
COPY data ./data
COPY web ./web

# Run as an unprivileged user, not root.
RUN useradd --create-home appuser && chown -R appuser /opt/models
USER appuser

EXPOSE 8000 8001