"""
Pembangkit gambar diagram (300 DPI) dan dokumen PDF lengkap KriptoStego (10 halaman A4):
1. Sampul & Ringkasan 3 Lapis (AES-256-GCM + QR Code + LSB)
2. Diagram Arsitektur Sistem
3. Diagram Alur Perancangan & Alur End-to-End 3 Lapis
4. Flowchart Proses Pengirim (LSB)
5. Flowchart Proses Penerima (LSB)
6. Tabel Fitur, Teknologi/Library & Fungsinya (1/2: Modul Core)
7. Tabel Fitur, Teknologi/Library & Fungsinya (2/2: Web, API, Pengujian & Keamanan)
8. Tabel Pengujian (T1, T2, T3, T4), Cara Pengujian & Rumus Perhitungan
9. Alur Sistem Berdasarkan Urutan Kodingan (1/2: Pengirim & Penerima)
10. Alur Sistem Berdasarkan Urutan Kodingan (2/2: Pengujian, Sesi RAM & Peta File)
"""
from __future__ import annotations

import os
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS_DIR = os.path.join(ROOT, "docs")
FIG_DIR = os.path.join(DOCS_DIR, "figures")
PDF_PATH = os.path.join(DOCS_DIR, "Dokumentasi_Lengkap_KriptoStego.pdf")

C_NAVY = "#1e3a5f"
C_BLUE = "#2563eb"
C_BLUE_BG = "#eff6ff"
C_GREEN = "#15803d"
C_GREEN_BG = "#f0fdf4"
C_AMBER = "#b45309"
C_AMBER_BG = "#fffbeb"
C_RED = "#b91c1c"
C_RED_BG = "#fef2f2"
C_PURPLE = "#6d28d9"
C_PURPLE_BG = "#f5f3ff"
C_SLATE = "#334155"
C_MUTED = "#64748b"
C_BORDER = "#cbd5e1"
C_BG_LIGHT = "#f8fafc"

A4_W, A4_H = 8.27, 11.69


def _new_page(page_num: int, total_pages: int, header_title: str = ""):
    fig = plt.figure(figsize=(A4_W, A4_H), dpi=300)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 141.4)
    ax.axis("off")
    if header_title:
        ax.plot([6, 94], [134.5, 134.5], color=C_BORDER, lw=0.8)
        ax.text(6, 136.0, "KriptoStego — Dokumentasi Arsitektur, Pengujian & Alur Kodingan",
                fontsize=8, color=C_MUTED, va="bottom")
        ax.text(94, 136.0, header_title, fontsize=8, color=C_NAVY,
                fontweight="bold", ha="right", va="bottom")
    ax.plot([6, 94], [6.5, 6.5], color=C_BORDER, lw=0.8)
    ax.text(6, 4.2, "Sistem Pengamanan Pesan Berlapis (AES-256-GCM + QR Code + LSB)",
            fontsize=7.5, color=C_MUTED, va="center")
    ax.text(94, 4.2, f"Halaman {page_num} / {total_pages}",
            fontsize=7.5, color=C_SLATE, fontweight="bold", ha="right", va="center")
    return fig, ax


def _box(ax, x, y, w, h, title, subtitle="", fc="#ffffff", ec=C_SLATE,
         title_color="#0f172a", title_size=8.5, sub_size=7.0, lw=1.2, rounding=1.2):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.2,rounding_size={rounding}",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3
    )
    ax.add_patch(patch)
    cx = x + w / 2
    if subtitle:
        ax.text(cx, y + h * 0.64, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color, zorder=4)
        ax.text(cx, y + h * 0.30, subtitle, ha="center", va="center",
                fontsize=sub_size, color=C_SLATE, zorder=4, linespacing=1.25)
    else:
        ax.text(cx, y + h / 2, title, ha="center", va="center",
                fontsize=title_size, fontweight="bold", color=title_color,
                zorder=4, linespacing=1.25)


def _oval(ax, x, y, w, h, text, fc=C_NAVY, ec=C_NAVY, tc="#ffffff", fs=8.5):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.1,rounding_size={h/2}",
        facecolor=fc, edgecolor=ec, linewidth=1.3, zorder=3
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, fontweight="bold", color=tc, zorder=4)


def _parallelogram(ax, x, y, w, h, text, fc=C_BLUE_BG, ec=C_BLUE, fs=7.8, skew=2.2):
    pts = [(x + skew, y + h), (x + w, y + h), (x + w - skew, y), (x, y)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, lw=1.2, zorder=3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, fontweight="bold", color="#0f172a", zorder=4, linespacing=1.25)


def _diamond(ax, cx, cy, w, h, text, fc=C_AMBER_BG, ec=C_AMBER, fs=7.5):
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, lw=1.2, zorder=3))
    ax.text(cx, cy, text, ha="center", va="center", fontsize=fs,
            fontweight="bold", color="#0f172a", zorder=4, linespacing=1.2)


def _arrow(ax, x1, y1, x2, y2, label="", lx=None, ly=None, color=C_SLATE,
           lw=1.2, style="-|>", ls="-", rad=0.0, fs=7.0):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle=style, mutation_scale=11,
        color=color, linewidth=lw, linestyle=ls,
        connectionstyle=f"arc3,rad={rad}", zorder=5
    )
    ax.add_patch(arr)
    if label:
        mx = (x1 + x2) / 2 if lx is None else lx
        my = (y1 + y2) / 2 if ly is None else ly
        ax.text(mx, my, label, ha="center", va="center", fontsize=fs,
                fontweight="bold", color=color, zorder=6,
                bbox=dict(boxstyle="round,pad=0.15", fc="#ffffff", ec="none", alpha=0.88))


def _section_group(ax, x, y, w, h, title, fc=C_BG_LIGHT, ec=C_BORDER, tc=C_NAVY):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.2,rounding_size=1.5",
        facecolor=fc, edgecolor=ec, linewidth=1.1, linestyle="--", zorder=1
    )
    ax.add_patch(patch)
    ax.text(x + 1.8, y + h - 2.3, title, ha="left", va="center",
            fontsize=8.2, fontweight="bold", color=tc, zorder=2)


