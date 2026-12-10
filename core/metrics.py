"""
Metrik evaluasi: MSE, PSNR, SSIM, BER, entropi Shannon, dan avalanche effect.
"""
from __future__ import annotations

import math

import numpy as np
from skimage.metrics import structural_similarity


def _f(a: np.ndarray) -> np.ndarray:
    return np.asarray(a, dtype=np.float64)


def mse(a: np.ndarray, b: np.ndarray) -> float:
    """Mean Squared Error antara dua citra berukuran sama."""
    if a.shape != b.shape:
        raise ValueError(f"Ukuran citra berbeda: {a.shape} vs {b.shape}.")
    return float(np.mean((_f(a) - _f(b)) ** 2))


def psnr(a: np.ndarray, b: np.ndarray, max_val: float = 255.0) -> float:
    """Peak Signal-to-Noise Ratio (dB). Identik -> ``inf``."""
    m = mse(a, b)
    if m == 0:
        return float("inf")
    return float(10 * math.log10(max_val ** 2 / m))


def ssim(a: np.ndarray, b: np.ndarray) -> float:
    """Structural Similarity Index (scikit-image), mendukung grayscale & RGB."""
    if a.shape != b.shape:
        raise ValueError(f"Ukuran citra berbeda: {a.shape} vs {b.shape}.")
    kw = {"channel_axis": -1} if a.ndim == 3 else {}
    return float(structural_similarity(a, b, data_range=255, **kw))


def _to_bits(x) -> np.ndarray:
    if isinstance(x, (bytes, bytearray)):
        return np.unpackbits(np.frombuffer(bytes(x), dtype=np.uint8))
    if isinstance(x, str):
        return np.unpackbits(np.frombuffer(x.encode("utf-8"), dtype=np.uint8))
    return np.asarray(x, dtype=np.uint8).ravel()


def ber(original, recovered) -> float:
    """Bit Error Rate (0..1). Perbedaan panjang dihitung sebagai bit salah."""
    a, b = _to_bits(original), _to_bits(recovered if recovered is not None else b"")
    n = max(a.size, b.size)
    if n == 0:
        return 0.0
    m = min(a.size, b.size)
    errors = int(np.count_nonzero(a[:m] != b[:m])) + (n - m)
    return errors / n


def entropy(data: bytes) -> float:
    """Entropi Shannon (bit per byte, maksimum 8)."""
    arr = np.frombuffer(bytes(data), dtype=np.uint8)
    if arr.size == 0:
        return 0.0
    counts = np.bincount(arr, minlength=256).astype(np.float64)
    p = counts[counts > 0] / arr.size
    return float(-(p * np.log2(p)).sum())


def avalanche(c1: bytes, c2: bytes) -> float:
    """Persentase bit yang berbeda antara dua ciphertext (panjang sama dipotong min)."""
    a, b = _to_bits(c1), _to_bits(c2)
    m = min(a.size, b.size)
    if m == 0:
        return 0.0
    return 100.0 * np.count_nonzero(a[:m] != b[:m]) / m
