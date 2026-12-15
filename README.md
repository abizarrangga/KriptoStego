# KriptoStego — Sistem Pengamanan Pesan Berlapis (AES-256-GCM + QR Code + LSB)

Aplikasi web **lokal** (berjalan penuh di `127.0.0.1` tanpa internet dan tanpa CDN eksternal) untuk penelitian:

> **Perancangan Sistem Pengamanan Pesan Berlapis Menggunakan Enkripsi AES dan Penyisipan QR Code pada Citra Digital**

## Arsitektur 3 Lapis

- **Pengirim**: `pesan + password` → *(Lapis 1)* **AES-256-GCM** (`PBKDF2-HMAC-SHA256`, 600.000 iterasi) → *(Lapis 2)* **Base64 → QR Code** → *(Lapis 3)* **Penyisipan LSB (Least Significant Bit)** → **Citra Stego (PNG)**.
- **Penerima**: `citra stego + password` → **Ekstrak bit & rekonstruksi QR (blind)** → **Decode QR** → **Base64 decode** → **Dekripsi & verifikasi tag AES-GCM** → **Pesan asli**.

Diagram lengkap tersedia di [docs/diagrams.md](docs/diagrams.md) dan versi PDF di [docs/Dokumentasi_Arsitektur_KriptoStego.pdf](docs/Dokumentasi_Arsitektur_KriptoStego.pdf).

---

## Struktur Proyek

```
KriptoStego/
├── app.py                   # Server Flask (bind 127.0.0.1) & REST API + sesi RAM
├── core/
│   ├── crypto_aes.py        # Lapis 1: PBKDF2-HMAC-SHA256 + AES-256-GCM
│   ├── qr_module.py         # Lapis 2: generate/decode QR & hitung kapasitas
│   ├── embed_lsb.py         # Lapis 3: penyisipan/ekstraksi LSB blind + header KSQR
│   ├── metrics.py           # MSE, PSNR, SSIM, BER, entropi, avalanche
│   ├── attacks.py           # Utilitas simulasi distorsi citra
│   └── pipeline.py          # Integrasi alur pengirim & penerima (LSB)
├── experiments/
│   └── run_all.py           # Pengujian T1, T2, T3, T4 -> results/*.csv + grafik 300 DPI
├── templates/ & static/     # UI HTML/CSS/vanilla JS (Bahasa Indonesia, dark/light)
├── tests/                   # Unit & integration test (pytest)
├── samples/                 # Citra cover uji (256x256 & 512x512)
├── results/                 # CSV & results/figures/*.png (300 DPI)
├── docs/                    # Diagram Mermaid, gambar 300 DPI, & PDF dokumentasi
├── generate_samples.py      # Pembangkit citra uji offline
└── requirements.txt         # Dependensi dengan versi terpinning
```

---

## Instalasi & Menjalankan

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python generate_samples.py
python app.py
```

Buka browser dan akses: **http://127.0.0.1:5000**

Halaman yang tersedia:
1. `/` — **Enkripsi & Sisipkan (LSB)**: pratinjau Cover Asli, QR, Stego LSB, Selisih ×80, metrik MSE/PSNR/SSIM, waktu tiap tahap, dan unduh PNG.
2. `/ekstrak` — **Ekstrak & Dekripsi (LSB)**: status per lapis (3→2→1), QR hasil ekstraksi, dan pesan asli.
3. `/pengujian` — **Pengujian**:
   - **Terhubung langsung dengan sesi Enkripsi & Ekstrak terakhir** (di memori RAM): langsung menampilkan perbandingan Cover Asli vs Stego LSB, Selisih ×80, Histogram Cover vs Stego, metrik sesi, dan status ekstraksi terakhir.
   - Menjalankan pengujian **T1 (Imperceptibility)**, **T2 (Ekstraksi & BER)**, **T3 (Waktu Komputasi)**, dan **T4 (Black-box)** memakai citra cover dari sesi Enkripsi terakhir Anda atau citra di folder `samples/`.
4. `/tentang` — **Tentang**: penjelasan alur 3 lapis.

---

## Pengujian & Eksperimen

```powershell
# Unit & integration test
pytest -v

# Eksperimen T1, T2, T3, T4 (CLI)
python experiments/run_all.py --reps 10 --tests T1,T2,T3,T4
```

Keluaran di `results/`:
- `t1_imperceptibility.csv`, `t2_extraction.csv`, `t3_timing.csv`, `t4_blackbox.csv`
- `results/figures/fig_side_by_side.png`, `fig_histogram.png`, `fig_psnr_vs_length.png`, `fig_time_breakdown.png` (300 DPI).

---

## Keputusan Desain & Asumsi

1. **Derivasi kunci PBKDF2**: Menggunakan `hashlib.pbkdf2_hmac("sha256", ..., 600_000, 32)` (OpenSSL, hasil bit-for-bit identik dengan `Crypto.Protocol.KDF.PBKDF2`, diverifikasi unit test), sedangkan enkripsi/autentikasi menggunakan `pycryptodome` AES-256-GCM.
2. **Permutasi posisi acak LSB**: Seed PRNG diturunkan dari `PBKDF2-HMAC-SHA256(password, salt="KriptoStego-perm-v1", 600_000)`.
3. **QR tanpa quiet zone saat penyisipan**: Hanya matriks modul QR (`4v+17` per sisi) yang disisipkan; quiet zone 4 modul ditambahkan saat render/decode.
4. **Koneksi Sesi ke Pengujian (RAM-only)**: Ringkasan sesi Enkripsi & Ekstrak terakhir (cover asli, stego, metrik, histogram, status lapis) hanya disimpan di memori RAM selama server berjalan. Password dan teks pesan **tidak pernah disimpan ke disk maupun log**.
5. **Kanal Lossless (PNG)**: Metode LSB ditujukan untuk format citra lossless (PNG); menyimpan ulang ke JPEG akan merusak bit LSB.
