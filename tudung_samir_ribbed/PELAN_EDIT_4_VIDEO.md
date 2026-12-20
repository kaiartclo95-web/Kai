# Tudung Berdagu Samir Ribbed — Pelan Edit 4 Video (20s, 1080×1920, 30fps, 600 frame)

## Audio master (dikongsi oleh SEMUA 4 video)
| Item | Nilai |
|---|---|
| Sumber | ElevenLabs, Athira – Personal, Warm and Encouraging (eleven_v4), dibekalkan oleh pengguna |
| Fail mentah | `vo_master_raw_athira.mp3` (18.13s, -27.9 LUFS) |
| Fail master | `vo_master_20s.wav` (48kHz/24-bit, tepat 20.000s) |
| Loudness | -14.1 LUFS integrated, true peak -1.1 dBTP |
| Proses | HPF 80Hz, EQ (-2dB @250Hz, +2.5dB @3.5kHz), de-ess, compressor 3:1, loudnorm 2-pass, limiter, pad ke 20s |
| Muzik | Pilihan; jika digunakan: ≥18 dB di bawah VO, dengan ducking |

## Peta timing VO (Whisper word timestamps)
| Saat | Frame | Narration | Visual |
|---|---|---|---|
| 0.00–1.44 | 0–43 | Nak muka nampak lebih kecil? | HOOK |
| 1.92–4.00 | 58–120 | Cuba tudung berdagu samir ribbed ni! | Reveal produk |
| 4.54–6.48 | 136–194 | Bahagian dagu dah siap terbentuk | **Pointer: dagu** (pada "dagu" @4.94s / f148) |
| 6.72–9.48 | 202–284 | Jadi shape muka nampak lebih kecil dan kemas | Full-face framing |
| 10.00–12.28 | 300–368 | Kain ribbed bertekstur, nampak elegan | Close-up tekstur full-screen |
| 12.80–14.40 | 384–432 | Sarung je, terus siap | Demo sarung |
| **14.84–20.00** | **445–600** | Semak pilihan saiz kat bawah. Klik beg kuning sekarang! | **SCENE AKHIR: produk + size chart + CTA** |

Size chart mula pada 14.4s (f432) supaya ada ~5.6s masa bacaan. CTA "KLIK BEG KUNING" mula pada 16.6s (f498), dan semuanya kekal sehingga f600.

## 4 Hala tuju kreatif
| | V01 Premium Editorial | V02 Product Demo | V03 Fashion Commercial | V04 High-Retention |
|---|---|---|---|---|
| Opening | Wajah statik, hook teks kiri atas, fade | Gerak sarung tudung, hook bawah tengah | Slow push-in profil sisi, hook dengan underline | Punch-in 115%→100% pada dagu, hook bold 2 baris |
| Cutting | Direct cut ikut ayat | Cut ikut gerakan tangan | Cross-dissolve 6 frame, pacing perlahan | Cut pantas setiap ~1.5s pada beat perkataan |
| Pointer dagu | Garis nipis 3px + label "Dagu Terbentuk" | Anak panah nipis arah ke dagu | Underline beranimasi di bawah dagu | Outline box halus, 2px |
| Keyword | "Dagu Terbentuk", "Muka Nampak Kecil", "Ribbed Elegan" | "Siap Terbentuk", "Sarung Terus Siap" | "Tekstur Ribbed", "Kemas" | "Muka Nampak Kecil" (accent kuning) |
| Size chart | Panel krim kanan bawah | Panel gelap 70% kiri | Teks putih atas footage tanpa panel | Panel putih tengah bawah |
| CTA | Putih + anak panah nipis ke bawah | Kuning + anak panah | Krim + underline | Kuning bold + pulse lembut |

Font: Plus Jakarta Sans (V01/V03), Inter (V02/V04). Margin: L80 / R180 / T180 / B320.

## Data produk (disahkan daripada screenshot halaman produk)
- Nama: Sarung Berdagu Samir Ribbed Pleated Hijab. "Sarung" disahkan oleh nama produk dan ulasan ("mudah disarung").
- Size chart yang digunakan: **panjang depan dari dagu ke bawah, M 17 / L 19 / XL 21 inci** (ukuran ini konsisten dalam semua sumber).
- Tidak dipaparkan: ukuran belakang, kerana sumber bercanggah (teks: M27/L29/XL32 "dari atas kepala"; infografik: M30/L32 "dari awning ke belakang"). Bukaan muka ±10.5 inci sama untuk semua saiz.
- Tiada data berat (KG), jadi saiz tidak dicadangkan berdasarkan berat.
- Toleransi ±1–2 cm (daripada infografik).

## Preview v1 (`preview_v1/`)
Imej: gambar rasmi produk sebagai satu-satunya visual full-screen (crop/reframe, tanpa PIP). Video akan dirender semula bila footage sebenar tersedia.
Renderer: `render/render.py <1-4> <imej> vo_master_20s.wav <font_dir> <out.mp4>`; fon: Inter dan Plus Jakarta Sans (OFL).
QC: 4 × 600 frame, 1080×1920, 30fps, 20.000s, -14.1 LUFS / -1.1 dBTP, audio identik, 0 black frame.

## Menunggu
- [ ] Kelulusan preview
- [ ] (Pilihan) footage video sebenar untuk menggantikan imej statik
