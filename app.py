"""
Aplikasi web Flask KriptoStego (AES-256-GCM + QR Code + LSB, lokal 127.0.0.1).

Keamanan: password dan pesan hanya diproses di memori; tidak pernah ditulis
ke disk maupun log. Citra hasil dikirim kembali sebagai data-URL Base64.
Sesi terakhir (cover asli, stego, metrik, dan status ekstraksi) disimpan di
memori RAM saja agar halaman Pengujian dapat langsung menampilkan perbandingan
cover asli vs stego serta menjalankan T1/T2/T3/T6 memakai citra cover tersebut.
"""
from __future__ import annotations

import base64
import csv
import datetime
import io
import logging
import math
import os
import threading
import traceback

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from flask import Flask, jsonify, render_template, request, send_from_directory
from PIL import Image, UnidentifiedImageError

from core import embed_lsb, pipeline, qr_module
from core.pipeline import CapacityError

ROOT = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(ROOT, "results")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB
log = logging.getLogger("kriptostego")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

# Menyimpan ringkasan sesi terakhir DI MEMORI RAM saja (tanpa password & tanpa plaintext)
_last_session: dict = {"embed": None, "extract": None}
_session_lock = threading.Lock()


class InputError(Exception):
    """Kesalahan input dari pengguna (HTTP 400)."""


# ---------------------------------------------------------------- helper ---
def load_image(file_storage, label: str = "citra") -> tuple[np.ndarray, str]:
    """Baca file upload menjadi (array uint8, nama file)."""
    if file_storage is None or file_storage.filename == "":
        raise InputError(f"File {label} belum dipilih.")
    name = os.path.basename(file_storage.filename)
    data = file_storage.read()
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except (UnidentifiedImageError, OSError, ValueError):
        raise InputError(f"File {label} bukan gambar yang valid (gunakan PNG/BMP/JPG).") from None
    if img.mode in ("L", "1", "LA", "I", "I;16", "F") or (
            img.mode == "P" and _palette_is_gray(img)):
        img = img.convert("L")
    else:
        img = img.convert("RGB")
    return np.array(img, dtype=np.uint8), name


def _palette_is_gray(img: Image.Image) -> bool:
    rgb = np.array(img.convert("RGB"))
    return bool((rgb[..., 0] == rgb[..., 1]).all() and (rgb[..., 1] == rgb[..., 2]).all())


def to_data_url(arr: np.ndarray) -> str:
    """Encode array citra menjadi data-URL PNG."""
    buf = io.BytesIO()
    Image.fromarray(arr.astype(np.uint8)).save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def diff_image(a: np.ndarray, b: np.ndarray, gain: int = 80) -> np.ndarray:
    """Citra selisih |a-b| diperbesar agar perubahan LSB terlihat."""
    d = np.abs(a.astype(np.int16) - b.astype(np.int16))
    if d.ndim == 3:
        d = d.max(axis=2)
    return np.clip(d * gain, 0, 255).astype(np.uint8)


def histogram_data_url(cover_ref: np.ndarray, stego: np.ndarray, name: str) -> str:
    """Buat grafik histogram Cover Asli vs Stego LSB (data-URL PNG)."""
    ref = embed_lsb.to_gray(cover_ref).ravel()
    stg = embed_lsb.to_gray(stego).ravel()
    fig, ax = plt.subplots(figsize=(6.4, 3.2), dpi=150)
    bins = np.arange(257)
    ax.hist(ref, bins=bins, alpha=0.55, label="Cover Asli", color="#2563eb", histtype="stepfilled")
    ax.hist(stg, bins=bins, alpha=0.9, label="Stego (LSB)", color="#dc2626",
            histtype="step", linewidth=1.2)
    ax.set_title(f"Perbandingan Histogram Cover Asli vs Stego LSB ({name})", fontsize=9.5)
    ax.set_xlabel("Nilai Intensitas Piksel (0–255)", fontsize=8.5)
    ax.set_ylabel("Frekuensi Piksel", fontsize=8.5)
    ax.legend(fontsize=8)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _num(x):
    """Konversi float aman untuk JSON (inf -> None)."""
    if isinstance(x, float) and (math.isinf(x) or math.isnan(x)):
        return None
    return x


def _form_int(name, default):
    v = request.form.get(name, "")
    try:
        return int(v) if v.strip() else default
    except ValueError:
        raise InputError(f"Parameter {name} harus bilangan bulat.") from None


@app.errorhandler(413)
def too_large(_):
    return jsonify(ok=False, error="Ukuran file melebihi batas 16 MB."), 413


# ----------------------------------------------------------------- pages ---
@app.route("/")
def page_embed():
    return render_template("embed.html", active="embed")


@app.route("/ekstrak")
def page_extract():
    return render_template("extract.html", active="extract")


@app.route("/pengujian")
def page_experiments():
    return render_template("experiments.html", active="experiments")


