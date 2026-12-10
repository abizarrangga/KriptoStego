"""Konfigurasi pytest: tambahkan root proyek ke sys.path dan sediakan fixture citra."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


@pytest.fixture
def gray256():
    """Citra grayscale 256x256 bertekstur (gradien + noise) termasuk area jenuh."""
    rng = np.random.default_rng(1)
    y, x = np.mgrid[0:256, 0:256]
    img = (x + y) / 2 + rng.normal(0, 10, (256, 256))
    img[:20, :20] = 255  # area jenuh putih
    img[-20:, -20:] = 0  # area jenuh hitam
    return np.clip(img, 0, 255).astype(np.uint8)


@pytest.fixture
def rgb256(gray256):
    """Citra RGB 256x256."""
    return np.stack([gray256, np.flipud(gray256), np.fliplr(gray256)], axis=-1)
