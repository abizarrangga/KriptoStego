"""
Lapis 2 — QR Code.

* ``generate_qr``  : string Base64 -> matriks biner NumPy (1 = modul hitam),
  TANPA quiet zone (quiet zone ditambahkan kembali saat render/decode
  sehingga kapasitas citra tidak terbuang untuk modul putih konstan).
* ``decode_qr``    : matriks biner -> string, memakai OpenCV
  (``cv2.QRCodeDetector``) lalu fallback ke pyzbar.
* ``max_message_bytes`` : batas pesan maksimum berdasarkan kapasitas QR
  dan kapasitas citra cover.
"""
from __future__ import annotations

import logging

import cv2
import numpy as np
import segno

from core.crypto_aes import HEADER_LEN, b64_length

log = logging.getLogger(__name__)

try:  # pyzbar butuh DLL zbar; jika tidak tersedia cukup pakai OpenCV
    from pyzbar import pyzbar as _pyzbar
    PYZBAR_OK = True
except Exception:  # pragma: no cover - tergantung sistem
    _pyzbar = None
    PYZBAR_OK = False
    log.warning("pyzbar tidak dapat dimuat; decode QR hanya memakai OpenCV.")

EC_LEVELS = ("L", "M", "Q", "H")
QUIET_ZONE = 4

# Kapasitas mode byte (jumlah byte) QR versi 1..40 untuk level L, M, Q, H
# (ISO/IEC 18004, tabel 7).
BYTE_CAPACITY = [
    (17, 14, 11, 7), (32, 26, 20, 14), (53, 42, 32, 24), (78, 62, 46, 34),
    (106, 84, 60, 44), (134, 106, 74, 58), (154, 122, 86, 64), (192, 152, 108, 84),
    (230, 180, 130, 98), (271, 213, 151, 119), (321, 251, 177, 137), (367, 287, 203, 155),
    (425, 331, 241, 177), (458, 362, 258, 194), (520, 412, 292, 220), (586, 450, 322, 250),
    (644, 504, 364, 280), (718, 560, 394, 310), (792, 624, 442, 338), (858, 666, 482, 382),
    (929, 711, 509, 403), (1003, 779, 565, 439), (1091, 857, 611, 461), (1171, 911, 661, 511),
    (1273, 997, 715, 535), (1367, 1059, 751, 593), (1465, 1125, 805, 625), (1528, 1190, 868, 658),
    (1628, 1264, 908, 698), (1732, 1370, 982, 742), (1840, 1452, 1030, 790), (1952, 1538, 1112, 842),
    (2068, 1628, 1168, 898), (2188, 1722, 1228, 958), (2303, 1809, 1283, 983), (2431, 1911, 1351, 1051),
    (2563, 1989, 1423, 1093), (2699, 2099, 1499, 1139), (2809, 2213, 1579, 1219), (2953, 2331, 1663, 1273),
]


class QRError(Exception):
    """Kesalahan pada lapis QR (kapasitas terlampaui / QR tidak terbaca)."""


def _ec_index(ec: str) -> int:
    ec = (ec or "M").upper()
    if ec not in EC_LEVELS:
        raise QRError(f"Level error correction tidak valid: {ec} (pilih L/M/Q/H).")
    return EC_LEVELS.index(ec)


def modules_for_version(version: int) -> int:
    """Jumlah modul per sisi untuk versi QR tertentu (tanpa quiet zone)."""
    return 4 * version + 17


def version_for_length(n_bytes: int, ec: str = "M") -> int | None:
    """Versi QR terkecil yang menampung ``n_bytes`` byte (mode byte); None jika > v40."""
    idx = _ec_index(ec)
    for v, caps in enumerate(BYTE_CAPACITY, start=1):
        if caps[idx] >= n_bytes:
            return v
    return None


def max_qr_payload(ec: str = "M") -> int:
    """Kapasitas maksimum QR versi 40 (byte) untuk level EC tertentu."""
    return BYTE_CAPACITY[-1][_ec_index(ec)]


