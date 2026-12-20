# Tudung Sarung Mosscrepe: 4 video × 20s (1080×1920, 30fps, 600 frame)

## Fakta produk (dari screenshot halaman produk, `sumber/`)
Serimah Premium Mosscrepe Instant Hijab. Bahan: Mosscrepe | Boleh basuh mesin | Semua musim.
Ciri: kain mosscrepe premium; lembut, ringan & breathable; selesa dipakai seharian; instant sarung, mudah dipakai;
awning lembut; jahitan kemas & tahan lama; stretchable & mudah dibentuk.
**Tiada size chart / KG / ukuran dalam sumber.** Scene akhir paparkan "Semak ukuran & pilihan saiz di halaman produk". Tiada ukuran direka.
Tiada harga dipaparkan.

## Skrip VO master (42 patah perkataan, semua dakwaan dari sumber)
> Korang! Tudung sarung mosscrepe ni memang wajib ada! Sarung terus, siap. Kain mosscrepe lembut, ringan dan breathable,
> selesa pakai seharian. Awning lembut, jahitan kemas, mudah stretch dan bentuk. Boleh basuh mesin lagi!
> Semak saiz kat halaman produk. Cepat, klik beg kuning sekarang!

Diubah daripada draf pertama: "tak perlu pin, tak perlu gosok lama" dan "panduan saiz dalam video ni" dibuang, kerana tiada dalam sumber.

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
3. `build/videos.py all <plates> <out> vo/vo_master_20s.wav vo/alignment.json`

## Status
- [x] Preview visual (timing anggaran, tanpa suara)
- [ ] VO master: menunggu kebenaran untuk guna ElevenLabs
- [ ] Render semula disegerakkan dengan timestamp VO sebenar, QC, preview akhir