@app.route("/tentang")
def page_about():
    return render_template("about.html", active="about")


# ------------------------------------------------------------------- API ---
@app.post("/api/encrypt-embed")
def api_encrypt_embed():
    """Pesan + password + cover -> stego PNG LSB (beserta QR, metrik, waktu)."""
    try:
        message = request.form.get("message", "")
        password = request.form.get("password", "")
        ec = request.form.get("ec", "M").upper()
        if not message:
            raise InputError("Pesan tidak boleh kosong.")
        if not password:
            raise InputError("Password tidak boleh kosong.")
        if ec not in qr_module.EC_LEVELS:
            raise InputError("Level EC harus L, M, Q, atau H.")
        cover, cover_name = load_image(request.files.get("cover"), "cover")
        params = {
            "mode": request.form.get("mode", "auto"),
            "scale": _form_int("scale", 1),
            "random_positions": request.form.get("random_positions") in ("1", "true", "on"),
        }
        out = pipeline.encrypt_embed(message, password, cover, ec, params)
    except (InputError, CapacityError, ValueError) as e:
        return jsonify(ok=False, error=str(e)), 400
    except Exception as e:
        log.warning("encrypt-embed gagal: %s", type(e).__name__)
        return jsonify(ok=False, error=str(e)), 400

    m = out["metrics"]
    images = {
        "cover": to_data_url(out["cover_ref"]),
        "qr": to_data_url(qr_module.render_qr(out["qr_matrix"], 8)),
        "stego": to_data_url(out["stego"]),
        "diff": to_data_url(diff_image(out["cover_ref"], out["stego"])),
    }
    metrics_json = {"mse": _num(m["mse"]), "psnr": _num(m["psnr"]), "ssim": _num(m["ssim"])}

    # Simpan ringkasan ke memori RAM agar langsung tampil di halaman Pengujian
    with _session_lock:
        _last_session["embed"] = {
            "cover_name": cover_name,
            "cover_raw": cover,
            "cover_ref": out["cover_ref"],
            "stego": out["stego"],
            "qr_matrix": out["qr_matrix"],
            "ec": ec,
            "params": params,
            "metrics": metrics_json,
            "timings": out["timings"],
            "qr_version": out["qr_version"],
            "qr_modules": int(out["qr_matrix"].shape[0]),
            "payload_b64_len": out["payload_b64_len"],
            "message_bytes": out["message_bytes"],
            "max_chars": out["max_chars"],
            "embed_info": out["embed_info"],
            "size": [int(out["stego"].shape[1]), int(out["stego"].shape[0])],
            "images": images,
            "histogram": histogram_data_url(out["cover_ref"], out["stego"], cover_name),
            "timestamp": datetime.datetime.now().strftime("%H:%M:%S"),
        }

    return jsonify(
        ok=True, method="LSB", ec=ec, images=images, metrics=metrics_json,
        timings=out["timings"], qr_version=out["qr_version"],
        qr_modules=int(out["qr_matrix"].shape[0]),
        payload_b64_len=out["payload_b64_len"], message_bytes=out["message_bytes"],
        max_chars=out["max_chars"], embed_info=out["embed_info"],
        size=[int(out["stego"].shape[1]), int(out["stego"].shape[0])],
        warning="Simpan citra stego sebagai PNG. Menyimpan ulang/kompresi ke JPEG akan "
                "merusak bit LSB yang tersembunyi.",
    )


@app.post("/api/extract-decrypt")
def api_extract_decrypt():
    """Stego LSB + password -> pesan asli dengan status tiap lapis."""
    try:
        password = request.form.get("password", "")
        if not password:
            raise InputError("Password tidak boleh kosong.")
        stego, stego_name = load_image(request.files.get("stego"), "stego")
    except InputError as e:
        return jsonify(ok=False, error=str(e)), 400
    res = pipeline.extract_decrypt(stego, password)
    ok = res["message"] is not None
    qr_url = (to_data_url(qr_module.render_qr(res["qr_matrix"], 6))
              if res["qr_matrix"] is not None else None)

    # Catat status ekstraksi terakhir di memori RAM (tanpa teks pesan / password)
    with _session_lock:
        _last_session["extract"] = {
            "stego_name": stego_name,
            "ok": ok,
            "layers": res["layers"],
            "timings": res["timings"],
            "extract_info": res.get("extract_info"),
            "qr_image": qr_url,
            "message_bytes": len(res["message"].encode("utf-8")) if ok else 0,
            "timestamp": datetime.datetime.now().strftime("%H:%M:%S"),
        }

    return jsonify(
        ok=ok, message=res["message"], layers=res["layers"], timings=res["timings"],
        extract_info=res.get("extract_info"), qr_image=qr_url,
        error=None if ok else next(
            (f"Lapis {k}: {v['msg']}" for k, v in res["layers"].items() if not v["ok"]), None),
    )