# ------------------------------------------------ Halaman 1: Sampul --------
def build_cover(pdf: PdfPages, total_pages: int):
    fig, ax = _new_page(1, total_pages)
    banner = FancyBboxPatch((6, 100), 88, 34, boxstyle="round,pad=0.3,rounding_size=2.2",
                            facecolor=C_NAVY, edgecolor=C_NAVY, zorder=2)
    ax.add_patch(banner)
    ax.text(50, 128.0, "DOKUMENTASI LENGKAP SISTEM, PENGUJIAN & ALUR KODINGAN",
            ha="center", va="center", fontsize=9.2, color="#93c5fd", fontweight="bold", zorder=3)
    ax.text(50, 118.5, "KriptoStego",
            ha="center", va="center", fontsize=25, color="#ffffff", fontweight="bold", zorder=3)
    ax.text(50, 108.0,
            "Perancangan Sistem Pengamanan Pesan Berlapis Menggunakan\n"
            "Enkripsi AES dan Penyisipan QR Code (LSB) pada Citra Digital",
            ha="center", va="center", fontsize=11.0, color="#e2e8f0", linespacing=1.4, zorder=3)

    ax.text(6, 94, "Konsep Pengamanan 3 Lapis", fontsize=11.5, fontweight="bold", color=C_NAVY)
    ax.plot([6, 94], [92.2, 92.2], color=C_BLUE, lw=1.4)
    _box(ax, 6, 78, 27, 12, "Lapis 1: Kriptografi",
         "AES-256-GCM + PBKDF2\n(600k iterasi, salt 16B,\nnonce 12B, tag 16B)",
         fc=C_BLUE_BG, ec=C_BLUE, title_color=C_BLUE)
    _box(ax, 36.5, 78, 27, 12, "Lapis 2: QR Code",
         "Payload Base64 → QR\n(segno EC L/M/Q/H,\nmatriks modul biner)",
         fc=C_GREEN_BG, ec=C_GREEN, title_color=C_GREEN)
    _box(ax, 67, 78, 27, 12, "Lapis 3: Steganografi LSB",
         "Penyisipan ke Cover PNG\nHeader KSQR + CRC-16,\nOpsi Permutasi PRNG",
         fc=C_AMBER_BG, ec=C_AMBER, title_color=C_AMBER)
    _arrow(ax, 33.4, 84, 36.1, 84, color=C_NAVY)
    _arrow(ax, 63.9, 84, 66.6, 84, color=C_NAVY)

    ax.text(6, 72.5, "Daftar Isi Dokumen", fontsize=11.5, fontweight="bold", color=C_NAVY)
    ax.plot([6, 94], [70.8, 70.8], color=C_BLUE, lw=1.4)
    toc = [
        ("Hal. 2", "Diagram Arsitektur Sistem (Presentasi, Flask Lokal, Modul Core, Pengujian)"),
        ("Hal. 3", "Diagram Alur Perancangan Sistem & Alur Data End-to-End 3 Lapis"),
        ("Hal. 4", "Flowchart Proses Pengirim (AES-256-GCM → QR Code → Penyisipan LSB)"),
        ("Hal. 5", "Flowchart Proses Penerima (Ekstraksi Blind LSB → Decode QR → Dekripsi AES)"),
        ("Hal. 6", "Daftar Fitur, Teknologi/Library, dan Fungsinya — Bagian 1 (Modul Core)"),
        ("Hal. 7", "Daftar Fitur, Teknologi/Library, dan Fungsinya — Bagian 2 (Web, API & Uji)"),
        ("Hal. 8", "Tabel Pengujian (T1, T2, T3, T4), Cara Pengujian & Rumus Perhitungan"),
        ("Hal. 9", "Alur Eksekusi Sistem Berdasarkan Urutan Kodingan (1/2: Pengirim & Penerima)"),
        ("Hal. 10", "Alur Eksekusi Sistem Berdasarkan Urutan Kodingan (2/2: Pengujian & Peta File)"),
    ]
    y = 67.0
    for pg, desc in toc:
        _box(ax, 6, y - 3.3, 14, 4.1, pg, fc=C_BG_LIGHT, ec=C_BORDER, title_size=7.8, title_color=C_NAVY)
        ax.text(22.2, y - 1.25, desc, fontsize=8.3, color="#0f172a", va="center")
        y -= 5.2

    _section_group(ax, 6, 9.5, 88, 10.5, "Karakteristik Operasional", fc=C_BG_LIGHT, ec=C_BORDER)
    ax.text(8, 15.0, "• 100% lokal di http://127.0.0.1:5000 (tanpa internet/CDN); password & pesan hanya di memori RAM.",
            fontsize=8.0, color=C_SLATE)
    ax.text(8, 11.8, "• Pengujian T1/T2/T3/T4 langsung terhubung ke sesi Enkripsi & Ekstrak Anda; terverifikasi 60 uji pytest.",
            fontsize=8.0, color=C_SLATE)

    pdf.savefig(fig)
    plt.close(fig)


# ------------------------------------ Halaman 2: Arsitektur Sistem ---------
def draw_architecture_ax(ax, y_top=128.0):
    ax.text(50, y_top, "Diagram Arsitektur Sistem KriptoStego",
            ha="center", va="center", fontsize=13.5, fontweight="bold", color=C_NAVY)
    ax.text(50, y_top - 3.8, "Pemisahan lapisan Presentasi (Browser), Aplikasi (Flask Lokal), Modul Core, dan Pengujian",
            ha="center", va="center", fontsize=8.3, color=C_MUTED)

    _section_group(ax, 6, 101, 88, 20, "1. Lapisan Presentasi — Frontend Lokal (HTML5 + CSS3 + Vanilla JS, Tanpa CDN)",
                   fc=C_BLUE_BG, ec=C_BLUE, tc=C_BLUE)
    _box(ax, 8.5, 103.5, 19, 12.5, "Enkripsi &\nSisipkan (/)", "Form pesan, cover,\nmetrik & unduh PNG",
         fc="#ffffff", ec=C_BLUE, title_size=8.0, sub_size=6.8)
    _box(ax, 29.5, 103.5, 19, 12.5, "Ekstrak &\nDekripsi (/ekstrak)", "Upload stego, status\nper lapis & pesan asli",
         fc="#ffffff", ec=C_BLUE, title_size=8.0, sub_size=6.8)
    _box(ax, 50.5, 103.5, 19, 12.5, "Pengujian\n(/pengujian)", "Sesi Enkripsi/Ekstrak,\nT1, T2, T3, T4 & CSV",
         fc="#ffffff", ec=C_BLUE, title_size=8.0, sub_size=6.8)
    _box(ax, 71.5, 103.5, 20, 12.5, "Tentang (/tentang)\n& Tema UI", "Alur 3 lapis,\nDark/Light Mode",
         fc="#ffffff", ec=C_BLUE, title_size=8.0, sub_size=6.8)

    _arrow(ax, 30, 101, 30, 93.5, "HTTP / Multipart FormData", lx=18, ly=97.2, color=C_NAVY, style="<|-|>")
    _arrow(ax, 70, 101, 70, 93.5, "JSON + Data-URL PNG (Base64)", lx=82, ly=97.2, color=C_NAVY, style="<|-|>")

    _section_group(ax, 6, 75, 88, 18.5, "2. Lapisan Aplikasi — Server Flask Lokal (app.py, Bind 127.0.0.1:5000)",
                   fc=C_PURPLE_BG, ec=C_PURPLE, tc=C_PURPLE)
    _box(ax, 8.5, 77.5, 26, 11.2, "POST /api/encrypt-embed", "Validasi gambar (Pillow),\npanggil pipeline & simpan RAM",
         fc="#ffffff", ec=C_PURPLE, title_size=7.8, sub_size=6.8)
    _box(ax, 37, 77.5, 26, 11.2, "POST /api/extract-decrypt", "Panggil pipeline penerima,\nsimpan status lapis ke RAM",
         fc="#ffffff", ec=C_PURPLE, title_size=7.8, sub_size=6.8)
    _box(ax, 65.5, 77.5, 26, 11.2, "API Pengujian & Sesi", "/api/experiments/session\n/run|status|results (RAM)",
         fc="#ffffff", ec=C_PURPLE, title_size=7.8, sub_size=6.8)

    _arrow(ax, 35, 75, 35, 67.5, "Orkestrasi Pipeline", lx=25, ly=71.2, color=C_NAVY)
    _arrow(ax, 78.5, 75, 78.5, 31.5, "Job Eksperimen", lx=86.5, ly=54, color=C_AMBER, ls="--")

    _section_group(ax, 6, 35.5, 66, 32, "3. Lapisan Inti — Modul Kriptografi, QR & Steganografi (core/)",
                   fc=C_GREEN_BG, ec=C_GREEN, tc=C_GREEN)
    _box(ax, 8.5, 56, 61, 7.0, "core/pipeline.py — Orkestrator 3 Lapis (LSB)",
         "check_capacity() · encrypt_embed() · extract_decrypt() · pengukuran waktu (ms)",
         fc="#ffffff", ec=C_GREEN, title_size=8.0, sub_size=6.8)
    _box(ax, 8.5, 45.5, 19, 8.2, "Lapis 1: AES", "core/crypto_aes.py\nPBKDF2 + AES-GCM",
         fc="#ffffff", ec=C_BLUE, title_size=7.6, sub_size=6.6)
    _box(ax, 29.5, 45.5, 19, 8.2, "Lapis 2: QR", "core/qr_module.py\nsegno, OpenCV, pyzbar",
         fc="#ffffff", ec=C_GREEN, title_size=7.6, sub_size=6.6)
    _box(ax, 50.5, 45.5, 19, 8.2, "Lapis 3: LSB", "core/embed_lsb.py\nHeader KSQR + PRNG",
         fc="#ffffff", ec=C_AMBER, title_size=7.6, sub_size=6.6)
    _box(ax, 8.5, 37.2, 29, 6.8, "Metrik Evaluasi Citra", "core/metrics.py\nMSE, PSNR, SSIM, BER",
         fc="#ffffff", ec=C_SLATE, title_size=7.6, sub_size=6.6)
    _box(ax, 40.5, 37.2, 29, 6.8, "Koneksi Sesi RAM", "Perbandingan Cover vs Stego\n& Histogram Real-time",
         fc="#ffffff", ec=C_PURPLE, title_size=7.6, sub_size=6.6)

    _section_group(ax, 6, 11, 88, 20.5, "4. Lapisan Eksperimen & Penyimpanan Hasil (Offline)",
                   fc=C_AMBER_BG, ec=C_AMBER, tc=C_AMBER)
    _box(ax, 8.5, 13.5, 25, 13, "Sumber Citra Uji",
         "Cover & pengaturan dari\nsesi Enkripsi & Sisipkan\nAnda (RAM)",
         fc="#ffffff", ec=C_AMBER, title_size=7.8, sub_size=6.7)
    _box(ax, 36.5, 13.5, 26, 13, "Modul Pengujian LSB",
         "experiments/run_all.py\nT1 Imperceptibility, T2 BER,\nT3 Waktu, T4 Black-box",
         fc="#ffffff", ec=C_AMBER, title_size=7.8, sub_size=6.7)
    _box(ax, 65.5, 13.5, 26, 13, "Keluaran (results/)",
         "4 Tabel CSV (t1,t2,t3,t4)\n4 Grafik 300 DPI\n(matplotlib Agg)",
         fc="#ffffff", ec=C_AMBER, title_size=7.8, sub_size=6.7)

    _arrow(ax, 33.8, 20, 36.2, 20, color=C_AMBER)
    _arrow(ax, 62.8, 20, 65.2, 20, color=C_AMBER)
    _arrow(ax, 49.5, 35.5, 49.5, 26.8, "Panggil Core", lx=42, ly=33.3, color=C_GREEN, style="<|-|>")


