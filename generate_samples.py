"""
Membuat dataset citra uji di folder ``samples/`` secara offline.

Memanfaatkan citra bawaan ``scikit-image`` (``camera`` = Cameraman,
``astronaut``) dalam ukuran 256x256 dan 512x512 (grayscale dan RGB).
Jika citra bawaan gagal dimuat, dibuat citra sintetis (gradien + tekstur
noise) sebagai fallback. Pengguna dapat menaruh citra standar lain (Lena,
Baboon, Peppers) ke folder ``samples/`` agar otomatis ikut diuji.
"""
from __future__ import annotations

import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
SAMPLES_DIR = os.path.join(ROOT, "samples")


def _synthetic_gray(size: int, seed: int = 42) -> np.ndarray:
    """Fallback citra grayscale sintetis: gradien + pola gelombang + tekstur."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size].astype(np.float64)
    base = 128 + 55 * np.sin(2 * np.pi * x / (size / 2)) * np.cos(2 * np.pi * y / (size / 3))
    grad = 40 * (x + y) / (2 * size)
    noise = rng.normal(0, 12, (size, size))
    return np.clip(np.round(base + grad + noise), 0, 255).astype(np.uint8)


def _synthetic_rgb(size: int, seed: int = 99) -> np.ndarray:
    """Fallback citra RGB sintetis."""
    r = _synthetic_gray(size, seed)
    g = np.rot90(_synthetic_gray(size, seed + 1))
    b = np.fliplr(_synthetic_gray(size, seed + 2))
    return np.stack([r, g, b], axis=-1)


def _resize(arr: np.ndarray, size: int) -> np.ndarray:
    return np.array(Image.fromarray(arr).resize((size, size), Image.BICUBIC), dtype=np.uint8)


def generate(overwrite: bool = False) -> list[str]:
    """Hasilkan citra uji 256x256 & 512x512 (grayscale & RGB) di ``samples/``."""
    os.makedirs(SAMPLES_DIR, exist_ok=True)
    items: list[tuple[str, np.ndarray]] = []
    try:
        from skimage import data as skdata
        cam = np.asarray(skdata.camera(), dtype=np.uint8)
        astro = np.asarray(skdata.astronaut(), dtype=np.uint8)
        items = [
            ("cameraman_gray_256.png", _resize(cam, 256)),
            ("cameraman_gray_512.png", _resize(cam, 512)),
            ("astronaut_rgb_256.png", _resize(astro, 256)),
            ("astronaut_rgb_512.png", _resize(astro, 512)),
        ]
    except Exception:
        items = [
            ("sintetis_gray_256.png", _synthetic_gray(256)),
            ("sintetis_gray_512.png", _synthetic_gray(512)),
            ("sintetis_rgb_256.png", _synthetic_rgb(256)),
            ("sintetis_rgb_512.png", _synthetic_rgb(512)),
        ]

    created = []
    for name, arr in items:
        path = os.path.join(SAMPLES_DIR, name)
        if overwrite or not os.path.exists(path):
            Image.fromarray(arr).save(path, format="PNG")
            created.append(path)
    return created


def ensure_samples() -> list[str]:
    """Pastikan ``samples/`` berisi minimal satu citra; kembalikan daftar path."""
    os.makedirs(SAMPLES_DIR, exist_ok=True)
    exts = (".png", ".bmp", ".jpg", ".jpeg", ".tif", ".tiff")
    files = sorted(
        os.path.join(SAMPLES_DIR, f)
        for f in os.listdir(SAMPLES_DIR)
        if f.lower().endswith(exts)
    )
    if not files:
        generate()
        files = sorted(
            os.path.join(SAMPLES_DIR, f)
            for f in os.listdir(SAMPLES_DIR)
            if f.lower().endswith(exts)
        )
    return files


if __name__ == "__main__":
    out = generate(overwrite=True)
    print(f"Dibuat {len(out)} citra uji di {SAMPLES_DIR}:")
    for p in out:
        print(" -", os.path.basename(p))