@app.get("/api/experiments/session")
def api_experiments_session():
    """Kembalikan ringkasan sesi Enkripsi & Ekstrak terakhir (dari RAM) untuk halaman Pengujian."""
    with _session_lock:
        emb = _last_session["embed"]
        ext = _last_session["extract"]
        embed_out = None
        if emb is not None:
            embed_out = {k: emb[k] for k in (
                "cover_name", "ec", "metrics", "timings", "qr_version", "qr_modules",
                "payload_b64_len", "message_bytes", "max_chars", "embed_info",
                "size", "images", "histogram", "timestamp",
            )}
    return jsonify(ok=True, embed=embed_out, extract=ext)


# ------------------------------------------------------------ eksperimen ---
_job = {"running": False, "progress": 0.0, "stage": "", "error": None, "done": False}
_job_lock = threading.Lock()
VALID_TESTS = {"T1", "T2", "T3", "T6"}


def _run_job(tests, reps, custom_samples, session_embed):
    from experiments import run_all

    def progress(frac, stage):
        _job["progress"], _job["stage"] = round(float(frac) * 100, 1), stage

    try:
        run_all.run(tests=tests, reps=reps, progress=progress,
                    custom_samples=custom_samples, session_embed=session_embed)
        _job["done"] = True
    except Exception as e:  # pragma: no cover
        _job["error"] = f"{type(e).__name__}: {e}"
        log.error("Eksperimen gagal:\n%s", traceback.format_exc())
    finally:
        _job["running"] = False


@app.post("/api/experiments/run")
def api_experiments_run():
    """Jalankan pengujian T1, T2, T3, T6 memakai citra dari sesi Enkripsi & Sisipkan."""
    data = request.get_json(silent=True) or request.form
    tests = data.get("tests") or ["T1", "T2", "T3", "T6"]
    if isinstance(tests, str):
        tests = [t.strip() for t in tests.split(",") if t.strip()]
    try:
        reps = max(1, min(50, int(data.get("reps", 10))))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="reps harus bilangan bulat."), 400
    if not set(tests) <= VALID_TESTS:
        return jsonify(ok=False, error="Daftar tes harus bagian dari T1, T2, T3, T6."), 400

    with _session_lock:
        emb = _last_session["embed"]
        if emb is None:
            return jsonify(
                ok=False,
                error="Belum ada citra dari halaman Enkripsi & Sisipkan. Silakan sisipkan "
                      "pesan pada gambar Anda terlebih dahulu di halaman Enkripsi & Sisipkan.",
            ), 400
        custom_samples = [(emb["cover_name"], emb["cover_raw"].copy())]
        session_snap = {
            "cover_name": emb["cover_name"],
            "cover_ref": emb["cover_ref"].copy(),
            "stego": emb["stego"].copy(),
            "qr_matrix": emb["qr_matrix"].copy(),
            "qr_version": emb["qr_version"],
            "metrics": dict(emb["metrics"]),
            "ec": emb["ec"],
            "params": dict(emb["params"]),
        }

    with _job_lock:
        if _job["running"]:
            return jsonify(ok=False, error="Eksperimen sedang berjalan."), 409
        _job.update(running=True, progress=0.0, stage="Memulai...", error=None, done=False)
    threading.Thread(target=_run_job, args=(tests, reps, custom_samples, session_snap),
                     daemon=True).start()
    return jsonify(ok=True, tests=tests, reps=reps, cover_name=session_snap["cover_name"])


@app.get("/api/experiments/status")
def api_experiments_status():
    return jsonify(dict(_job))


@app.get("/api/experiments/results")
def api_experiments_results():
    """Daftar CSV (beserta isi tabel) dan figur yang tersedia di folder results/."""
    tables, figures = {}, []
    if os.path.isdir(RESULTS_DIR):
        for name in sorted(os.listdir(RESULTS_DIR)):
            if name.endswith(".csv"):
                with open(os.path.join(RESULTS_DIR, name), encoding="utf-8") as f:
                    rows = list(csv.reader(f))
                tables[name] = {"header": rows[0] if rows else [], "rows": rows[1:501],
                                "total_rows": max(0, len(rows) - 1)}
        fig_dir = os.path.join(RESULTS_DIR, "figures")
        if os.path.isdir(fig_dir):
            figures = sorted(f for f in os.listdir(fig_dir) if f.endswith(".png"))
    return jsonify(ok=True, tables=tables, figures=figures)


@app.get("/results/<path:filename>")
def download_result(filename):
    """Unduh file hasil eksperimen (CSV/PNG)."""
    as_attach = request.args.get("download") == "1"
    return send_from_directory(RESULTS_DIR, filename, as_attachment=as_attach)


if __name__ == "__main__":
    # Wajib hanya bind ke localhost
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
