"""
Pipeline 3 lapis (AES-256-GCM + QR Code + LSB) yang menyatukan modul inti.

Pengirim : pesan + password -> AES-GCM -> Base64 -> QR -> embed LSB -> stego (PNG)
Penerima : stego + password -> ekstrak QR (blind) -> decode -> Base64 -> AES-GCM -> pesan
"""
from __future__ import annotations

import time

import numpy as np

from core import crypto_aes, embed_lsb, metrics, qr_module
from core.crypto_aes import DecryptionError
from core.embed_lsb import StegoError
from core.qr_module import QRError


class CapacityError(Exception):
    """Pesan terlalu panjang untuk QR atau citra cover."""


def _ms(t0: float) -> float:
    return round((time.perf_counter() - t0) * 1000, 3)


def _available_bits(cover_shape, params: dict) -> tuple[int, int]:
    """(bit tersedia untuk payload LSB, skala) sesuai mode dan parameter."""
    mode = params.get("mode", "auto")
    if mode == "gray":
        shape = cover_shape[:2]
    elif mode in ("R", "G", "B"):
        shape = cover_shape[:2]
    elif mode == "RGB":
        shape = (*cover_shape[:2], 3)
    else:
        shape = cover_shape
    return embed_lsb.capacity_bits(shape, mode), int(params.get("scale", 1) or 1)


def check_capacity(message: str, cover_shape, ec: str = "M", params: dict | None = None) -> dict:
    """Validasi panjang pesan terhadap kapasitas QR dan citra; lempar CapacityError."""
    params = dict(params or {})
    n_bytes = len(message.encode("utf-8"))
    b64_len = crypto_aes.b64_length(n_bytes)
    version = qr_module.version_for_length(b64_len, ec)
    avail, scale = _available_bits(cover_shape, params)
    lim = qr_module.max_message_bytes(ec, avail, scale)
    max_chars = min(lim["max_chars"], lim["qr_limit_chars"])
    if version is None:
        raise CapacityError(
            f"Pesan terlalu panjang untuk QR Code level {ec}: {n_bytes} byte, "
            f"batas maksimal {lim['qr_limit_chars']} karakter (QR versi 40), dan "
            f"batas untuk cover ini {max_chars} karakter.")
    n_mod = qr_module.modules_for_version(version)
    need = n_mod * n_mod * scale * scale
    if need > avail:
        if max_chars <= 0:
            raise CapacityError("Citra cover terlalu kecil untuk QR Code versi terkecil "
                                f"(butuh {need} bit, tersedia {max(avail, 0)} bit).")
        raise CapacityError(
            f"Kapasitas citra cover tidak cukup: butuh {need} bit untuk QR versi {version}, "
            f"tersedia {avail} bit. Batas maksimal pesan untuk cover ini: {max_chars} "
            f"karakter (ASCII).")
    return {"message_bytes": n_bytes, "payload_b64_len": b64_len, "qr_version": version,
            "qr_modules": n_mod, "max_chars": max_chars, "capacity_bits": avail}


def encrypt_embed(message: str, password: str, cover: np.ndarray,
                  ec: str = "M", params: dict | None = None) -> dict:
    """Jalankan alur pengirim (AES-256-GCM -> QR -> LSB). Kembalikan stego, QR, metrik, waktu."""
    params = dict(params or {})
    if not message:
        raise ValueError("Pesan tidak boleh kosong.")
    if not password:
        raise ValueError("Password tidak boleh kosong.")
    cap = check_capacity(message, cover.shape, ec, params)
    t = {}

    t0 = time.perf_counter()
    b64 = crypto_aes.encrypt(message, password)
    t["enkripsi_ms"] = _ms(t0)

    t0 = time.perf_counter()
    matrix, version = qr_module.generate_qr(b64, ec)
    t["generate_qr_ms"] = _ms(t0)

    t0 = time.perf_counter()
    stego, info = embed_lsb.embed(cover, matrix, mode=params.get("mode", "auto"),
                                  scale=int(params.get("scale", 1) or 1),
                                  random_positions=bool(params.get("random_positions")),
                                  password=password)
    ref = embed_lsb.prepare_cover(cover, info["mode"])
    t["embed_ms"] = _ms(t0)
    t["total_ms"] = round(sum(t.values()), 3)

    return {
        "stego": stego, "cover_ref": ref, "qr_matrix": matrix, "qr_version": version,
        "payload_b64_len": len(b64), "message_bytes": cap["message_bytes"],
        "max_chars": cap["max_chars"], "embed_info": info, "timings": t,
        "metrics": {"mse": metrics.mse(ref, stego), "psnr": metrics.psnr(ref, stego),
                    "ssim": metrics.ssim(ref, stego)},
        "_b64": b64,
    }


def extract_decrypt(stego: np.ndarray, password: str) -> dict:
    """Jalankan alur penerima (ekstraksi blind LSB -> decode QR -> dekripsi AES-GCM)."""
    res = {"layers": {"ekstraksi": {"ok": False, "msg": ""},
                      "qr": {"ok": False, "msg": ""},
                      "dekripsi": {"ok": False, "msg": ""}},
           "message": None, "qr_matrix": None, "timings": {}}
    L = res["layers"]
    t = res["timings"]

    t0 = time.perf_counter()
    try:
        matrix, info = embed_lsb.extract(stego, password=password)
        res["qr_matrix"] = matrix
        res["extract_info"] = info
        L["ekstraksi"] = {"ok": True, "msg": f"Header valid, {info['n_modules']}x"
                          f"{info['n_modules']} modul QR diekstrak (mode {info['mode']})."}
    except StegoError as e:
        L["ekstraksi"]["msg"] = str(e)
        L["qr"]["msg"] = "Dilewati (ekstraksi gagal)."
        L["dekripsi"]["msg"] = "Dilewati (ekstraksi gagal)."
        return res
    finally:
        t["ekstraksi_ms"] = _ms(t0)

    t0 = time.perf_counter()
    try:
        b64 = qr_module.decode_qr(matrix)
        L["qr"] = {"ok": True, "msg": f"QR terbaca ({len(b64)} karakter Base64)."}
    except QRError as e:
        L["qr"]["msg"] = str(e)
        L["dekripsi"]["msg"] = "Dilewati (QR tidak terbaca)."
        return res
    finally:
        t["decode_qr_ms"] = _ms(t0)

    t0 = time.perf_counter()
    try:
        res["message"] = crypto_aes.decrypt(b64, password)
        L["dekripsi"] = {"ok": True, "msg": "Tag GCM valid, pesan berhasil didekripsi."}
    except DecryptionError as e:
        L["dekripsi"]["msg"] = str(e)
    finally:
        t["dekripsi_ms"] = _ms(t0)
    return res
