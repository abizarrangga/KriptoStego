"""
Lapis 1 — Enkripsi AES-256-GCM.

Format payload biner (sebelum Base64):
    [version 1B | salt 16B | nonce 12B | tag 16B | ciphertext]

Kunci 256-bit diturunkan dari password dengan PBKDF2-HMAC-SHA256
(600.000 iterasi, salt acak 16 byte per pesan). Derivasi memakai
``hashlib.pbkdf2_hmac`` (implementasi OpenSSL, hasil identik dengan
PBKDF2 pycryptodome namun lebih cepat); enkripsi memakai pycryptodome.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import secrets

from Crypto.Cipher import AES

VERSION = 1
SALT_LEN = 16
NONCE_LEN = 12
TAG_LEN = 16
KEY_LEN = 32
ITERATIONS = 600_000
HEADER_LEN = 1 + SALT_LEN + NONCE_LEN + TAG_LEN  # 45 byte overhead


class DecryptionError(Exception):
    """Dilempar bila dekripsi gagal (password salah, data rusak, format salah)."""


def derive_key(password: str, salt: bytes, iterations: int = ITERATIONS) -> bytes:
    """Turunkan kunci AES-256 (32 byte) dari password memakai PBKDF2-HMAC-SHA256."""
    if not isinstance(password, str) or password == "":
        raise ValueError("Password tidak boleh kosong.")
    if len(salt) != SALT_LEN:
        raise ValueError(f"Salt harus {SALT_LEN} byte.")
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations, KEY_LEN)


def encrypt_bytes(plaintext: bytes, password: str, *, salt: bytes | None = None,
                  nonce: bytes | None = None, iterations: int = ITERATIONS) -> bytes:
    """Enkripsi byte mentah dan kembalikan payload biner berformat lengkap.

    Parameter ``salt``/``nonce`` hanya untuk pengujian (avalanche); dalam
    penggunaan normal keduanya dibangkitkan acak.
    """
    salt = salt if salt is not None else secrets.token_bytes(SALT_LEN)
    nonce = nonce if nonce is not None else secrets.token_bytes(NONCE_LEN)
    key = derive_key(password, salt, iterations)
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce, mac_len=TAG_LEN)
    cipher.update(bytes([VERSION]))  # versi ikut diautentikasi (AAD)
    ciphertext, tag = cipher.encrypt_and_digest(plaintext)
    return bytes([VERSION]) + salt + nonce + tag + ciphertext


def encrypt(plaintext: str, password: str) -> str:
    """Enkripsi pesan teks, kembalikan payload dalam bentuk string Base64."""
    if not isinstance(plaintext, str) or plaintext == "":
        raise ValueError("Pesan tidak boleh kosong.")
    raw = encrypt_bytes(plaintext.encode("utf-8"), password)
    return base64.b64encode(raw).decode("ascii")


def decrypt_bytes(raw: bytes, password: str, iterations: int = ITERATIONS) -> bytes:
    """Dekripsi payload biner. Gagal dengan ``DecryptionError`` bila tag tidak cocok."""
    if len(raw) < HEADER_LEN:
        raise DecryptionError("Payload terlalu pendek / bukan payload sistem ini.")
    if raw[0] != VERSION:
        raise DecryptionError(f"Versi payload tidak dikenal ({raw[0]}).")
    salt = raw[1:1 + SALT_LEN]
    nonce = raw[1 + SALT_LEN:1 + SALT_LEN + NONCE_LEN]
    tag = raw[1 + SALT_LEN + NONCE_LEN:HEADER_LEN]
    ciphertext = raw[HEADER_LEN:]
    key = derive_key(password, salt, iterations)
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce, mac_len=TAG_LEN)
    cipher.update(raw[:1])
    try:
        return cipher.decrypt_and_verify(ciphertext, tag)
    except ValueError:
        # Tag GCM tidak valid: password salah atau data telah berubah
        raise DecryptionError("Verifikasi tag GCM gagal: password salah atau data rusak.") from None


def decrypt(payload_b64: str, password: str) -> str:
    """Dekripsi payload Base64 menjadi pesan teks asli."""
    if not password:
        raise DecryptionError("Password tidak boleh kosong.")
    try:
        raw = base64.b64decode(payload_b64.encode("ascii"), validate=True)
    except (binascii.Error, UnicodeEncodeError, ValueError):
        raise DecryptionError("Payload bukan Base64 yang valid.") from None
    pt = decrypt_bytes(raw, password)
    try:
        return pt.decode("utf-8")
    except UnicodeDecodeError:
        raise DecryptionError("Plaintext bukan UTF-8 yang valid.") from None


def b64_length(n_bytes: int) -> int:
    """Panjang string Base64 untuk pesan berukuran ``n_bytes`` byte (UTF-8)."""
    return 4 * ((HEADER_LEN + n_bytes + 2) // 3)
