"""
Serangan (distorsi) untuk uji robustness citra stego.

Semua fungsi menerima dan mengembalikan citra uint8 dengan ukuran sama.
"""
from __future__ import annotations

import io

import numpy as np
from PIL import Image


def jpeg(img: np.ndarray, quality: int = 90) -> np.ndarray:
    """Kompresi JPEG dengan kualitas ``quality`` lalu decode kembali."""
    buf = io.BytesIO()
    Image.fromarray(img).save(buf, format="JPEG", quality=int(quality))
    buf.seek(0)
    out = np.array(Image.open(buf))
    return out.astype(np.uint8)


def gaussian_noise(img: np.ndarray, sigma: float = 1.0, seed: int | None = 0) -> np.ndarray:
    """Tambahkan noise Gaussian (mean 0, simpangan baku ``sigma``)."""
    rng = np.random.default_rng(seed)
    noisy = img.astype(np.float64) + rng.normal(0.0, sigma, img.shape)
    return np.clip(np.round(noisy), 0, 255).astype(np.uint8)


def resize_restore(img: np.ndarray, factor: float = 0.5) -> np.ndarray:
    """Perkecil dengan ``factor`` lalu perbesar kembali ke ukuran asal (bicubic)."""
    h, w = img.shape[:2]
    pil = Image.fromarray(img)
    small = pil.resize((max(1, int(w * factor)), max(1, int(h * factor))), Image.BICUBIC)
    return np.array(small.resize((w, h), Image.BICUBIC)).astype(np.uint8)


def crop_restore(img: np.ndarray, pct: float = 0.05) -> np.ndarray:
    """Potong ``pct`` dari tiap tepi lalu kembalikan ke ukuran asal dengan padding hitam.

    Posisi piksel di bagian tengah tetap sejajar (interpretasi (a) di README).
    """
    h, w = img.shape[:2]
    dy, dx = int(round(h * pct)), int(round(w * pct))
    out = np.zeros_like(img)
    out[dy:h - dy, dx:w - dx] = img[dy:h - dy, dx:w - dx]
    return out


def crop_resize(img: np.ndarray, pct: float = 0.05) -> np.ndarray:
    """Varian (b): potong ``pct`` tiap tepi lalu resize kembali ke ukuran asal."""
    h, w = img.shape[:2]
    dy, dx = int(round(h * pct)), int(round(w * pct))
    cropped = Image.fromarray(img[dy:h - dy, dx:w - dx])
    return np.array(cropped.resize((w, h), Image.BICUBIC)).astype(np.uint8)


# Daftar serangan standar untuk eksperimen T4: (nama, fungsi)
ATTACKS = [
    ("JPEG Q90", lambda x: jpeg(x, 90)),
    ("JPEG Q70", lambda x: jpeg(x, 70)),
    ("JPEG Q50", lambda x: jpeg(x, 50)),
    ("Noise σ=1", lambda x: gaussian_noise(x, 1)),
    ("Noise σ=3", lambda x: gaussian_noise(x, 3)),
    ("Noise σ=5", lambda x: gaussian_noise(x, 5)),
    ("Resize 50%", lambda x: resize_restore(x, 0.5)),
    ("Crop 5%", lambda x: crop_restore(x, 0.05)),
    ("Crop 10%", lambda x: crop_restore(x, 0.10)),
    ("Crop-resize 5%", lambda x: crop_resize(x, 0.05)),
    ("Crop-resize 10%", lambda x: crop_resize(x, 0.10)),
]
