FROM python:3.11-slim

ARG DAPP_VERSION=0.0.0

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
ENV DAPP_VERSION=${DAPP_VERSION}

LABEL org.opencontainers.image.title="DAPP" \
      org.opencontainers.image.description="Headless data control plane (pgvector + MotherDuck)" \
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
COPY pyproject.toml requirements.txt ./
RUN uv pip install --system --no-cache -r requirements.txt

COPY src ./src
COPY sql ./sql

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
  CMD curl -fsS http://127.0.0.1:8000/healthz || exit 1

CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
