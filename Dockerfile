FROM node:20-alpine AS face

WORKDIR /face
COPY face/package.json face/package-lock.json ./
RUN npm ci
COPY face ./
RUN npm run build

FROM python:3.11-slim

ARG DAPP_VERSION=0.0.0

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
ENV DAPP_VERSION=${DAPP_VERSION}
# Pavilion (DAPP-only, ~8 GB): half the cores for torch, unload the model when idle.
ENV TORCH_NUM_THREADS=4
ENV OMP_NUM_THREADS=4
ENV EMBEDDING_MODEL=sentence-transformers/all-mpnet-base-v2
ENV EMBEDDING_DEVICE=cpu
ENV EMBEDDING_BATCH_SIZE=16
ENV EMBEDDING_IDLE_UNLOAD_SEC=900
ENV EMBEDDING_MAX_ROWS=200
ENV HF_HOME=/models/huggingface
ENV SENTENCE_TRANSFORMERS_HOME=/models/huggingface
ENV HF_HUB_DISABLE_TELEMETRY=1

LABEL org.opencontainers.image.title="DAPP" \
      org.opencontainers.image.description="Headless data control plane (pgvector + private lake + MotherDuck)" \
      org.opencontainers.image.source="https://github.com/Data-Biz-AI-Consultancy/DAPP" \
      org.opencontainers.image.version="${DAPP_VERSION}"

RUN pip install --no-cache-dir uv

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Build context is the repository root (see docker-compose.yml).
# CPU torch (--torch-backend cpu) avoids the multi-GB CUDA wheel.
COPY pyproject.toml requirements.txt ./
RUN mkdir -p /models/huggingface \
    && uv pip install --system --no-cache --torch-backend cpu -r requirements.txt

COPY src ./src
COPY --from=face /face/dist ./face/dist

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
  CMD curl -fsS http://127.0.0.1:8000/healthz || exit 1

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