def build_architecture(pdf: PdfPages, total_pages: int):
    fig, ax = _new_page(2, total_pages, "Arsitektur Sistem")
    draw_architecture_ax(ax)
    pdf.savefig(fig)
    plt.close(fig)

    fig2 = plt.figure(figsize=(10, 12.2), dpi=300)
    ax2 = fig2.add_axes([0, 0, 1, 1])
    ax2.set_xlim(3, 97)
    ax2.set_ylim(8, 133)
    ax2.axis("off")
    draw_architecture_ax(ax2, y_top=129.5)
    fig2.savefig(os.path.join(FIG_DIR, "diagram_arsitektur_sistem.png"), dpi=300, facecolor="#ffffff")
    plt.close(fig2)


# ------------------------------------ Halaman 3: Alur Perancangan ----------
def draw_design_flow_ax(ax, y_top=128.0):
    ax.text(50, y_top, "Diagram Alur Perancangan Sistem & Alur End-to-End 3 Lapis",
            ha="center", va="center", fontsize=13.2, fontweight="bold", color=C_NAVY)
    ax.text(50, y_top - 3.8, "Tahapan rekayasa penelitian (atas) dan aliran transformasi data end-to-end (bawah)",
            ha="center", va="center", fontsize=8.3, color=C_MUTED)

    _section_group(ax, 6, 77, 88, 44, "A. Alur Tahapan Perancangan & Pengujian Penelitian",
                   fc=C_BG_LIGHT, ec=C_BORDER, tc=C_NAVY)
    steps_row1 = [
        ("1. Analisis &\nDesain 3 Lapis", "Format payload AES,\nkapasitas QR, header\nKSQR & penyisipan LSB", C_BLUE_BG, C_BLUE),
        ("2. Implementasi\nModul Core", "crypto_aes, qr_module,\nembed_lsb, metrics,\npipeline", C_GREEN_BG, C_GREEN),
        ("3. Verifikasi\nUnit Test", "60 pengujian pytest:\nroundtrip 100%,\ntag GCM, tanpa CDN", C_PURPLE_BG, C_PURPLE),
    ]
    xs = [9, 37.5, 66]
    for (t, s, fc, ec), x in zip(steps_row1, xs):
        _box(ax, x, 102, 25, 14, t, s, fc=fc, ec=ec, title_size=8.0, sub_size=6.7)
    _arrow(ax, 34.3, 109, 37.2, 109, color=C_NAVY)
    _arrow(ax, 62.8, 109, 65.7, 109, color=C_NAVY)

    steps_row2 = [
        ("6. Dokumentasi\n& Laporan", "4 tabel CSV, 4 grafik\n300 DPI, diagram\nMermaid & PDF", C_BLUE_BG, C_BLUE),
        ("5. Eksperimen\nT1, T2, T3, T4", "Imperceptibility, BER,\nwaktu komputasi &\nblack-box fungsional", C_RED_BG, C_RED),
        ("4. Integrasi Web\nLokal & Sesi", "Flask 127.0.0.1,\n4 halaman UI (ID),\nsesi RAM → Pengujian", C_AMBER_BG, C_AMBER),
    ]
    for (t, s, fc, ec), x in zip(steps_row2, xs):
        _box(ax, x, 80, 25, 14, t, s, fc=fc, ec=ec, title_size=8.0, sub_size=6.7)
    _arrow(ax, 78.5, 101.8, 78.5, 94.3, color=C_NAVY)
    _arrow(ax, 65.7, 87, 62.8, 87, color=C_NAVY)
    _arrow(ax, 37.2, 87, 34.3, 87, color=C_NAVY)

    _section_group(ax, 6, 11, 88, 61.5, "B. Alur Data End-to-End Sistem Pengamanan 3 Lapis (Pengirim → Penerima)",
                   fc="#ffffff", ec=C_BLUE, tc=C_NAVY)
    ax.text(8.5, 66.5, "SISI PENGIRIM (Enkripsi & Penyisipan)", fontsize=8.3,
            fontweight="bold", color=C_BLUE)
    _box(ax, 8.5, 51, 16, 13, "Input", "Pesan +\nPassword +\nCover", fc=C_BG_LIGHT, ec=C_SLATE, title_size=7.8, sub_size=6.7)
    _box(ax, 27, 51, 19, 13, "Lapis 1: AES", "PBKDF2 600k\nAES-256-GCM\n→ Base64", fc=C_BLUE_BG, ec=C_BLUE, title_size=7.8, sub_size=6.7)
    _box(ax, 48.5, 51, 18.5, 13, "Lapis 2: QR", "segno (EC M)\nMatriks Biner\n(4v+17)² bit", fc=C_GREEN_BG, ec=C_GREEN, title_size=7.8, sub_size=6.7)
    _box(ax, 69.5, 51, 22, 13, "Lapis 3: LSB", "Header KSQR + CRC\nSisipkan ke LSB Piksel\n→ Stego PNG", fc=C_AMBER_BG, ec=C_AMBER, title_size=7.8, sub_size=6.7)
    _arrow(ax, 24.8, 57.5, 26.8, 57.5, color=C_BLUE)
    _arrow(ax, 46.3, 57.5, 48.3, 57.5, color=C_GREEN)
    _arrow(ax, 67.3, 57.5, 69.3, 57.5, color=C_AMBER)

    _box(ax, 24, 38.5, 52, 7.5, "Kanal Transmisi / Penyimpanan (Citra Stego PNG Lossless)",
         "Disimpan tanpa kompresi lossy (PNG) agar bit LSB tetap utuh 100%",
         fc=C_RED_BG, ec=C_RED, title_size=7.6, sub_size=6.6, title_color=C_RED)
    _arrow(ax, 80.5, 50.8, 76.2, 42.3, color=C_SLATE, ls="--")
    _arrow(ax, 24.0, 42.3, 16.5, 31.4, color=C_SLATE, ls="--")

    ax.text(27.0, 33.2, "SISI PENERIMA (Ekstraksi & Dekripsi)", fontsize=8.3,
            fontweight="bold", color=C_GREEN)
    _box(ax, 8.5, 16, 16, 15, "Input", "Citra Stego\n+\nPassword", fc=C_BG_LIGHT, ec=C_SLATE, title_size=7.8, sub_size=6.7)
    _box(ax, 27, 16, 19, 15, "Ekstrak Lapis 3", "Baca Header\nKSQR + Bit QR\n(Blind)", fc=C_AMBER_BG, ec=C_AMBER, title_size=7.8, sub_size=6.7)
    _box(ax, 48.5, 16, 18.5, 15, "Decode Lapis 2", "OpenCV / pyzbar\nQR → Base64\n→ Biner", fc=C_GREEN_BG, ec=C_GREEN, title_size=7.8, sub_size=6.7)
    _box(ax, 69.5, 16, 22, 15, "Dekripsi Lapis 1", "PBKDF2 600k\nVerifikasi Tag GCM\n→ Pesan Asli", fc=C_BLUE_BG, ec=C_BLUE, title_size=7.8, sub_size=6.7)
    _arrow(ax, 24.8, 23.5, 26.8, 23.5, color=C_AMBER)
    _arrow(ax, 46.3, 23.5, 48.3, 23.5, color=C_GREEN)
    _arrow(ax, 67.3, 23.5, 69.3, 23.5, color=C_BLUE)


