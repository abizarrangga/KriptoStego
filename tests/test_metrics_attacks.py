"""Unit test metrik dan serangan."""
import math

import numpy as np
import pytest

from core import attacks, metrics


def test_mse_psnr():
    a = np.zeros((10, 10), np.uint8)
    b = a.copy()
    assert metrics.mse(a, b) == 0 and math.isinf(metrics.psnr(a, b))
    b[0, 0] = 10
    assert metrics.mse(a, b) == pytest.approx(1.0)
    assert metrics.psnr(a, b) == pytest.approx(10 * math.log10(255 ** 2))
    with pytest.raises(ValueError):
        metrics.mse(a, np.zeros((5, 5)))


def test_ssim(gray256, rgb256):
    assert metrics.ssim(gray256, gray256) == pytest.approx(1.0)
    assert metrics.ssim(rgb256, rgb256) == pytest.approx(1.0)
    assert metrics.ssim(gray256, 255 - gray256) < 0.5


def test_ber():
    assert metrics.ber("abc", "abc") == 0
    assert metrics.ber(b"\x00", b"\xff") == 1
    assert metrics.ber(b"\x00\x00", b"\x00") == 0.5
    assert metrics.ber("abc", None) == 1


def test_entropy():
    assert metrics.entropy(b"\x00" * 100) == 0
    assert metrics.entropy(bytes(range(256))) == pytest.approx(8.0)


def test_avalanche():
    assert metrics.avalanche(b"\x00", b"\xff") == 100
    assert metrics.avalanche(b"\x0f", b"\x00") == 50


def test_attacks_shape(rgb256, gray256):
    for img in (gray256, rgb256):
        for name, fn in attacks.ATTACKS:
            out = fn(img)
            assert out.shape == img.shape and out.dtype == np.uint8, name


def test_attack_effects(gray256):
    assert metrics.psnr(gray256, attacks.jpeg(gray256, 50)) < metrics.psnr(
        gray256, attacks.jpeg(gray256, 90))
    c = attacks.crop_restore(gray256, 0.1)
    assert (c[:20] == 0).all() and np.array_equal(c[50:200, 50:200], gray256[50:200, 50:200])
    n = attacks.gaussian_noise(gray256, 3, seed=1)
    assert np.array_equal(n, attacks.gaussian_noise(gray256, 3, seed=1))
