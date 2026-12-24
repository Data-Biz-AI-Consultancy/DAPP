"""Lazy local sentence-transformer embeddings (all-mpnet-base-v2, 768-d).

The model is not loaded at import or process start. The first encode loads it,
later encodes reuse it, and an idle timer drops it so an 8 GB host can reclaim
RAM. Encode is single-flight under a lock so overlapping calls cannot load a
second copy.
"""

from __future__ import annotations

import gc
import os
import threading
import time
from typing import Any

from src.ai.memory.errors import EmbeddingDimError

EMBEDDING_DIM = 768
_DEFAULT_MODEL = "sentence-transformers/all-mpnet-base-v2"
_HARD_BATCH_CAP = 16

_model_lock = threading.Lock()
_model: Any = None
_last_used = 0.0
_unload_timer: threading.Timer | None = None


def reset_embedder_state() -> None:
    """Drop the cached model. Used by tests and idle unload."""
    global _model, _unload_timer
    with _model_lock:
        if _unload_timer is not None:
            _unload_timer.cancel()
            _unload_timer = None
        _model = None


def batch_size() -> int:
    raw = os.getenv("EMBEDDING_BATCH_SIZE", "16").strip() or "16"
    try:
        value = int(raw)
    except ValueError:
        value = 16
    return max(1, min(value, _HARD_BATCH_CAP))


def idle_unload_seconds() -> int:
    raw = os.getenv("EMBEDDING_IDLE_UNLOAD_SEC", "900").strip() or "900"
    try:
        value = int(raw)
    except ValueError:
        return 900
    return max(0, value)


def apply_thread_caps() -> int:
    """Cap torch/BLAS threads before the model is imported."""
    raw = os.getenv("TORCH_NUM_THREADS", "4").strip() or "4"
    try:
        threads = int(raw)
    except ValueError:
        threads = 4
    threads = max(1, threads)
    os.environ["TORCH_NUM_THREADS"] = str(threads)
    if not os.getenv("OMP_NUM_THREADS", "").strip():
        os.environ["OMP_NUM_THREADS"] = str(threads)
    if not os.getenv("MKL_NUM_THREADS", "").strip():
        os.environ["MKL_NUM_THREADS"] = str(threads)
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    return threads


def to_pgvector(values: list[float]) -> str:
    """Format a 768-d vector as a pgvector literal."""
    if len(values) != EMBEDDING_DIM:
        raise EmbeddingDimError(
            f"Expected {EMBEDDING_DIM}-d embeddings, got {len(values)}"
        )
    return "[" + ",".join(repr(float(item)) for item in values) + "]"


def parse_pgvector(raw: object) -> list[float]:
    """Parse a pgvector value (list, tuple, or ``[…]`` text) into floats."""
    if raw is None:
        return []
    if isinstance(raw, (list, tuple)):
        return [float(item) for item in raw]
    text = str(raw).strip()
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1]
    if not text:
        return []
    return [float(part) for part in text.split(",")]


def encode_texts(texts: list[str]) -> list[list[float]]:
    """Encode texts on CPU. Returns one 768-d unit vector per input."""
    if not texts:
        return []
    with _model_lock:
        model = _model if _model is not None else _load_and_store()
        raw = model.encode(
            list(texts),
            batch_size=batch_size(),
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        vectors = _as_lists(raw)
        _touch_and_schedule_unload()
        return vectors


def _load_and_store() -> Any:
    global _model
    _model = _load_model()
    return _model


def _load_model() -> Any:
    threads = apply_thread_caps()
    import torch
    from sentence_transformers import SentenceTransformer

    torch.set_num_threads(threads)
    try:
        torch.set_num_interop_threads(1)
    except RuntimeError:
        # Interop threads can only be set once per process.
        pass
    name = os.getenv("EMBEDDING_MODEL", _DEFAULT_MODEL).strip() or _DEFAULT_MODEL
    device = os.getenv("EMBEDDING_DEVICE", "cpu").strip() or "cpu"
    return SentenceTransformer(name, device=device)


def _as_lists(raw: Any) -> list[list[float]]:
    if hasattr(raw, "tolist"):
        raw = raw.tolist()
    if raw and isinstance(raw[0], (int, float)):
        raw = [raw]
    vectors: list[list[float]] = []
    for row in raw:
        values = [float(item) for item in row]
        if len(values) != EMBEDDING_DIM:
            raise EmbeddingDimError(
                f"Expected {EMBEDDING_DIM}-d embeddings, got {len(values)}"
            )
        vectors.append(values)
    return vectors


def _touch_and_schedule_unload() -> None:
    global _last_used, _unload_timer
    _last_used = time.monotonic()
    if _unload_timer is not None:
        _unload_timer.cancel()
        _unload_timer = None
    idle = idle_unload_seconds()
    if idle <= 0:
        return
    timer = threading.Timer(idle, _unload_if_idle)
    timer.daemon = True
    _unload_timer = timer
    timer.start()


def _unload_if_idle() -> None:
    global _model, _unload_timer
    with _model_lock:
        if _model is None:
            return
        idle = idle_unload_seconds()
        if idle <= 0:
            return
        if time.monotonic() - _last_used < idle - 0.05:
            return
        _model = None
        _unload_timer = None
    gc.collect()