def build_design_flow(pdf: PdfPages, total_pages: int):
    fig, ax = _new_page(3, total_pages, "Alur Perancangan & End-to-End")
    draw_design_flow_ax(ax)
    pdf.savefig(fig)
    plt.close(fig)

    fig2 = plt.figure(figsize=(10, 12.2), dpi=300)
    ax2 = fig2.add_axes([0, 0, 1, 1])
    ax2.set_xlim(3, 97)
    ax2.set_ylim(8, 133)
    ax2.axis("off")
    draw_design_flow_ax(ax2, y_top=129.5)
    fig2.savefig(os.path.join(FIG_DIR, "diagram_alur_perancangan.png"), dpi=300, facecolor="#ffffff")
    plt.close(fig2)


# ------------------------------------ Halaman 4: Flowchart Pengirim --------
def draw_fc_sender_ax(ax, y_top=128.5):
    ax.text(50, y_top, "Flowchart Proses Pengirim (Enkripsi & Penyisipan LSB)",
            ha="center", va="center", fontsize=13.5, fontweight="bold", color=C_NAVY)
    ax.text(50, y_top - 3.6, "Alur lengkap dari input pesan & citra cover hingga keluaran citra stego PNG",
            ha="center", va="center", fontsize=8.3, color=C_MUTED)

    _oval(ax, 38, 117.5, 24, 5.2, "MULAI")
    _arrow(ax, 50, 117.4, 50, 113.8)

    _parallelogram(ax, 20, 105.5, 60, 8.0,
                   "Input: Pesan, Password, Citra Cover,\nLevel EC (L/M/Q/H), Mode & Skala LSB, Opsi Acak")
    _arrow(ax, 50, 105.4, 50, 101.8)

    _diamond(ax, 50, 95.5, 34, 12.0, "Validasi Input &\nKapasitas QR / Cover\nMemenuhi?")
    _box(ax, 72.5, 91.5, 22, 8.0, "Tolak Proses", "Tampilkan error &\nbatas maks. karakter",
         fc=C_RED_BG, ec=C_RED, title_color=C_RED, title_size=7.8, sub_size=6.6)
    _arrow(ax, 67.2, 95.5, 72.3, 95.5, "Tidak", lx=69.7, ly=97.6, color=C_RED)
    ax.plot([83.5, 83.5, 62.5], [91.3, 14.1, 14.1], color=C_RED, lw=1.1, ls="--", zorder=2)
    _arrow(ax, 64.0, 14.1, 62.2, 14.1, color=C_RED)

    _arrow(ax, 50, 89.3, 50, 84.8, "Ya", lx=52.5, ly=87.2, color=C_GREEN)

    _box(ax, 21, 76.8, 58, 7.8, "Lapis 1: Enkripsi AES-256-GCM",
         "Salt 16B & Nonce 12B acak → PBKDF2-HMAC-SHA256 (600.000 iterasi)\n"
         "Susun [ver|salt|nonce|tag|ciphertext] → Encode Base64",
         fc=C_BLUE_BG, ec=C_BLUE, title_size=8.0, sub_size=6.7)
    _arrow(ax, 50, 76.6, 50, 71.2)

    _box(ax, 21, 63.5, 58, 7.5, "Lapis 2: Generate QR Code (segno)",
         "Pilih versi QR otomatis (v1–v40) sesuai EC → Ekstrak matriks modul biner (0/1)",
         fc=C_GREEN_BG, ec=C_GREEN, title_size=8.0, sub_size=6.7)
    _arrow(ax, 50, 63.3, 50, 58.0)

    _box(ax, 21, 44.5, 58, 13.2, "Lapis 3: Penyisipan LSB (Least Significant Bit)",
         "• Susun header KSQR (104 bit + CRC-16) untuk ekstraksi blind\n"
         "• Sisipkan bit ke LSB piksel (mode gray / R / G / B / RGB)\n"
         "• Opsi skala repetisi & permutasi posisi acak PRNG (seed dari password)",
         fc=C_AMBER_BG, ec=C_AMBER, title_size=8.0, sub_size=6.8)
    _arrow(ax, 50, 44.3, 50, 36.4)

    _box(ax, 21, 29.0, 58, 7.2, "Evaluasi Kualitas & Simpan Sesi RAM",
         "Hitung MSE, PSNR (dB), SSIM, selisih ×80, histogram & waktu (ms) → hubungkan ke Pengujian",
         fc=C_PURPLE_BG, ec=C_PURPLE, title_size=8.0, sub_size=6.6)
    _arrow(ax, 50, 28.8, 50, 25.4)

    _parallelogram(ax, 20, 19.2, 60, 6.0,
                   "Output: Pratinjau Cover/QR/Stego, Panel Metrik,\nUnduh Stego PNG & QR PNG (+ peringatan JPEG)")
    _arrow(ax, 50, 19.0, 50, 16.9)

    _oval(ax, 38, 11.5, 24, 5.2, "SELESAI")


def build_fc_sender(pdf: PdfPages, total_pages: int):
    fig, ax = _new_page(4, total_pages, "Flowchart Pengirim")
    draw_fc_sender_ax(ax)
    pdf.savefig(fig)
    plt.close(fig)

    fig2 = plt.figure(figsize=(10, 12.2), dpi=300)
    ax2 = fig2.add_axes([0, 0, 1, 1])
    ax2.set_xlim(3, 97)
    ax2.set_ylim(8, 133)
    ax2.axis("off")
    draw_fc_sender_ax(ax2, y_top=129.5)
    fig2.savefig(os.path.join(FIG_DIR, "flowchart_pengirim.png"), dpi=300, facecolor="#ffffff")
    plt.close(fig2)


