"""Unit test Lapis 1: AES-256-GCM."""
import base64

import pytest

from core import crypto_aes as ca


def test_roundtrip_unicode():
    msg = "Pesan rahasia ✓ — ñ 日本"
    b64 = ca.encrypt(msg, "kunci123")
    assert ca.decrypt(b64, "kunci123") == msg


def test_payload_format_and_length():
    msg = "a" * 100
    raw = base64.b64decode(ca.encrypt(msg, "pw"))
    assert raw[0] == ca.VERSION
    assert len(raw) == ca.HEADER_LEN + 100
    assert len(ca.encrypt(msg, "pw")) == ca.b64_length(100)


def test_random_salt_nonce():
    a, b = ca.encrypt("halo", "pw"), ca.encrypt("halo", "pw")
    assert a != b


def test_wrong_password_fails():
    b64 = ca.encrypt("halo", "benar")
    with pytest.raises(ca.DecryptionError, match="tag GCM"):
        ca.decrypt(b64, "salah")


def test_tampered_data_fails():
    raw = bytearray(base64.b64decode(ca.encrypt("halo dunia", "pw")))
    raw[-1] ^= 0x01
    with pytest.raises(ca.DecryptionError):
        ca.decrypt(base64.b64encode(bytes(raw)).decode(), "pw")


@pytest.mark.parametrize("bad", ["!!!bukan-base64", "", base64.b64encode(b"pendek").decode()])
def test_malformed_payload(bad):
    with pytest.raises(ca.DecryptionError):
        ca.decrypt(bad, "pw")


def test_unknown_version():
    raw = bytearray(base64.b64decode(ca.encrypt("halo", "pw")))
    raw[0] = 9
    with pytest.raises(ca.DecryptionError, match="Versi"):
        ca.decrypt(base64.b64encode(bytes(raw)).decode(), "pw")


def test_empty_inputs():
    with pytest.raises(ValueError):
        ca.encrypt("", "pw")
    with pytest.raises(ValueError):
        ca.encrypt("x", "")


def test_derive_key_deterministic():
    salt = b"\x01" * 16
    k1 = ca.derive_key("pw", salt, 1000)
    assert k1 == ca.derive_key("pw", salt, 1000) and len(k1) == 32
    assert k1 != ca.derive_key("pw2", salt, 1000)


def test_pbkdf2_matches_pycryptodome():
    """hashlib.pbkdf2_hmac harus identik dengan PBKDF2 pycryptodome."""
    from Crypto.Hash import SHA256
    from Crypto.Protocol.KDF import PBKDF2
    salt = b"\x02" * 16
    ref = PBKDF2("rahasia", salt, 32, count=2000, hmac_hash_module=SHA256)
    assert ca.derive_key("rahasia", salt, 2000) == ref
