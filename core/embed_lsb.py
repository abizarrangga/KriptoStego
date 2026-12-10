"""
Lapis 3a — Penyisipan LSB (spatial domain).

Bit matriks QR disisipkan ke bit terendah (LSB) piksel cover.

Tata letak bit pada "carrier" (deret nilai piksel yang dipakai):
    [ header 104 bit (posisi berurutan) | payload bit QR (berurutan / acak) ]

Header (13 byte) berisi magic bytes, metode, mode, jumlah modul QR, skala,
dan CRC-16 sehingga ekstraksi tidak membutuhkan informasi dari luar.
Skala ``s`` = setiap bit modul diulang ``s*s`` kali (seluruh deret bit
disalin ``s*s`` kali) dan saat ekstraksi dipakai *majority vote*.
"""
from __future__ import annotations

import binascii
import hashlib
import struct
from dataclasses import dataclass

import numpy as np

MAGIC = b"KSQR"
HEADER_VERSION = 1
HEADER_FMT = ">4sBBBBBBB"          # magic, ver, method, flags, n, scale, p1, p2
HEADER_BYTES = struct.calcsize(HEADER_FMT) + 2  # + CRC-16
HEADER_BITS = HEADER_BYTES * 8     # 104 bit

METHOD_LSB = 0
METHOD_DWT = 1
LSB_MODES = ("gray", "R", "G", "B", "RGB")
PERM_SALT = b"KriptoStego-perm-v1"  # salt domain tetap untuk seed permutasi
PERM_ITER = 600_000


class StegoError(Exception):
    """Kesalahan pada lapis penyisipan/ekstraksi."""


# ----------------------------------------------------------------- header ---
@dataclass
class Header:
    """Isi header yang ditanam di citra stego."""
    method: int
    flags: int
    n_modules: int
    scale: int
    p1: int = 0
    p2: int = 0

    def to_bits(self) -> np.ndarray:
        """Serialisasi header menjadi array bit (dengan CRC-16)."""
        body = struct.pack(HEADER_FMT, MAGIC, HEADER_VERSION, self.method, self.flags,
                           self.n_modules, self.scale, self.p1, self.p2)
        crc = binascii.crc_hqx(body, 0xFFFF)
        return bytes_to_bits(body + struct.pack(">H", crc))

    @classmethod
    def from_bits(cls, bits: np.ndarray) -> "Header | None":
        """Parse bit header; kembalikan None bila magic/CRC tidak cocok."""
        raw = bits_to_bytes(bits[:HEADER_BITS])
        body, crc = raw[:-2], struct.unpack(">H", raw[-2:])[0]
        if binascii.crc_hqx(body, 0xFFFF) != crc:
            return None
        magic, ver, method, flags, n, scale, p1, p2 = struct.unpack(HEADER_FMT, body)
        if magic != MAGIC or ver != HEADER_VERSION or n < 21 or scale < 1:
            return None
        return cls(method, flags, n, scale, p1, p2)


def bytes_to_bits(data: bytes) -> np.ndarray:
    """Ubah bytes menjadi array bit uint8 (MSB lebih dulu)."""
    return np.unpackbits(np.frombuffer(data, dtype=np.uint8))


def bits_to_bytes(bits: np.ndarray) -> bytes:
    """Ubah array bit menjadi bytes."""
    return np.packbits(bits.astype(np.uint8)).tobytes()


def spread_bits(matrix: np.ndarray, scale: int) -> np.ndarray:
    """Ratakan matriks QR lalu salin ``scale**2`` kali (redundansi)."""
    return np.tile(matrix.astype(np.uint8).ravel(), scale * scale)


def collect_bits(bits: np.ndarray, n_modules: int, scale: int) -> np.ndarray:
    """Kebalikan ``spread_bits``: majority vote lalu bentuk matriks n x n."""
    reps = scale * scale
    votes = bits[: n_modules * n_modules * reps].reshape(reps, -1).sum(axis=0)
    # Seri (jumlah suara sama) dianggap 1/hitam
    return (votes * 2 >= reps).astype(np.uint8).reshape(n_modules, n_modules)


def permutation_seed(password: str) -> int:
    """Seed PRNG permutasi posisi, diturunkan dari password via PBKDF2."""
    if not password:
        raise StegoError("Mode posisi acak membutuhkan password.")
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), PERM_SALT, PERM_ITER, 32)
    return int.from_bytes(key, "big")


# ---------------------------------------------------------------- carrier ---
def _resolve_mode(cover: np.ndarray, mode: str) -> str:
    if mode in (None, "", "auto"):
        return "gray" if cover.ndim == 2 else "RGB"
    if mode not in LSB_MODES:
        raise StegoError(f"Mode LSB tidak valid: {mode}.")
    return mode


def to_gray(img: np.ndarray) -> np.ndarray:
    """Konversi RGB ke grayscale (ITU-R BT.601, sama seperti Pillow 'L')."""
    if img.ndim == 2:
        return img
    r, g, b = img[..., 0].astype(np.float64), img[..., 1], img[..., 2]
    return np.clip(np.round(0.299 * r + 0.587 * g + 0.114 * b), 0, 255).astype(np.uint8)