# ------------------------------------ Halaman 5: Flowchart Penerima --------
def draw_fc_receiver_ax(ax, y_top=128.5):
    ax.text(50, y_top, "Flowchart Proses Penerima (Ekstraksi Blind LSB & Dekripsi)",
            ha="center", va="center", fontsize=13.2, fontweight="bold", color=C_NAVY)
    ax.text(50, y_top - 3.6, "Alur ekstraksi blind per lapis dengan pelaporan kegagalan spesifik di setiap tahap",
            ha="center", va="center", fontsize=8.3, color=C_MUTED)

    _oval(ax, 35, 117.5, 24, 5.2, "MULAI")
    _arrow(ax, 47, 117.4, 47, 113.8)

    _parallelogram(ax, 18, 106.2, 58, 7.2, "Input: Citra Stego (PNG) & Password")
    _arrow(ax, 47, 106.0, 47, 102.5)

    _box(ax, 18, 95.0, 58, 7.2, "Lapis 3: Ekstraksi Blind Header & Bit QR (LSB)",
         "Baca header KSQR (104 bit + CRC-16) di LSB, lalu ekstrak bit payload (+ PRNG jika acak)",
         fc=C_AMBER_BG, ec=C_AMBER, title_size=7.9, sub_size=6.6)
    _arrow(ax, 47, 94.8, 47, 91.4)

    _diamond(ax, 47, 85.8, 30, 10.8, "Header KSQR &\nCRC-16 Valid?")
    _box(ax, 70.5, 81.8, 24, 8.0, "Gagal Lapis 3", "Bukan citra stego /\nbit LSB rusak",
         fc=C_RED_BG, ec=C_RED, title_color=C_RED, title_size=7.8, sub_size=6.5)
    _arrow(ax, 62.2, 85.8, 70.3, 85.8, "Tidak", lx=66.2, ly=87.8, color=C_RED)

    _arrow(ax, 47, 80.2, 47, 76.2, "Ya", lx=49.3, ly=78.3, color=C_GREEN)

    _box(ax, 18, 69.0, 58, 7.0, "Lapis 2: Rekonstruksi & Decode QR Code",
         "Majority vote (jika skala > 1) → Render quiet zone → OpenCV / fallback pyzbar",
         fc=C_GREEN_BG, ec=C_GREEN, title_size=7.9, sub_size=6.6)
    _arrow(ax, 47, 68.8, 47, 65.4)

    _diamond(ax, 47, 59.8, 30, 10.8, "QR Code\nTerbaca?")
    _box(ax, 70.5, 55.8, 24, 8.0, "Gagal Lapis 2", "Bit QR rusak /\ncitra dimodifikasi",
         fc=C_RED_BG, ec=C_RED, title_color=C_RED, title_size=7.8, sub_size=6.5)
    _arrow(ax, 62.2, 59.8, 70.3, 59.8, "Tidak", lx=66.2, ly=61.8, color=C_RED)

    _arrow(ax, 47, 54.2, 47, 50.2, "Ya", lx=49.3, ly=52.3, color=C_GREEN)

    _box(ax, 18, 42.5, 58, 7.5, "Lapis 1: Base64 Decode & Dekripsi AES-256-GCM",
         "Pisahkan [ver|salt|nonce|tag|ciphertext] → PBKDF2-HMAC-SHA256 (600.000)\n"
         "Verifikasi Tag Autentikasi GCM (16 byte)",
         fc=C_BLUE_BG, ec=C_BLUE, title_size=7.9, sub_size=6.6)
    _arrow(ax, 47, 42.3, 47, 38.9)

    _diamond(ax, 47, 33.3, 30, 10.8, "Tag GCM\nCocok?")
    _box(ax, 70.5, 29.3, 24, 8.0, "Gagal Lapis 1", "Password salah atau\nciphertext dimodifikasi",
         fc=C_RED_BG, ec=C_RED, title_color=C_RED, title_size=7.8, sub_size=6.5)
    _arrow(ax, 62.2, 33.3, 70.3, 33.3, "Tidak", lx=66.2, ly=35.3, color=C_RED)

    ax.plot([94.8, 96.2, 96.2, 59.5], [85.8, 85.8, 13.8, 13.8], color=C_RED, lw=1.0, ls="--", zorder=2)
    ax.plot([94.8, 96.2], [59.8, 59.8], color=C_RED, lw=1.0, ls="--", zorder=2)
    ax.plot([94.8, 96.2], [33.3, 33.3], color=C_RED, lw=1.0, ls="--", zorder=2)
    _arrow(ax, 61.5, 13.8, 59.3, 13.8, color=C_RED)

    _arrow(ax, 47, 27.7, 47, 24.4, "Ya", lx=49.3, ly=26.1, color=C_GREEN)

    _parallelogram(ax, 18, 18.6, 58, 5.6,
                   "Output: Pesan Asli, QR Hasil Ekstraksi,\nStatus OK Seluruh Lapis & Simpan Status ke RAM")
    _arrow(ax, 47, 18.4, 47, 16.5)

    _oval(ax, 35, 11.2, 24, 5.2, "SELESAI")


def build_fc_receiver(pdf: PdfPages, total_pages: int):
    fig, ax = _new_page(5, total_pages, "Flowchart Penerima")
    draw_fc_receiver_ax(ax)
    pdf.savefig(fig)
    plt.close(fig)

    fig2 = plt.figure(figsize=(10, 12.2), dpi=300)
    ax2 = fig2.add_axes([0, 0, 1, 1])
    ax2.set_xlim(3, 97.5)
    ax2.set_ylim(8, 133)
    ax2.axis("off")
    draw_fc_receiver_ax(ax2, y_top=129.5)
    fig2.savefig(os.path.join(FIG_DIR, "flowchart_penerima.png"), dpi=300, facecolor="#ffffff")
    plt.close(fig2)


# ----------------------------- Halaman 6 & 7: Tabel Fitur & Library --------
def _draw_table(ax, y_start: float, col_x: list[float], headers: list[str],
                rows: list[list[str]], wrap_widths: list[int],
                col_colors: list[str] | None = None, line_h: float = 2.15) -> float:
    y = y_start
    h_head = 5.0
    w_tot = col_x[-1] - col_x[0]
    ax.add_patch(FancyBboxPatch((col_x[0], y - h_head), w_tot, h_head,
                                boxstyle="round,pad=0.05,rounding_size=0.4",
                                facecolor=C_NAVY, edgecolor=C_NAVY, zorder=2))
    for i, hd in enumerate(headers):
        ax.text(col_x[i] + 1.0, y - h_head / 2, hd, color="#ffffff",
                fontsize=8.0, fontweight="bold", va="center", zorder=3)
    y -= h_head + 0.5

    for idx, r in enumerate(rows):
        wrapped = [textwrap.wrap(str(cell), wrap_widths[i]) or [""] for i, cell in enumerate(r)]
        n_lines = max(len(w) for w in wrapped)
        row_h = max(6.0, n_lines * line_h + 2.0)
        bg = "#ffffff" if idx % 2 == 0 else C_BG_LIGHT
        ax.add_patch(FancyBboxPatch((col_x[0], y - row_h), w_tot, row_h,
                                    boxstyle="square,pad=0",
                                    facecolor=bg, edgecolor=C_BORDER, lw=0.6, zorder=2))
        for cx in col_x[1:-1]:
            ax.plot([cx, cx], [y, y - row_h], color=C_BORDER, lw=0.6, zorder=3)
        for i, lines in enumerate(wrapped):
            color = (col_colors[i] if col_colors else "#0f172a")
            fw = "bold" if i == 0 else "normal"
            ax.text(col_x[i] + 1.0, y - 1.35, "\n".join(lines), fontsize=7.3,
                    fontweight=fw, color=color, va="top", linespacing=1.32, zorder=4)
        y -= row_h
    return y


