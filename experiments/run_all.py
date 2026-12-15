"""
Modul pengujian (T1, T2, T3, T4) khusus metode LSB (AES-256-GCM + QR Code + LSB).

Menyimpan hasil tabel ke ``results/*.csv`` dan grafik 300 DPI
(label Bahasa Indonesia) ke ``results/figures/*.png``.

Penggunaan CLI:
    python experiments/run_all.py
    python experiments/run_all.py --reps 10 --tests T1,T2,T3,T4
"""
from __future__ import annotations

import argparse
import base64
import csv
import io
import os
import random
import string
import sys
import time
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import generate_samples
from core import embed_lsb, metrics, pipeline, qr_module

RESULTS_DIR = os.path.join(ROOT, "results")
FIGURES_DIR = os.path.join(RESULTS_DIR, "figures")

LENGTHS = [20, 50, 100, 200, 400]
PASSWORD = "KunciPenelitian#2026"
EC_DEFAULT = "M"
LSB_PARAMS = {"mode": "auto", "scale": 1, "random_positions": False}


def _load_samples() -> list[tuple[str, np.ndarray]]:
    paths = generate_samples.ensure_samples()
    out = []
    for p in paths:
        img = Image.open(p)
        arr = np.array(img.convert("L") if img.mode in ("L", "1", "LA") else img.convert("RGB"),
                       dtype=np.uint8)
        out.append((os.path.basename(p), arr))
    return out


def _rand_msg(rng: random.Random, length: int) -> str:
    alphabet = string.ascii_letters + string.digits + " ,.;:-_"
    return "".join(rng.choice(alphabet) for _ in range(length))


def _write_csv(name: str, header: list[str], rows: list[list]):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def _setup_plt():
    plt.rcParams.update({
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.labelsize": 10,
        "legend.fontsize": 9,
        "figure.dpi": 300,
    })


# ---------------------------------------------------------- T1: Kualitas ---
def run_t1(samples, progress=None, ec: str = EC_DEFAULT,
           lsb_params: dict | None = None) -> list[dict]:
    """T1: Imperceptibility (cover x panjang pesan -> MSE, PSNR, SSIM)."""
    params = dict(lsb_params or LSB_PARAMS)
    rng = random.Random(101)
    rows, records = [], []
    total = len(samples) * len(LENGTHS)
    done = 0
    for name, cover in samples:
        for length in LENGTHS:
            msg = _rand_msg(rng, length)
            out = pipeline.encrypt_embed(msg, PASSWORD, cover, ec, params)
            m = out["metrics"]
            rec = {
                "citra": name, "ukuran": f"{cover.shape[1]}x{cover.shape[0]}",
                "panjang_pesan": length, "metode": "LSB",
                "versi_qr": out["qr_version"], "payload_b64": out["payload_b64_len"],
                "mse": round(m["mse"], 6), "psnr_db": round(m["psnr"], 4),
                "ssim": round(m["ssim"], 6),
            }
            records.append(rec)
            rows.append(list(rec.values()))
            done += 1
            if progress:
                progress(done / total, f"T1 Imperceptibility ({done}/{total})")
    _write_csv("t1_imperceptibility.csv",
               ["citra", "ukuran", "panjang_pesan", "metode", "versi_qr",
                "payload_b64", "mse", "psnr_db", "ssim"], rows)
    return records


