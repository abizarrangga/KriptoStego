# Diagram Arsitektur & Alur Sistem KriptoStego (AES-256-GCM + QR Code + LSB)

Seluruh diagram ditulis dalam format Mermaid dengan label berbahasa Indonesia.

---

## 1. Block Diagram Arsitektur Sistem

```mermaid
flowchart LR
    subgraph Pengirim["Sisi Pengirim"]
        IN["Pesan + Password + Citra Cover"]
        L1["Lapis 1: Kriptografi<br/>PBKDF2-HMAC-SHA256 (600k)<br/>AES-256-GCM → Base64"]
        L2["Lapis 2: QR Code<br/>segno (EC L/M/Q/H)<br/>Matriks Modul Biner"]
        L3["Lapis 3: Steganografi LSB<br/>Header KSQR + CRC-16<br/>Opsi Permutasi PRNG"]
        ST["Citra Stego (PNG Lossless)"]
        IN --> L1 --> L2 --> L3 --> ST
    end

    ST -. "Penyimpanan / Transmisi<br/>(PNG Lossless)" .-> RX

    subgraph Penerima["Sisi Penerima"]
        RX["Citra Stego + Password"]
        E3["Ekstraksi Blind LSB<br/>Baca Header + Bit QR"]
        E2["Decode QR Code<br/>OpenCV / pyzbar → Base64"]
        E1["Dekripsi AES-256-GCM<br/>Verifikasi Tag Autentikasi"]
        OUT["Pesan Asli"]
        RX --> E3 --> E2 --> E1 --> OUT
    end
```

---

## 2. Flowchart Proses Pengirim (Enkripsi & Sisipkan)

```mermaid
flowchart TD
    S(["Mulai"]) --> A["Input pesan, password, citra cover,<br/>level EC QR, parameter LSB"]
    A --> B{"Validasi input &<br/>kapasitas QR / cover"}
    B -- "Tidak valid / penuh" --> ERR["Tampilkan pesan error<br/>dan batas karakter maksimal"] --> Z(["Selesai"])
    B -- "Valid" --> C["Bangkitkan salt (16B) & nonce (12B) acak"]
    C --> D["Turunkan kunci 256-bit via<br/>PBKDF2-HMAC-SHA256 (600.000 iterasi)"]
    D --> E["Enkripsi pesan dengan AES-256-GCM<br/>Susun: [ver|salt|nonce|tag|ciphertext]"]
    E --> F["Encode payload biner ke Base64"]
    F --> G["Generate QR Code (matriks biner)<br/>sesuai level EC"]
    G --> H["Susun header KSQR (104 bit + CRC-16)<br/>Sisipkan bit ke LSB piksel<br/>(berurutan / permutasi PRNG)"]
    H --> J["Hitung MSE, PSNR, SSIM, selisih ×80<br/>& simpan sesi perbandingan di RAM"]
    J --> K["Tampilkan pratinjau & sediakan unduhan<br/>Stego PNG dan QR PNG"]
    K --> Z
```

---

## 3. Flowchart Proses Penerima (Ekstrak & Dekripsi)

```mermaid
flowchart TD
    S(["Mulai"]) --> A["Upload citra stego PNG & input password"]
    A --> B{"Ekstraksi blind header KSQR<br/>& bit modul QR dari LSB"}
    B -- "Header tidak ditemukan /<br/>CRC gagal" --> F1["Lapis 3 GAGAL:<br/>Citra bukan stego / rusak"] --> Z(["Selesai"])
    B -- "Header valid" --> C["Rekonstruksi matriks QR<br/>(majority vote bila skala > 1)"]
    C --> D{"Decode QR Code<br/>(OpenCV → fallback pyzbar)"}
    D -- "Tidak terbaca" --> F2["Lapis 2 GAGAL:<br/>Bit QR rusak"] --> Z
    D -- "Terbaca (Base64)" --> E["Base64 decode → pisahkan<br/>versi, salt, nonce, tag, ciphertext"]
    E --> F["Turunkan kunci via PBKDF2-HMAC-SHA256<br/>(600.000 iterasi)"]
    F --> G{"Dekripsi AES-256-GCM &<br/>verifikasi tag autentikasi"}
    G -- "Tag tidak cocok" --> F3["Lapis 1 GAGAL:<br/>Password salah atau data rusak"] --> Z
    G -- "Tag valid" --> H["Tampilkan pesan asli, catat status sesi di RAM<br/>& tampilkan status OK di seluruh lapis"] --> Z
```

---

## 4. Sequence Diagram (Browser, Flask, dan Modul Core)

```mermaid
sequenceDiagram
    actor U as Pengguna (Browser)
    participant F as Flask (app.py)
    participant P as core/pipeline.py
    participant C as core/crypto_aes.py
    participant Q as core/qr_module.py
    participant S as core/embed_lsb.py
    participant M as core/metrics.py

    Note over U,M: Alur Enkripsi & Penyisipan (LSB)
    U->>F: POST /api/encrypt-embed (pesan, password, cover, opsi LSB)
    F->>P: encrypt_embed(pesan, password, cover, ec, params)
    P->>P: check_capacity()
    P->>C: encrypt(pesan, password)
    C-->>P: payload Base64
    P->>Q: generate_qr(payload, ec)
    Q-->>P: matriks QR + versi
    P->>S: embed(cover, matriks QR, params)
    S-->>P: citra stego LSB + info
    P->>M: mse(), psnr(), ssim()
    M-->>P: nilai metrik
    P-->>F: hasil lengkap
    F->>F: Simpan ringkasan sesi (RAM) untuk /pengujian
    F-->>U: JSON (data-URL cover/QR/stego/selisih, metrik, waktu)

    Note over U,M: Alur Ekstraksi & Dekripsi (LSB)
    U->>F: POST /api/extract-decrypt (stego, password)
    F->>P: extract_decrypt(stego, password)
    P->>S: extract(stego, password)
    S-->>P: matriks QR (atau StegoError)
    P->>Q: decode_qr(matriks QR)
    Q-->>P: payload Base64 (atau QRError)
    P->>C: decrypt(payload, password)
    C-->>P: pesan asli (atau DecryptionError)
    P-->>F: pesan + status tiap lapis + waktu
    F->>F: Simpan status ekstraksi (RAM) untuk /pengujian
    F-->>U: JSON (status Lapis 3/2/1, QR hasil ekstraksi, pesan asli)
```