def build_feature_pages(pdf: PdfPages, total_pages: int):
    rows_part1 = [
        ["Lapis 1: Enkripsi & Dekripsi AES (core/crypto_aes.py)",
         "pycryptodome (AES-256-GCM), hashlib.pbkdf2_hmac, secrets, base64",
         "Menurunkan kunci 256-bit dari password (600.000 iterasi, salt acak 16B), mengenkripsi pesan dengan nonce 12B & tag autentikasi 16B, lalu mengemas ke Base64. Verifikasi tag GCM menjamin password salah atau data rusak selalu ditolak."],
        ["Lapis 2: QR Code & Kapasitas (core/qr_module.py)",
         "segno, opencv-python-headless (QRCodeDetector), pyzbar, NumPy",
         "Mengubah payload Base64 menjadi matriks biner QR (EC L/M/Q/H, versi otomatis 1–40). Menghitung kapasitas maksimal karakter sesuai ukuran citra & menolak pesan berlebih. Decode memakai OpenCV dengan fallback pyzbar."],
        ["Lapis 3: Steganografi LSB (core/embed_lsb.py)",
         "NumPy (bitwise & PRNG PCG64), struct, binascii (CRC-16), hashlib",
         "Menyisipkan bit matriks QR ke bit terendah (LSB) piksel cover (mode gray, R, G, B, atau RGB). Menanam header 13 byte (magic KSQR + CRC-16) agar ekstraksi blind. Mendukung skala repetisi (majority vote) dan posisi piksel acak ber-seed password."],
        ["Metrik Evaluasi Citra (core/metrics.py)",
         "scikit-image (structural_similarity), NumPy, math",
         "Menghitung imperceptibility (MSE, PSNR dalam dB, SSIM grayscale/RGB) antara cover asli dan stego, serta Bit Error Rate (BER) untuk menilai akurasi pemulihan pesan."],
        ["Orkestrasi Pipeline 3 Lapis (core/pipeline.py)",
         "Modul core internal, time.perf_counter",
         "Menyatukan Lapis 1–2–3 untuk alur pengirim (encrypt_embed) dan penerima (extract_decrypt), melakukan validasi kapasitas di awal, mencatat durasi tiap tahap (ms), dan mengembalikan status rinci per lapis."],
    ]
    rows_part2 = [
        ["Halaman Enkripsi & Sisipkan (/ & POST /api/encrypt-embed)",
         "Flask, Pillow, HTML5, CSS3, Vanilla JS (FormData & Fetch API)",
         "Antarmuka pengirim LSB: input pesan (hitung byte UTF-8), password, upload cover, level EC, dan parameter lanjutan LSB. Menampilkan pratinjau Cover, QR, Stego, Selisih x80, metrik, grafik waktu, peringatan JPEG, unduh PNG, dan menyimpan ringkasan sesi ke RAM."],
        ["Halaman Ekstrak & Dekripsi (/ekstrak & POST /api/extract-decrypt)",
         "Flask, HTML5, CSS3, Vanilla JS",
         "Antarmuka penerima LSB: upload citra stego PNG & password. Menampilkan status tiap lapis (Lapis 3 -> 2 -> 1), pesan error spesifik di lapis gagal, QR hasil ekstraksi, tombol salin pesan, serta memperbarui status ekstraksi di RAM."],
        ["Halaman Pengujian & Sesi Langsung (/pengujian & /api/experiments/*)",
         "Flask, threading, matplotlib (histogram sesi), Vanilla JS",
         "Terhubung langsung ke sesi Enkripsi & Ekstrak terakhir di RAM: menampilkan perbandingan Cover Asli vs Stego LSB, Selisih x80, Histogram, metrik, dan status ekstraksi. Menjalankan pengujian T1, T2, T3, T4 memakai citra cover dari inputan Anda."],
        ["Halaman Tentang & Tema UI (/tentang, base.html, style.css)",
         "HTML5, CSS3 (Custom Properties), Vanilla JS (localStorage)",
         "Menyajikan penjelasan alur 3 lapis dan diagram visual tanpa library eksternal. Mendukung mode terang/gelap dan tata letak responsif desktop/seluler."],
        ["Modul Pengujian T1, T2, T3, T4 (experiments/run_all.py)",
         "matplotlib (Agg, 300 DPI), csv, argparse, NumPy",
         "Menjalankan 4 parameter evaluasi LSB secara otomatis memakai citra cover dari sesi Anda: menghasilkan 4 file CSV (t1, t2, t3, t4) dan 4 grafik 300 DPI berlabel Bahasa Indonesia."],
        ["Keamanan Lokal & Unit Test (app.py, tests/*.py)",
         "Flask (host 127.0.0.1), pytest (60 test cases)",
         "Server hanya bind ke localhost, tanpa URL/CDN eksternal, password & pesan tidak pernah disimpan ke disk/log. Seluruh modul core, API, koneksi sesi, dan aturan tanpa CDN terverifikasi 60 uji pytest."],
    ]

    fig, ax = _new_page(6, total_pages, "Daftar Fitur (1/2)")
    ax.text(6, 129.0, "Daftar Fitur Sistem, Teknologi & Fungsinya (1/2 — Modul Core)",
            fontsize=12.5, fontweight="bold", color=C_NAVY)
    ax.text(6, 125.6, "Rincian modul inti: Kriptografi AES-256-GCM, QR Code, Steganografi LSB, Metrik, dan Pipeline",
            fontsize=8.2, color=C_MUTED)
    _draw_table(ax, 122.0, [6, 29, 53, 94], ["Fitur / Modul", "Teknologi / Library", "Fungsi & Cara Kerja"],
                rows_part1, [23, 24, 48], [C_NAVY, C_BLUE, "#0f172a"], line_h=2.3)
    pdf.savefig(fig)
    plt.close(fig)

    fig, ax = _new_page(7, total_pages, "Daftar Fitur (2/2)")
    ax.text(6, 129.0, "Daftar Fitur Sistem, Teknologi & Fungsinya (2/2 — Web, API & Uji)",
            fontsize=12.5, fontweight="bold", color=C_NAVY)
    ax.text(6, 125.6, "Rincian antarmuka lokal, REST API, koneksi sesi RAM, modul pengujian T1/T2/T3/T4, dan keamanan",
            fontsize=8.2, color=C_MUTED)
    _draw_table(ax, 122.0, [6, 29, 53, 94], ["Fitur / Modul", "Teknologi / Library", "Fungsi & Cara Kerja"],
                rows_part2, [23, 24, 48], [C_NAVY, C_BLUE, "#0f172a"], line_h=2.2)
    pdf.savefig(fig)
    plt.close(fig)