# -------------------------------------------- T2 & T3: Ekstraksi & Waktu ---
def run_t2_t3(samples, reps: int = 10, do_t2: bool = True, do_t3: bool = True,
              progress=None, ec: str = EC_DEFAULT,
              lsb_params: dict | None = None) -> tuple[list[dict], list[dict]]:
    """T2 (keberhasilan ekstraksi & BER) dan T3 (waktu komputasi rata-rata & std)."""
    params = dict(lsb_params or LSB_PARAMS)
    rng = random.Random(202)
    t2_rows, t2_recs = [], []
    tm: dict[str, list[float]] = defaultdict(list)
    total = len(samples) * len(LENGTHS) * reps
    done = 0
    for name, cover in samples:
        for length in LENGTHS:
            qr_ok = dec_ok = 0
            bers = []
            for _ in range(reps):
                msg = _rand_msg(rng, length)
                out = pipeline.encrypt_embed(msg, PASSWORD, cover, ec, params)
                res = pipeline.extract_decrypt(out["stego"], PASSWORD)
                if res["layers"]["qr"]["ok"]:
                    qr_ok += 1
                if res["layers"]["dekripsi"]["ok"] and res["message"] == msg:
                    dec_ok += 1
                bers.append(metrics.ber(msg, res["message"]))
                if do_t3:
                    te, td = out["timings"], res["timings"]
                    tm["enkripsi_ms"].append(te["enkripsi_ms"])
                    tm["generate_qr_ms"].append(te["generate_qr_ms"])
                    tm["embed_ms"].append(te["embed_ms"])
                    tm["ekstraksi_ms"].append(td.get("ekstraksi_ms", 0.0))
                    tm["decode_qr_ms"].append(td.get("decode_qr_ms", 0.0))
                    tm["dekripsi_ms"].append(td.get("dekripsi_ms", 0.0))
                    tm["total_ms"].append(
                        te["enkripsi_ms"] + te["generate_qr_ms"] + te["embed_ms"]
                        + td.get("ekstraksi_ms", 0.0) + td.get("decode_qr_ms", 0.0)
                        + td.get("dekripsi_ms", 0.0)
                    )
                done += 1
                if progress and (done % 5 == 0 or done == total):
                    progress(done / total, f"T2/T3 Ekstraksi & Waktu ({done}/{total})")
            rec = {
                "citra": name, "panjang_pesan": length, "metode": "LSB", "ulangan": reps,
                "sukses_qr_pct": round(100.0 * qr_ok / reps, 2),
                "sukses_dekripsi_pct": round(100.0 * dec_ok / reps, 2),
                "ber_rata2": round(float(np.mean(bers)), 6),
            }
            t2_recs.append(rec)
            t2_rows.append(list(rec.values()))

    if do_t2:
        _write_csv("t2_extraction.csv",
                   ["citra", "panjang_pesan", "metode", "ulangan",
                    "sukses_qr_pct", "sukses_dekripsi_pct", "ber_rata2"], t2_rows)

    t3_rows, t3_recs = [], []
    if do_t3:
        stages = [
            ("enkripsi_ms", "Derive Key + Enkripsi AES"),
            ("generate_qr_ms", "Generate QR"),
            ("embed_ms", "Penyisipan LSB"),
            ("ekstraksi_ms", "Ekstraksi LSB"),
            ("decode_qr_ms", "Decode QR"),
            ("dekripsi_ms", "Dekripsi AES"),
            ("total_ms", "Total"),
        ]
        for key, label in stages:
            vals = np.array(tm[key], dtype=np.float64)
            rec = {
                "metode": "LSB", "tahap": label, "n": int(vals.size),
                "rata2_ms": round(float(vals.mean()), 3),
                "std_ms": round(float(vals.std(ddof=1) if vals.size > 1 else 0.0), 3),
            }
            t3_recs.append(rec)
            t3_rows.append(list(rec.values()))
        _write_csv("t3_timing.csv", ["metode", "tahap", "n", "rata2_ms", "std_ms"], t3_rows)
    return t2_recs, t3_recs


