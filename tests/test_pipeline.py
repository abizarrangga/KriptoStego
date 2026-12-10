"""Uji integrasi pipeline 3 lapis AES-256-GCM + QR Code + LSB."""
import numpy as np
import pytest

from core import pipeline


@pytest.mark.parametrize("params", [
    {},
    {"random_positions": True},
    {"mode": "G", "scale": 2},
    {"mode": "gray"},
])
def test_end_to_end(rgb256, params):
    msg = "Rapat jam 09.00 di ruang 3B — jangan terlambat!"
    out = pipeline.encrypt_embed(msg, "Rahasia#1", rgb256, "M", params)
    assert out["metrics"]["psnr"] > 45
    res = pipeline.extract_decrypt(out["stego"], "Rahasia#1")
    assert all(l["ok"] for l in res["layers"].values()), res["layers"]
    assert res["message"] == msg


def test_wrong_password_never_plaintext(gray256):
    out = pipeline.encrypt_embed("rahasia sekali", "benar", gray256)
    res = pipeline.extract_decrypt(out["stego"], "salah")
    assert res["message"] is None
    assert res["layers"]["ekstraksi"]["ok"] and res["layers"]["qr"]["ok"]
    assert not res["layers"]["dekripsi"]["ok"]


def test_too_long_message(gray256):
    with pytest.raises(pipeline.CapacityError, match="maksimal"):
        pipeline.encrypt_embed("x" * 2500, "pw", gray256)


def test_cover_too_small():
    with pytest.raises(pipeline.CapacityError, match="kecil"):
        pipeline.encrypt_embed("halo", "pw", np.zeros((16, 16), np.uint8))


def test_non_stego_image(gray256):
    res = pipeline.extract_decrypt(gray256, "pw")
    assert not res["layers"]["ekstraksi"]["ok"] and res["message"] is None


def test_max_400_chars(gray256):
    msg = "k" * 400
    out = pipeline.encrypt_embed(msg, "pw", gray256)
    assert pipeline.extract_decrypt(out["stego"], "pw")["message"] == msg