# ----------------- Halaman 8: Tabel Pengujian, Metode & Rumus Perhitungan ---
def build_testing_page(pdf: PdfPages, total_pages: int):
    fig, ax = _new_page(8, total_pages, "Tabel Pengujian & Rumus")
    ax.text(6, 129.2, "Tabel Pengujian Sistem (T1, T2, T3, T4) & Rumus Perhitungan",
            fontsize=12.5, fontweight="bold", color=C_NAVY)
    ax.text(6, 125.8, "Seluruh pengujian di /pengujian dijalankan menggunakan citra cover & pengaturan LSB dari sesi Enkripsi Anda",
            fontsize=8.1, color=C_MUTED)

    test_rows = [
        ["T1 — Imperceptibility\n(t1_imperceptibility.csv)",
         "Citra cover dari sesi Enkripsi Anda disisipi pesan sepanjang 20, 50, 100, 200, dan 400 karakter memakai LSB, lalu piksel cover asli dibandingkan dengan piksel stego.",
         "MSE, PSNR (dB), SSIM, versi QR, panjang Base64 + grafik fig_psnr_vs_length.png, fig_side_by_side.png, fig_histogram.png."],
        ["T2 — Keberhasilan Ekstraksi & BER\n(t2_extraction.csv)",
         "Setiap panjang pesan (20..400 karakter) diulang R kali (default 10x) dengan pesan acak berbeda. Dihitung persentase QR terbaca, dekripsi valid, dan BER pesan.",
         "Persentase sukses QR (%), sukses dekripsi (%), dan rata-rata BER (target: 100% sukses, BER = 0,0)."],
        ["T3 — Waktu Komputasi\n(t3_timing.csv)",
         "Mengukur durasi tiap tahap dengan timer resolusi tinggi time.perf_counter() dalam milidetik sepanjang seluruh pengulangan T2 (6 tahap + total).",
         "Rata-rata (ms) dan simpangan baku sampel (std_ms) per tahap + grafik fig_time_breakdown.png."],
        ["T4 — Black-Box Fungsional\n(t4_blackbox.csv)",
         "Menjalankan 7 skenario otomatis via Flask test_client(): Normal LSB, Password salah, Pesan kosong, Pesan terlalu panjang, File bukan gambar, Stego palsu, Cover 16x16.",
         "Tabel perbandingan output diharapkan vs aktual serta status LULUS / GAGAL untuk setiap skenario."],
    ]
    y = _draw_table(
        ax, 123.0, [6, 28, 63, 94],
        ["Pengujian & File CSV", "Cara Pengujian Dilakukan", "Metrik & Keluaran"],
        test_rows, [22, 40, 36], [C_NAVY, "#0f172a", C_SLATE], line_h=1.85
    )

    # Bagian Rumus Perhitungan (dirender tajam dengan mathtext matplotlib)
    y -= 2.8
    ax.text(6, y, "Rumus & Cara Perhitungan Metrik Evaluasi", fontsize=10.6,
            fontweight="bold", color=C_NAVY)
    ax.plot([6, 94], [y - 1.3, y - 1.3], color=C_BLUE, lw=1.2)
    y -= 3.2

    formulas = [
        ("1. Mean Squared Error (MSE) — core/metrics.py::mse()",
         r"$\mathrm{MSE} = \frac{1}{M \cdot N} \sum_{i=1}^{M} \sum_{j=1}^{N} (I(i,j) - K(i,j))^2$",
         "I = intensitas piksel cover asli, K = intensitas piksel stego (uint8 -> float64). Nilai makin kecil berarti perubahan piksel makin minimal.",
         C_BLUE_BG, C_BLUE),
        ("2. Peak Signal-to-Noise Ratio (PSNR) — core/metrics.py::psnr()",
         r"$\mathrm{PSNR} = 10 \cdot \log_{10}\!\left(\frac{255^2}{\mathrm{MSE}}\right)\ \mathrm{dB}$",
         "Semakin tinggi PSNR (> 40 dB), kualitas visual citra stego semakin identik dengan cover asli (jika MSE = 0 maka PSNR = tak hingga).",
         C_GREEN_BG, C_GREEN),
        ("3. Structural Similarity Index (SSIM) — core/metrics.py::ssim()",
         r"$\mathrm{SSIM}(x,y) = \frac{(2\mu_x\mu_y + C_1)(2\sigma_{xy} + C_2)}{(\mu_x^2 + \mu_y^2 + C_1)(\sigma_x^2 + \sigma_y^2 + C_2)}$",
         "Dihitung via skimage.metrics.structural_similarity(data_range=255). Rentang 0..1; nilai mendekati 1,0 menunjukkan struktur citra terjaga.",
         C_AMBER_BG, C_AMBER),
        ("4. Bit Error Rate (BER) & Statistik Waktu (T2 & T3)",
         r"$\mathrm{BER} = \frac{\sum (b_{\mathrm{asli}} \oplus b_{\mathrm{pulih}})}{L_{\mathrm{bit}}}, \quad \bar{t} = \frac{1}{n}\sum_{i=1}^{n} t_i, \quad s = \sqrt{\frac{1}{n-1}\sum_{i=1}^{n}(t_i - \bar{t})^2}$",
         "BER membandingkan bit UTF-8 pesan asli vs pesan pulih (0 = sempurna). Waktu t diukur via time.perf_counter() * 1000 (milidetik).",
         C_PURPLE_BG, C_PURPLE),
    ]
    for title, eq, desc, fc, ec in formulas:
        bh = 12.2
        ax.add_patch(FancyBboxPatch((6, y - bh), 88, bh,
                                    boxstyle="round,pad=0.15,rounding_size=1.0",
                                    facecolor=fc, edgecolor=ec, lw=0.9, zorder=2))
        ax.text(8, y - 2.0, title, fontsize=7.8, fontweight="bold", color=ec, va="center", zorder=3)
        ax.text(50, y - 6.0, eq, fontsize=9.2, ha="center", va="center", color="#0f172a", zorder=3)
        ax.text(8, y - 10.1, desc, fontsize=6.9, color=C_SLATE, va="center", zorder=3)
        y -= bh + 1.4

    pdf.savefig(fig)
    plt.close(fig)


# ----------- Halaman 9 & 10: Alur Berdasarkan Urutan Kodingan --------------
def _draw_code_steps(ax, y_start: float, section_title: str, accent: str, bg: str,
                     steps: list[tuple[str, str, str]]) -> float:
    y = y_start
    ax.text(6, y, section_title, fontsize=10.2, fontweight="bold", color=accent)
    ax.plot([6, 94], [y - 1.3, y - 1.3], color=accent, lw=1.1)
    y -= 3.2
    for idx, (loc, func, desc) in enumerate(steps, start=1):
        lines = textwrap.wrap(desc, 68)
        bh = max(6.8, len(lines) * 2.1 + 3.4)
        ax.add_patch(FancyBboxPatch((6, y - bh), 88, bh,
                                    boxstyle="round,pad=0.1,rounding_size=0.8",
                                    facecolor=bg if idx % 2 == 1 else "#ffffff",
                                    edgecolor=C_BORDER, lw=0.7, zorder=2))
        # Nomor langkah
        ax.add_patch(FancyBboxPatch((7.2, y - bh / 2 - 1.8), 4.2, 3.6,
                                    boxstyle="round,pad=0.05,rounding_size=0.8",
                                    facecolor=accent, edgecolor=accent, zorder=3))
        ax.text(9.3, y - bh / 2, str(idx), ha="center", va="center",
                fontsize=7.8, fontweight="bold", color="#ffffff", zorder=4)
        ax.text(13.2, y - 1.9, f"{loc}  →  {func}", fontsize=7.6,
                fontweight="bold", color=C_NAVY, va="center", zorder=4)
        ax.text(13.2, y - 4.0, "\n".join(lines), fontsize=7.2,
                color=C_SLATE, va="top", linespacing=1.28, zorder=4)
        if idx < len(steps):
            _arrow(ax, 9.3, y - bh - 0.1, 9.3, y - bh - 1.5, color=accent, lw=1.0)
        y -= bh + 1.6
    return y