def prepare_cover(cover: np.ndarray, mode: str) -> np.ndarray:
    """Sesuaikan bentuk cover dengan mode (gray -> 2D, mode warna -> 3 channel)."""
    if mode == "gray":
        return to_gray(cover).copy()
    if cover.ndim == 2:
        return np.stack([cover] * 3, axis=-1).copy()
    return cover[..., :3].copy()


def _carrier_view(img: np.ndarray, mode: str) -> np.ndarray:
    """Deret nilai piksel (1D) yang dipakai sebagai pembawa bit."""
    if mode == "gray":
        return img.reshape(-1)
    if mode == "RGB":
        return img.reshape(-1)
    return img[..., "RGB".index(mode)].reshape(-1)


def capacity_bits(shape: tuple, mode: str = "auto") -> int:
    """Jumlah bit payload yang muat (sudah dikurangi header) untuk bentuk cover."""
    h, w = shape[0], shape[1]
    channels = len(shape) == 3 and shape[2] or 1
    m = mode if mode not in (None, "", "auto") else ("gray" if channels == 1 else "RGB")
    per_px = 3 if m == "RGB" else 1
    return h * w * per_px - HEADER_BITS


def _payload_positions(total: int, needed: int, random_pos: bool, password: str | None):
    """Indeks carrier untuk bit payload (setelah area header)."""
    if not random_pos:
        return np.arange(HEADER_BITS, HEADER_BITS + needed)
    rng = np.random.Generator(np.random.PCG64(permutation_seed(password)))
    perm = rng.permutation(total - HEADER_BITS)[:needed]
    return perm + HEADER_BITS


# ---------------------------------------------------------- embed/extract ---
def embed(cover: np.ndarray, matrix: np.ndarray, mode: str = "auto", scale: int = 1,
          random_positions: bool = False, password: str | None = None) -> tuple[np.ndarray, dict]:
    """Sisipkan matriks QR ke LSB citra cover.

    Mengembalikan (citra stego uint8, info).
    """
    mode = _resolve_mode(cover, mode)
    img = prepare_cover(cover, mode)
    n = int(matrix.shape[0])
    if scale < 1 or scale > 255:
        raise StegoError("Skala harus 1..255.")
    payload = spread_bits(matrix, scale)
    carrier = _carrier_view(img, mode)
    if HEADER_BITS + payload.size > carrier.size:
        raise StegoError(
            f"Kapasitas cover tidak cukup: butuh {HEADER_BITS + payload.size} bit, "
            f"tersedia {carrier.size} bit (mode {mode}, skala {scale}).")
    flags = LSB_MODES.index(mode) | (8 if random_positions else 0)
    header = Header(METHOD_LSB, flags, n, scale).to_bits()
    flat = carrier.copy()
    flat[:HEADER_BITS] = (flat[:HEADER_BITS] & 0xFE) | header
    pos = _payload_positions(flat.size, payload.size, random_positions, password)
    flat[pos] = (flat[pos] & 0xFE) | payload
    if mode in ("gray", "RGB"):
        stego = flat.reshape(img.shape)
    else:
        stego = img.copy()
        stego[..., "RGB".index(mode)] = flat.reshape(img.shape[:2])
    info = {"mode": mode, "scale": scale, "random_positions": random_positions,
            "bits_used": int(HEADER_BITS + payload.size), "bits_capacity": int(carrier.size)}
    return stego.astype(np.uint8), info


def read_header(stego: np.ndarray) -> tuple[Header, str]:
    """Cari header LSB yang valid; kembalikan (header, mode)."""
    candidates = ["gray"] if stego.ndim == 2 else ["RGB", "R", "G", "B"]
    for mode in candidates:
        carrier = _carrier_view(stego, mode)
        if carrier.size < HEADER_BITS:
            continue
        hdr = Header.from_bits(carrier[:HEADER_BITS] & 1)
        if hdr and hdr.method == METHOD_LSB and LSB_MODES[hdr.flags & 7] == mode:
            return hdr, mode
    raise StegoError("Header LSB tidak ditemukan: citra bukan hasil sistem ini, "
                     "metode salah, atau citra telah dimodifikasi.")


def extract(stego: np.ndarray, password: str | None = None) -> tuple[np.ndarray, dict]:
    """Ekstrak matriks QR dari citra stego LSB (blind)."""
    hdr, mode = read_header(stego)
    random_pos = bool(hdr.flags & 8)
    carrier = _carrier_view(stego, mode)
    needed = hdr.n_modules * hdr.n_modules * hdr.scale * hdr.scale
    if HEADER_BITS + needed > carrier.size:
        raise StegoError("Header rusak: ukuran payload melebihi kapasitas citra.")
    pos = _payload_positions(carrier.size, needed, random_pos, password)
    bits = carrier[pos] & 1
    matrix = collect_bits(bits, hdr.n_modules, hdr.scale)
    return matrix, {"mode": mode, "scale": hdr.scale, "n_modules": hdr.n_modules,
                    "random_positions": random_pos}