# ------------------------------------------------- T4: Black-box fungsional --
def run_t4(samples, progress=None) -> list[dict]:
    """T4: Pengujian fungsional black-box (LSB) melalui Flask test client."""
    import app as web
    web.app.config["TESTING"] = True
    client = web.app.test_client()

    sample_name, cover = samples[0]
    buf = io.BytesIO()
    Image.fromarray(cover).save(buf, format="PNG")
    cover_bytes = buf.getvalue()

    def _post_embed(msg, pw, img_bytes, filename="c.png"):
        return client.post(
            "/api/encrypt-embed",
            data={"message": msg, "password": pw, "ec": "M",
                  "cover": (io.BytesIO(img_bytes), filename)},
            content_type="multipart/form-data",
        )

    def _post_extract(stego_bytes, pw):
        return client.post(
            "/api/extract-decrypt",
            data={"password": pw, "stego": (io.BytesIO(stego_bytes), "s.png")},
            content_type="multipart/form-data",
        )

    rows = []

    # 1. Normal LSB
    r = _post_embed("Halo KriptoStego LSB", PASSWORD, cover_bytes, filename=sample_name)
    stego_lsb = base64.b64decode(r.get_json()["images"]["stego"].split(",", 1)[1])
    r2 = _post_extract(stego_lsb, PASSWORD)
    ok = r.status_code == 200 and r2.get_json()["message"] == "Halo KriptoStego LSB"
    rows.append(["Normal LSB", f"Pesan valid + password + {sample_name}", "Pesan pulih 100%",
                 f"HTTP {r.status_code}, pesan cocok={ok}", "LULUS" if ok else "GAGAL"])

    # 2. Password salah
    r2 = _post_extract(stego_lsb, "SalahPassword")
    d = r2.get_json()
    ok = (not d["ok"]) and (d["message"] is None) and (not d["layers"]["dekripsi"]["ok"])
    rows.append(["Password salah", "Stego valid + password salah", "Dekripsi ditolak (tag GCM)",
                 d["layers"]["dekripsi"]["msg"], "LULUS" if ok else "GAGAL"])

    # 3. Pesan kosong
    r = _post_embed("", PASSWORD, cover_bytes)
    ok = r.status_code == 400 and not r.get_json()["ok"]
    rows.append(["Pesan kosong", "Pesan = ''", "Ditolak dengan pesan error",
                 r.get_json().get("error", ""), "LULUS" if ok else "GAGAL"])

    # 4. Pesan terlalu panjang
    r = _post_embed("A" * 3000, PASSWORD, cover_bytes)
    ok = r.status_code == 400 and "maksimal" in r.get_json().get("error", "").lower()
    rows.append(["Pesan terlalu panjang", "Pesan 3000 karakter", "Ditolak + tampilkan batas maksimal",
                 r.get_json().get("error", ""), "LULUS" if ok else "GAGAL"])

    # 5. File bukan gambar
    r = _post_embed("Halo", PASSWORD, b"ini bukan gambar", filename="doc.txt")
    ok = r.status_code == 400 and "bukan gambar" in r.get_json().get("error", "").lower()
    rows.append(["File bukan gambar", "Upload file teks", "Ditolak dengan error format",
                 r.get_json().get("error", ""), "LULUS" if ok else "GAGAL"])

    # 6. Stego bukan hasil sistem
    r = _post_extract(cover_bytes, PASSWORD)
    d = r.get_json()
    ok = (not d["ok"]) and (not d["layers"]["ekstraksi"]["ok"])
    rows.append(["Stego bukan hasil sistem", "Upload citra cover asli", "Ekstraksi header gagal",
                 d["layers"]["ekstraksi"]["msg"], "LULUS" if ok else "GAGAL"])

    # 7. Cover terlalu kecil
    sbuf = io.BytesIO()
    Image.fromarray(np.zeros((16, 16), np.uint8)).save(sbuf, format="PNG")
    r = _post_embed("Halo", PASSWORD, sbuf.getvalue())
    ok = r.status_code == 400 and "kecil" in r.get_json().get("error", "").lower()
    rows.append(["Cover terlalu kecil", "Citra 16x16 piksel", "Ditolak (kapasitas kurang)",
                 r.get_json().get("error", ""), "LULUS" if ok else "GAGAL"])

    _write_csv("t4_blackbox.csv",
               ["skenario", "input", "output_diharapkan", "output_aktual", "hasil"], rows)
    if progress:
        progress(1.0, "T4 Black-box selesai")
    return rows