def message_bytes_for_b64(b64_len: int) -> int:
    """Panjang pesan maksimum (byte UTF-8) agar Base64-nya <= ``b64_len`` karakter."""
    return max(0, (b64_len // 4) * 3 - HEADER_LEN)


def max_message_bytes(ec: str, available_bits: int, scale: int = 1) -> dict:
    """Hitung batas pesan berdasarkan kapasitas QR dan kapasitas citra.

    ``available_bits`` = jumlah bit payload yang muat di citra (sudah dikurangi
    header). Setiap modul memakan ``scale**2`` bit.
    Mengembalikan dict: versi maksimum, modul, batas karakter.
    """
    idx = _ec_index(ec)
    best_v = 0
    for v in range(1, 41):
        n = modules_for_version(v)
        if n * n * scale * scale <= available_bits:
            best_v = v
    qr_limit = message_bytes_for_b64(BYTE_CAPACITY[-1][idx])
    if best_v == 0:
        return {"max_version": 0, "max_chars": 0, "qr_limit_chars": qr_limit}
    return {
        "max_version": best_v,
        "max_modules": modules_for_version(best_v),
        "max_chars": message_bytes_for_b64(BYTE_CAPACITY[best_v - 1][idx]),
        "qr_limit_chars": qr_limit,
    }


def generate_qr(data: str, ec: str = "M") -> tuple[np.ndarray, int]:
    """Buat QR Code dari string, kembalikan (matriks uint8 0/1, versi)."""
    _ec_index(ec)
    n = len(data.encode("utf-8"))
    if version_for_length(n, ec) is None:
        limit = message_bytes_for_b64(max_qr_payload(ec))
        raise QRError(
            f"Payload {n} byte melebihi kapasitas QR versi 40 level {ec.upper()} "
            f"({max_qr_payload(ec)} byte). Batas pesan ~{limit} karakter ASCII.")
    qr = segno.make(data, error=ec.lower(), mode="byte", micro=False, boost_error=False)
    matrix = np.array([[1 if m else 0 for m in row] for row in qr.matrix], dtype=np.uint8)
    return matrix, int(qr.version)


def render_qr(matrix: np.ndarray, module_px: int = 8, border: int = QUIET_ZONE) -> np.ndarray:
    """Render matriks modul menjadi citra grayscale (hitam=0, putih=255) dengan quiet zone."""
    m = np.pad(matrix.astype(np.uint8), border, constant_values=0)
    img = np.where(m == 1, 0, 255).astype(np.uint8)
    return np.kron(img, np.ones((module_px, module_px), dtype=np.uint8))


def _decode_image(img: np.ndarray) -> str | None:
    """Coba decode citra QR dengan OpenCV lalu pyzbar."""
    try:
        data, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
        if data:
            return data
    except cv2.error:
        pass
    if PYZBAR_OK:
        try:
            res = _pyzbar.decode(img, symbols=[_pyzbar.ZBarSymbol.QRCODE])
            if res:
                return res[0].data.decode("utf-8", errors="strict")
        except Exception:  # pragma: no cover
            pass
    return None


def decode_qr(matrix: np.ndarray) -> str:
    """Decode matriks modul QR hasil ekstraksi menjadi string.

    Dicoba beberapa ukuran modul karena detektor sensitif terhadap resolusi.
    """
    for px in (6, 8, 4, 10):
        out = _decode_image(render_qr(matrix, module_px=px))
        if out:
            return out
    raise QRError("QR Code tidak dapat dibaca (bit hasil ekstraksi rusak atau bukan QR).")


def decode_qr_image(img: np.ndarray) -> str:
    """Decode citra QR biasa (grayscale uint8)."""
    out = _decode_image(img)
    if not out:
        raise QRError("QR Code tidak dapat dibaca.")
    return out


def qr_info(b64: str, ec: str = "M") -> dict:
    """Ringkasan ukuran payload dan versi QR untuk string Base64."""
    n = len(b64)
    v = version_for_length(n, ec)
    return {"payload_b64_len": n, "version": v,
            "modules": modules_for_version(v) if v else None}


__all__ = ["generate_qr", "decode_qr", "decode_qr_image", "render_qr", "max_message_bytes",
           "version_for_length", "modules_for_version", "QRError", "EC_LEVELS",
           "b64_length", "qr_info"]
