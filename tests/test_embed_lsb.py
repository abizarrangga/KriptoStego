"""Unit test Lapis 3a: LSB."""
import numpy as np
import pytest

from core import embed_lsb as el
from core.qr_module import generate_qr


@pytest.fixture
def qr():
    return generate_qr("SGFsbyBkdW5pYQ==" * 10, "M")[0]


def test_header_roundtrip():
    h = el.Header(el.METHOD_LSB, 4, 57, 2, 1, 2)
    bits = h.to_bits()
    assert bits.size == el.HEADER_BITS
    assert el.Header.from_bits(bits) == h
    bits[5] ^= 1
    assert el.Header.from_bits(bits) is None


@pytest.mark.parametrize("mode", ["gray", "R", "G", "B", "RGB"])
def test_roundtrip_modes(rgb256, qr, mode):
    stego, info = el.embed(rgb256, qr, mode=mode)
    assert info["mode"] == mode
    m, inf2 = el.extract(stego)
    assert inf2["mode"] == mode
    assert np.array_equal(m, qr)
    # perubahan maksimum 1 level intensitas
    ref = el.prepare_cover(rgb256, mode)
    assert np.abs(stego.astype(int) - ref.astype(int)).max() <= 1


def test_gray_cover_auto(gray256, qr):
    stego, info = el.embed(gray256, qr)
    assert info["mode"] == "gray" and stego.shape == gray256.shape
    assert np.array_equal(el.extract(stego)[0], qr)


def test_scale_majority_vote(gray256, qr):
    stego, _ = el.embed(gray256, qr, scale=2)
    # rusak sebagian kecil LSB di area payload
    rng = np.random.default_rng(0)
    flat = stego.reshape(-1)
    idx = rng.choice(np.arange(el.HEADER_BITS, flat.size), 200, replace=False)
    flat[idx] ^= 1
    m, info = el.extract(stego)
    assert info["scale"] == 2
    assert (m != qr).sum() <= 5


def test_random_positions(gray256, qr):
    stego, _ = el.embed(gray256, qr, random_positions=True, password="rahasia")
    m, info = el.extract(stego, password="rahasia")
    assert info["random_positions"] and np.array_equal(m, qr)
    wrong, _ = el.extract(stego, password="salah")
    assert not np.array_equal(wrong, qr)
    with pytest.raises(el.StegoError):
        el.extract(stego, password=None)


def test_capacity_exceeded(qr):
    small = np.zeros((32, 32), np.uint8)
    with pytest.raises(el.StegoError, match="Kapasitas"):
        el.embed(small, qr)


def test_no_header(gray256):
    with pytest.raises(el.StegoError, match="Header"):
        el.extract(gray256)


def test_capacity_bits():
    assert el.capacity_bits((256, 256)) == 65536 - el.HEADER_BITS
    assert el.capacity_bits((256, 256, 3), "RGB") == 3 * 65536 - el.HEADER_BITS
    assert el.capacity_bits((256, 256, 3), "R") == 65536 - el.HEADER_BITS