def build_code_flow_pages(pdf: PdfPages, total_pages: int):
    # Halaman 9: Urutan Kodingan Pengirim & Penerima
    fig, ax = _new_page(9, total_pages, "Urutan Kodingan (1/2)")
    ax.text(6, 129.5, "Alur Eksekusi Sistem Berdasarkan Urutan Kodingan (1/2)",
            fontsize=12.5, fontweight="bold", color=C_NAVY)
    ax.text(6, 126.2, "Urutan pemanggilan file & fungsi saat pengguna menjalankan Enkripsi & Sisipkan lalu Ekstrak & Dekripsi",
            fontsize=8.1, color=C_MUTED)

    sender_steps = [
        ("static/js/embed.js", "fetch('/api/encrypt-embed', FormData)",
         "Menangkap submit form (pesan, password, file cover, level EC, mode/skala/acak LSB) dan mengirim request multipart ke Flask."),
        ("app.py", "api_encrypt_embed() → load_image()",
         "Memvalidasi pesan/password/EC, membaca file gambar via Pillow menjadi array NumPy uint8 (grayscale 2D atau RGB 3D)."),
        ("core/pipeline.py", "encrypt_embed() → check_capacity()",
         "Menghitung panjang Base64, versi QR terkecil, dan kapasitas bit LSB cover; menolak dengan batas maksimal karakter bila penuh."),
        ("core/crypto_aes.py", "encrypt() → encrypt_bytes() → derive_key()",
         "Membangkitkan salt 16B & nonce 12B acak, menurunkan kunci 32B via PBKDF2-HMAC-SHA256 (600k), enkripsi AES-256-GCM, lalu Base64."),
        ("core/qr_module.py", "generate_qr(b64, ec)",
         "Membuat QR Code mode byte dengan segno (boost_error=False) dan mengembalikan matriks modul biner 0/1 tanpa quiet zone."),
        ("core/embed_lsb.py", "embed(cover, matrix, mode, scale, random_positions)",
         "Membuat header 104 bit (magic KSQR + CRC-16), menyisipkan header & bit QR ke LSB piksel (berurutan atau permutasi PRNG PCG64)."),
        ("core/metrics.py & app.py", "mse(), psnr(), ssim() → _last_session['embed']",
         "Menghitung MSE/PSNR/SSIM, membuat selisih x80 & histogram PNG, menyimpan ringkasan ke RAM untuk /pengujian, lalu kirim JSON."),
    ]
    y = _draw_code_steps(ax, 122.0, "A. Alur Kodingan Pengirim (Enkripsi & Sisipkan)",
                         C_BLUE, C_BLUE_BG, sender_steps)

    recv_steps = [
        ("static/js/extract.js → app.py", "POST /api/extract-decrypt → api_extract_decrypt()",
         "Mengirim file stego PNG + password ke Flask; load_image() mengonversi file upload menjadi array uint8 lalu memanggil pipeline."),
        ("core/embed_lsb.py", "extract(stego, password) → read_header() → collect_bits()",
         "Mencari header KSQR & memeriksa CRC-16 (Lapis 3). Jika valid, mengekstrak bit payload (pakai PRNG jika acak) & majority vote."),
        ("core/qr_module.py", "decode_qr(matrix) → render_qr() → _decode_image()",
         "Menambahkan quiet zone 4 modul, merender ke piksel, lalu membaca string Base64 via cv2.QRCodeDetector (fallback pyzbar) (Lapis 2)."),
        ("core/crypto_aes.py & app.py", "decrypt(b64, password) → decrypt_and_verify() → _last_session['extract']",
         "Memisahkan salt/nonce/tag/ciphertext, menurunkan kunci PBKDF2, memverifikasi tag GCM (Lapis 1), catat status ke RAM, kirim JSON."),
    ]
    _draw_code_steps(ax, y - 1.5, "B. Alur Kodingan Penerima (Ekstrak & Dekripsi)",
                     C_GREEN, C_GREEN_BG, recv_steps)
    pdf.savefig(fig)
    plt.close(fig)

    # Halaman 10: Urutan Kodingan Pengujian + Peta File Proyek
    fig, ax = _new_page(10, total_pages, "Urutan Kodingan (2/2)")
    ax.text(6, 129.5, "Alur Eksekusi Sistem Berdasarkan Urutan Kodingan (2/2)",
            fontsize=12.5, fontweight="bold", color=C_NAVY)
    ax.text(6, 126.2, "Urutan eksekusi halaman Pengujian (terhubung sesi RAM) dan peta lengkap struktur file proyek",
            fontsize=8.1, color=C_MUTED)

    exp_steps = [
        ("static/js/experiments.js → app.py", "loadSession() → GET /api/experiments/session",
         "Saat /pengujian dibuka, browser mengambil ringkasan _last_session (cover, QR, stego, selisih, histogram, metrik, status ekstrak) dari RAM."),
        ("static/js/experiments.js → app.py", "POST /api/experiments/run → api_experiments_run()",
         "Menerima pilihan tes (T1, T2, T3, T4) & jumlah ulangan, mengambil snapshot citra cover & opsi LSB dari _last_session['embed']."),
        ("app.py", "threading.Thread(target=_run_job)",
         "Menjalankan experiments/run_all.py::run() di background thread agar browser tidak freeze dan bisa melacak progress real-time."),
        ("experiments/run_all.py", "run_t1() → run_t2_t3() → run_t4() → make_figures()",
         "Menjalankan pengujian memakai citra sesi Anda, menulis t1/t2/t3/t4 CSV ke results/ dan 4 grafik 300 DPI ke results/figures/."),
        ("static/js/experiments.js → app.py", "pollStatus() → GET /status → GET /results",
         "Browser mengecek /api/experiments/status tiap 1 detik untuk update progress bar; saat selesai otomatis memuat tabel CSV & grafik PNG."),
    ]
    y = _draw_code_steps(ax, 122.0, "C. Alur Kodingan Pengujian & Koneksi Sesi RAM",
                         C_PURPLE, C_PURPLE_BG, exp_steps)

    y -= 2.5
    ax.text(6, y, "D. Peta Struktur File Utama Proyek", fontsize=10.2,
            fontweight="bold", color=C_NAVY)
    ax.plot([6, 94], [y - 1.3, y - 1.3], color=C_NAVY, lw=1.1)
    file_rows = [
        ["app.py", "Server Flask (127.0.0.1), routing 4 halaman, REST API, sesi RAM, background job pengujian."],
        ["core/crypto_aes.py", "Lapis 1: derive_key (PBKDF2 600k), encrypt, decrypt (AES-256-GCM + tag autentikasi)."],
        ["core/qr_module.py", "Lapis 2: generate_qr (segno), decode_qr (OpenCV/pyzbar), hitung versi & kapasitas."],
        ["core/embed_lsb.py", "Lapis 3: header KSQR + CRC-16, embed/extract LSB blind, mode kanal, skala & PRNG."],
        ["core/metrics.py & pipeline.py", "Perhitungan MSE, PSNR, SSIM, BER serta orkestrasi 3 lapis & timer tiap tahap."],
        ["experiments/run_all.py", "Runner T1, T2, T3, T4 -> CSV & 4 grafik 300 DPI (dipanggil dari UI maupun CLI)."],
        ["templates/ & static/", "Antarmuka web Bahasa Indonesia (HTML/CSS/Vanilla JS, tanpa CDN eksternal)."],
        ["tests/*.py", "60 unit & integration test (pytest) termasuk cek tanpa URL eksternal & koneksi sesi."],
    ]
    _draw_table(ax, y - 3.0, [6, 36, 94], ["File / Folder", "Peran di Dalam Sistem"],
                file_rows, [30, 62], [C_BLUE, "#0f172a"], line_h=2.0)

    pdf.savefig(fig)
    plt.close(fig)


def main():
    os.makedirs(FIG_DIR, exist_ok=True)
    total_pages = 10
    with PdfPages(PDF_PATH) as pdf:
        info = pdf.infodict()
        info["Title"] = "Dokumentasi Lengkap Arsitektur, Pengujian & Alur Kodingan KriptoStego"
        info["Author"] = "KriptoStego"
        info["Subject"] = "Sistem Pengamanan Pesan Berlapis (AES-256-GCM + QR Code + LSB)"

        build_cover(pdf, total_pages)
        build_architecture(pdf, total_pages)
        build_design_flow(pdf, total_pages)
        build_fc_sender(pdf, total_pages)
        build_fc_receiver(pdf, total_pages)
        build_feature_pages(pdf, total_pages)
        build_testing_page(pdf, total_pages)
        build_code_flow_pages(pdf, total_pages)

    print("Berhasil dibuat:", PDF_PATH)


if __name__ == "__main__":
    main()
