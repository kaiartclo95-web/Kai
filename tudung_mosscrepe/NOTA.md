# Tudung Sarung Mosscrepe: 4 video × 20s (1080×1920, 30fps, 600 frame)

## Fakta produk (dari screenshot halaman produk, `sumber/`)
Serimah Premium Mosscrepe Instant Hijab. Bahan: Mosscrepe | Boleh basuh mesin | Semua musim.
Ciri: kain mosscrepe premium; lembut, ringan & breathable; selesa dipakai seharian; instant sarung, mudah dipakai;
awning lembut; jahitan kemas & tahan lama; stretchable & mudah dibentuk.
**Tiada size chart / KG / ukuran dalam sumber.** Scene akhir paparkan "Semak ukuran & pilihan saiz di halaman produk". Tiada ukuran direka.
Tiada harga dipaparkan.

## VO master (fail pengguna: ElevenLabs, Athira – Personal, Warm and Encouraging, eleven_v4)
Transkripsi (Whisper small, timestamp perkataan):
> Korang! Tudung sarung mosscrepe ni memang wajib ada! Sarung terus, siap. Tak perlu pin, tak perlu gosok lama.
> Kain mosscrepe jatuh cantik, lembut dan selesa dipakai seharian. Tengok awning dia, kemas terletak!
> Pilih saiz ikut panduan dalam video ni. Cepat, klik beg kuning sekarang!

- Asal: 20.04s, -26.8 LUFS, puncak -7.6 dBFS, suara sampai 19.86s (terlalu rapat dengan hujung).
- Proses (`build/prep_vo_file.py`): 4 jeda >0.3s dipendekkan ke ~0.2s (hanya dalam senyap), HPF, EQ, de-ess, compress 3:1,
  loudnorm 2-pass, limiter, pad tepat 20.000s (960000 sampel @48kHz).
- Master `vo/vo_master_20s.wav`: **-14.3 LUFS, true peak -1.4 dBTP, tiada clipping, suara tamat 19.38s.**
- Nota fakta: "tak perlu pin, tak perlu gosok lama" dan "jatuh cantik" tiada dalam halaman produk (disebut oleh VO sahaja;
  kapsyen guna fakta halaman produk). "Panduan dalam video" = panel PANDUAN SAIZ, kerana tiada size chart dalam sumber.

## Footage
9 klip AI (720×1280, 24fps, 8s). Setiap klip bertukar warna hitam → mauve → hijau → navy → kelabu dengan transisi ghosting.
Hanya segmen bersih digunakan (`build/plates.txt`): diupscale ke 1296×2304 dan slow-motion lembut 0.6× (motion-interpolated, 30fps).
Scene akhir: satu shot berterusan (slow-mo 0.33–0.4×) supaya produk kekal kelihatan bersama panel saiz + CTA.

## 4 hala tuju
| | V01 Premium Editorial | V02 Product Demo | V03 Clean Fashion | V04 High-Retention |
|---|---|---|---|---|
| Cut | direct cut | cut ikut gerakan, punch zoom | cross-dissolve 6 frame | cut pantas + punch-in |
| Teks | kanan, putih halo | tengah bawah, putih/kuning | tengah, underline kuning | pill charcoal kiri |
| Pointer | garis nipis + label | anak panah nipis | lengkung/garis mengikut detail | outline box 2.5px |
| Akhir | panel krim kiri bawah + CTA underline kuning | panel charcoal + CTA kuning | scrim lembut, teks tengah | panel putih + CTA highlight kuning, pulse |

Pointer awning & jahitan dijejak (Lucas-Kanade) supaya ikut pergerakan kepala.

## Pipeline
1. `build/mkplate.sh` → plates (WORK=folder dengan src/c01..c09.mp4)
2. ElevenLabs `text-to-speech/{voice}/with-timestamps` (SEKALI sahaja) → `build/master_vo.py resp.json vo/`
   (EQ, de-ess, compress 3:1, loudnorm 2-pass -14 LUFS, limiter, pad tepat 20s, word timings)
3. `[FINAL=1] build/videos.py all <plates> <out> vo/vo_master_20s.wav vo/alignment.json`
   (untuk VO fail pengguna: `build/prep_vo_file.py vo.mp3 whisper_words.json vo/` menggantikan langkah 2)

## Status
- [x] VO master (fail Athira daripada pengguna, tiada kredit ElevenLabs digunakan oleh Claude)
- [x] 4 preview disegerakkan dengan timestamp VO (`preview/`), QC: 600 frame, 1080×1920, 30fps, 20.000s, -14.3 LUFS / -1.4 dBTP, 0 black frame
- [x] Preview diluluskan pengguna
- [x] Export final (`final/*_FINAL.mp4`): H.264 CRF 12 preset slow, AAC 48kHz. QC: 600 frame, 1080×1920, 30fps, video & audio 20.000s, -14.3 LUFS / -1.4 dBTP, 0 black frame, 0 freeze, audio identik dalam keempat-empat video
