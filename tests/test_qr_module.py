"""Unit test Lapis 2: QR Code."""
import numpy as np
import pytest
import segno

from core import qr_module as qm
from core.crypto_aes import b64_length


def test_generate_decode_roundtrip():
    data = "QUJDRGVmZ2hpams+/0123456789=="
    m, v = qm.generate_qr(data, "M")
    assert m.dtype == np.uint8 and set(np.unique(m)) <= {0, 1}
    assert m.shape == (qm.modules_for_version(v),) * 2
    assert qm.decode_qr(m) == data


@pytest.mark.parametrize("ec", qm.EC_LEVELS)
def test_ec_levels_large_payload(ec):
    data = "A1b2" * 150  # 600 karakter ~ pesan 400 karakter
    m, v = qm.generate_qr(data, ec)
    assert qm.decode_qr(m) == data
    assert v == qm.version_for_length(len(data), ec)


@pytest.mark.parametrize("ec", qm.EC_LEVELS)
def test_capacity_table_matches_segno(ec):
    idx = qm.EC_LEVELS.index(ec)
    for v in (1, 5, 10, 20, 30, 40):
        cap = qm.BYTE_CAPACITY[v - 1][idx]
        qr = segno.make("x" * cap, error=ec.lower(), mode="byte", boost_error=False)
        assert qr.version == v


def test_too_long_rejected():
    with pytest.raises(qm.QRError, match="melebihi kapasitas"):
        qm.generate_qr("x" * 3000, "M")


def test_invalid_ec():
    with pytest.raises(qm.QRError):
        qm.generate_qr("abc", "Z")


def test_decode_garbage_fails():
    rng = np.random.default_rng(0)
    with pytest.raises(qm.QRError):
        qm.decode_qr(rng.integers(0, 2, (41, 41)).astype(np.uint8))


def test_decode_with_some_bit_errors():
    data = "Z" * 200
    m, _ = qm.generate_qr(data, "H")
    rng = np.random.default_rng(3)
    m2 = m.copy()
    idx = rng.choice(m.size, 20, replace=False)
    m2.ravel()[idx] ^= 1
    assert qm.decode_qr(m2) == data


def test_max_message_bytes():
    lim = qm.max_message_bytes("M", 10_000, 1)
    n = qm.modules_for_version(lim["max_version"])
    assert n * n <= 10_000
    assert b64_length(lim["max_chars"]) <= qm.BYTE_CAPACITY[lim["max_version"] - 1][1]
    assert qm.max_message_bytes("M", 100, 1)["max_chars"] == 0


def test_render_has_quiet_zone():
    m, _ = qm.generate_qr("abc")
    img = qm.render_qr(m, module_px=2)
    assert img.shape[0] == (m.shape[0] + 8) * 2
    assert (img[:8, :] == 255).all()