# ----------------------------------------------------------- Grafik 300 DPI --
def make_figures(samples, t1_recs=None, t3_recs=None, session_embed=None):
    """Bangkitkan 4 grafik LSB (300 DPI, label Bahasa Indonesia)."""
    os.makedirs(FIGURES_DIR, exist_ok=True)
    _setup_plt()

    if session_embed is not None:
        sample_name = session_embed["cover_name"]
        ref = session_embed["cover_ref"]
        stego = session_embed["stego"]
        qr_matrix = session_embed["qr_matrix"]
        qr_version = session_embed["qr_version"]
        psnr_val = session_embed["metrics"]["psnr"]
    else:
        sample_name, cover = samples[0]
        msg = "Contoh pesan rahasia untuk visualisasi citra stego AES-256-GCM + QR Code (LSB)."
        out_lsb = pipeline.encrypt_embed(msg, PASSWORD, cover, EC_DEFAULT, LSB_PARAMS)
        ref, stego = out_lsb["cover_ref"], out_lsb["stego"]
        qr_matrix, qr_version = out_lsb["qr_matrix"], out_lsb["qr_version"]
        psnr_val = out_lsb["metrics"]["psnr"]

    # 1. fig_side_by_side.png : cover | QR | stego LSB | selisih ×80
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.4))
    qr_img = qr_module.render_qr(qr_matrix, 6)
    diff = np.abs(ref.astype(np.int16) - stego.astype(np.int16))
    if diff.ndim == 3:
        diff = diff.max(axis=2)
    diff_vis = np.clip(diff * 80, 0, 255).astype(np.uint8)
    psnr_txt = f"{psnr_val:.2f} dB" if psnr_val is not None else "∞ dB"
    panels = [
        (ref, f"Cover Asli\n({sample_name})"),
        (qr_img, f"QR Code (v{qr_version})"),
        (stego, f"Stego LSB\n(PSNR {psnr_txt})"),
        (diff_vis, "Selisih ×80"),
    ]
    for ax, (im, title) in zip(axes, panels):
        ax.imshow(im, cmap="gray" if im.ndim == 2 else None, vmin=0, vmax=255)
        ax.set_title(title)
        ax.axis("off")
    fig.suptitle("Perbandingan Visual Cover Asli, QR Code, Stego LSB, dan Selisih", fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGURES_DIR, "fig_side_by_side.png"), dpi=300)
    plt.close(fig)

    # 2. fig_histogram.png : histogram cover asli vs stego LSB
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ref_g = embed_lsb.to_gray(ref).ravel()
    stg_g = embed_lsb.to_gray(stego).ravel()
    bins = np.arange(257)
    ax.hist(ref_g, bins=bins, alpha=0.55, label="Cover Asli", color="#2563eb", histtype="stepfilled")
    ax.hist(stg_g, bins=bins, alpha=0.9, label="Stego (LSB)", color="#dc2626",
            histtype="step", linewidth=1.3)
    ax.set_title(f"Perbandingan Histogram Intensitas Cover Asli vs Stego LSB ({sample_name})")
    ax.set_xlabel("Nilai Intensitas Piksel (0–255)")
    ax.set_ylabel("Frekuensi Piksel")
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGURES_DIR, "fig_histogram.png"), dpi=300)
    plt.close(fig)

    # 3. fig_psnr_vs_length.png : PSNR vs panjang pesan (LSB)
    if t1_recs:
        fig, ax = plt.subplots(figsize=(7.5, 4.4))
        citra_list = sorted({r["citra"] for r in t1_recs})
        for cname in citra_list:
            ys = [next(r["psnr_db"] for r in t1_recs
                       if r["citra"] == cname and r["panjang_pesan"] == L) for L in LENGTHS]
            ax.plot(LENGTHS, ys, marker="o", linewidth=2, label=cname)
        ax.set_title("PSNR terhadap Panjang Pesan (Metode LSB)")
        ax.set_xlabel("Panjang Pesan (karakter)")
        ax.set_ylabel("PSNR (dB)")
        ax.set_xticks(LENGTHS)
        ax.grid(alpha=0.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(os.path.join(FIGURES_DIR, "fig_psnr_vs_length.png"), dpi=300)
        plt.close(fig)

    # 4. fig_time_breakdown.png : waktu per tahap (LSB)
    if t3_recs:
        stages = [r["tahap"] for r in t3_recs if r["tahap"] != "Total"]
        means = [next(r["rata2_ms"] for r in t3_recs if r["tahap"] == s) for s in stages]
        stds = [next(r["std_ms"] for r in t3_recs if r["tahap"] == s) for s in stages]
        x = np.arange(len(stages))
        fig, ax = plt.subplots(figsize=(9.0, 4.5))
        ax.bar(x, means, 0.55, yerr=stds, capsize=4, color="#2563eb")
        ax.set_title("Rata-rata Waktu Komputasi per Tahap (Metode LSB)")
        ax.set_xlabel("Tahap Proses")
        ax.set_ylabel("Waktu (ms)")
        ax.set_xticks(x)
        ax.set_xticklabels(stages, rotation=20, ha="right")
        ax.grid(axis="y", alpha=0.3)
        fig.tight_layout()
        fig.savefig(os.path.join(FIGURES_DIR, "fig_time_breakdown.png"), dpi=300)
        plt.close(fig)


# -------------------------------------------------------------- Orkestrator --
def run(tests=None, reps: int = 10, progress=None, custom_samples=None, session_embed=None):
    """Jalankan daftar pengujian (T1, T2, T3, T4) dan hasilkan CSV + grafik."""
    selected = set(tests or ["T1", "T2", "T3", "T4"])
    samples = custom_samples if custom_samples else _load_samples()
    ec = session_embed["ec"] if session_embed else EC_DEFAULT
    lsb_params = session_embed["params"] if session_embed else LSB_PARAMS
    os.makedirs(RESULTS_DIR, exist_ok=True)
    os.makedirs(FIGURES_DIR, exist_ok=True)

    plan = []
    if "T1" in selected:
        plan.append(("T1", 15))
    if "T2" in selected or "T3" in selected:
        plan.append(("T23", 60))
    if "T4" in selected:
        plan.append(("T4", 10))
    plan.append(("FIG", 15))
    total_w = sum(w for _, w in plan)
    acc = 0.0

    def sub_cb(w):
        def _cb(frac, stage):
            if progress:
                progress((acc + frac * w) / total_w, stage)
        return _cb

    t1 = t3 = None
    for key, w in plan:
        if key == "T1":
            t1 = run_t1(samples, sub_cb(w), ec=ec, lsb_params=lsb_params)
        elif key == "T23":
            _, t3 = run_t2_t3(samples, reps=reps, do_t2=("T2" in selected),
                              do_t3=("T3" in selected), progress=sub_cb(w),
                              ec=ec, lsb_params=lsb_params)
        elif key == "T4":
            run_t4(samples, sub_cb(w))
        elif key == "FIG":
            if progress:
                progress(acc / total_w, "Membuat grafik 300 DPI...")
            make_figures(samples, t1_recs=t1, t3_recs=t3, session_embed=session_embed)
        acc += w
    if progress:
        progress(1.0, "Selesai")


def main():
    p = argparse.ArgumentParser(description="Jalankan pengujian KriptoStego LSB (T1, T2, T3, T4).")
    p.add_argument("--reps", type=int, default=10, help="Jumlah pengulangan T2/T3 (default 10)")
    p.add_argument("--tests", type=str, default="T1,T2,T3,T4",
                   help="Daftar pengujian dipisah koma")
    args = p.parse_args()
    tests = [t.strip().upper() for t in args.tests.split(",") if t.strip()]
    t0 = time.perf_counter()

    def _log(frac, stage):
        print(f"[{frac * 100:5.1f}%] {stage}", flush=True)

    run(tests=tests, reps=args.reps, progress=_log)
    print(f"Seluruh pengujian selesai dalam {time.perf_counter() - t0:.1f} detik.")


if __name__ == "__main__":
    main()
