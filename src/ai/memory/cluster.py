"""Deterministic numpy clustering for the memory knowledge map."""

from __future__ import annotations

import numpy as np

_SEED = 7
_MAX_ITERS = 40


def choose_k(n: int, *, lo: int = 1, hi: int = 8) -> int:
    """Pick a cluster count from corpus size."""
    if n <= 0:
        return 0
    if n == 1:
        return 1
    guess = int(round(n ** 0.5))
    return max(lo, min(hi, guess, n))


def kmeans_labels(vectors: np.ndarray, k: int, *, seed: int = _SEED) -> np.ndarray:
    """Return cluster labels ``0..k-1``. Same input yields the same labels."""
    matrix = np.asarray(vectors, dtype=np.float64)
    if matrix.ndim != 2:
        raise ValueError("vectors must be a 2-d array")
    n = int(matrix.shape[0])
    if n == 0:
        return np.zeros((0,), dtype=int)
    k = max(1, min(int(k), n))
    rng = np.random.default_rng(seed)
    centers = matrix[rng.choice(n, size=k, replace=False)].copy()
    labels = np.zeros(n, dtype=int)
    for step in range(_MAX_ITERS):
        delta = matrix[:, None, :] - centers[None, :, :]
        dist = np.sum(delta * delta, axis=2)
        next_labels = dist.argmin(axis=1).astype(int)
        if step > 0 and np.array_equal(next_labels, labels):
            labels = next_labels
            break
        labels = next_labels
        for index in range(k):
            members = matrix[labels == index]
            if members.size == 0:
                centers[index] = matrix[int(rng.integers(0, n))]
            else:
                centers[index] = members.mean(axis=0)
    return _relabel(matrix, labels, k)


def pca_2d(vectors: np.ndarray) -> np.ndarray:
    """Project rows onto a sign-stabilized 2-D PCA plane."""
    matrix = np.asarray(vectors, dtype=np.float64)
    n = int(matrix.shape[0]) if matrix.ndim == 2 else 0
    if n == 0:
        return np.zeros((0, 2), dtype=np.float64)
    if n == 1:
        return np.zeros((1, 2), dtype=np.float64)
    centered = matrix - matrix.mean(axis=0, keepdims=True)
    try:
        _u, _s, vt = np.linalg.svd(centered, full_matrices=False)
    except np.linalg.LinAlgError:
        return np.zeros((n, 2), dtype=np.float64)
    axes = vt[:2]
    if axes.shape[0] < 2:
        padded = np.zeros((2, matrix.shape[1]), dtype=np.float64)
        padded[: axes.shape[0]] = axes
        axes = padded
    for row in range(axes.shape[0]):
        pivot = int(np.argmax(np.abs(axes[row])))
        if axes[row, pivot] < 0:
            axes[row] *= -1.0
    coords = centered @ axes.T
    span = np.max(np.abs(coords), axis=0)
    span[span < 1e-12] = 1.0
    return coords / span


def _relabel(matrix: np.ndarray, labels: np.ndarray, k: int) -> np.ndarray:
    """Order clusters by centroid so ids stay stable across reloads."""
    order: list[tuple[float, float, int]] = []
    for index in range(k):
        members = matrix[labels == index]
        if members.size == 0:
            order.append((0.0, 0.0, index))
            continue
        center = members.mean(axis=0)
        x = float(center[0]) if center.size else 0.0
        y = float(center[1]) if center.size > 1 else 0.0
        order.append((x, y, index))
    order.sort()
    mapping = {old: new for new, (_x, _y, old) in enumerate(order)}
    return np.array([mapping[int(label)] for label in labels], dtype=int)
