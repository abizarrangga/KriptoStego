"""Unit test untuk endpoint API dan halaman Flask (LSB saja + koneksi sesi Pengujian)."""
import base64
import io

import numpy as np
import pytest
from PIL import Image

import app as web


@pytest.fixture
def client():
    web.app.config["TESTING"] = True
    with web.app.test_client() as c:
        yield c


def _png_bytes(arr: np.ndarray) -> io.BytesIO:
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    buf.seek(0)
    return buf


def test_pages_render(client):
    for url in ("/", "/ekstrak", "/pengujian", "/tentang"):
        r = client.get(url)
        assert r.status_code == 200, url


def test_encrypt_embed_extract_and_session_link(client, rgb256):
    r = client.post(
        "/api/encrypt-embed",
        data={
            "message": "Uji coba API tiga lapis LSB!",
            "password": "PasswordKuat#1",
            "ec": "M",
            "cover": (_png_bytes(rgb256), "cover_uji.png"),
        },
        content_type="multipart/form-data",
    )
    assert r.status_code == 200
    d = r.get_json()
    assert d["ok"] is True and d["method"] == "LSB"
    assert d["metrics"]["psnr"] > 45
    assert d["images"]["stego"].startswith("data:image/png;base64,")
    assert d["images"]["qr"].startswith("data:image/png;base64,")

    # Decode stego data-URL lalu kirim ke /api/extract-decrypt
    stego_raw = base64.b64decode(d["images"]["stego"].split(",", 1)[1])
    r2 = client.post(
        "/api/extract-decrypt",
        data={
            "password": "PasswordKuat#1",
            "stego": (io.BytesIO(stego_raw), "stego_uji.png"),
        },
        content_type="multipart/form-data",
    )
    assert r2.status_code == 200
    d2 = r2.get_json()
    assert d2["ok"] is True
    assert d2["message"] == "Uji coba API tiga lapis LSB!"
    assert all(v["ok"] for v in d2["layers"].values())

    # Pastikan sesi terakhir terhubung ke /api/experiments/session (tanpa bocorkan pesan/password)
    rs = client.get("/api/experiments/session")
    assert rs.status_code == 200
    ds = rs.get_json()
    assert ds["ok"] is True
    assert ds["embed"]["cover_name"] == "cover_uji.png"
    assert ds["embed"]["histogram"].startswith("data:image/png;base64,")
    assert ds["extract"]["stego_name"] == "stego_uji.png"
    assert ds["extract"]["ok"] is True
    assert "message" not in ds["extract"]

    # Password salah tidak boleh mengembalikan plaintext
    r3 = client.post(
        "/api/extract-decrypt",
        data={
            "password": "SalahPassword",
            "stego": (io.BytesIO(stego_raw), "stego_uji.png"),
        },
        content_type="multipart/form-data",
    )
    d3 = r3.get_json()
    assert d3["ok"] is False
    assert d3["message"] is None
    assert d3["layers"]["ekstraksi"]["ok"] is True
    assert d3["layers"]["qr"]["ok"] is True
    assert d3["layers"]["dekripsi"]["ok"] is False


def test_api_error_cases(client, gray256):
    # Pesan kosong
    r = client.post(
        "/api/encrypt-embed",
        data={"message": "", "password": "pw", "cover": (_png_bytes(gray256), "c.png")},
        content_type="multipart/form-data",
    )
    assert r.status_code == 400 and r.get_json()["ok"] is False

    # File bukan gambar
    r = client.post(
        "/api/encrypt-embed",
        data={"message": "halo", "password": "pw", "cover": (io.BytesIO(b"bukan gambar"), "a.txt")},
        content_type="multipart/form-data",
    )
    assert r.status_code == 400 and "bukan gambar" in r.get_json()["error"].lower()

    # Cover terlalu kecil
    small = np.zeros((16, 16), np.uint8)
    r = client.post(
        "/api/encrypt-embed",
        data={"message": "halo", "password": "pw", "cover": (_png_bytes(small), "s.png")},
        content_type="multipart/form-data",
    )
    assert r.status_code == 400 and r.get_json()["ok"] is False

    # Stego bukan hasil sistem
    r = client.post(
        "/api/extract-decrypt",
        data={"password": "pw", "stego": (_png_bytes(gray256), "c.png")},
        content_type="multipart/form-data",
    )
    d = r.get_json()
    assert d["ok"] is False and d["layers"]["ekstraksi"]["ok"] is False


def test_experiments_endpoints(client):
    r = client.get("/api/experiments/status")
    assert r.status_code == 200 and "running" in r.get_json()
    r2 = client.get("/api/experiments/results")
    assert r2.status_code == 200 and r2.get_json()["ok"] is True
    # Validasi tes tidak valid (termasuk T4/T5 yang sudah dihapus)
    assert client.post("/api/experiments/run", json={"tests": ["T4"]}).status_code == 400
    assert client.post("/api/experiments/run", json={"tests": ["T99"]}).status_code == 400
