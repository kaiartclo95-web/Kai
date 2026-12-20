# Baju Raya Printed Set — Production Brief (V4.0)

Status: PREVIEW SIAP (4 video). Skrip diluluskan, VO master dijana sekali. Menunggu kelulusan preview sebelum render final.

## Fakta produk yang disahkan (dari screenshot asal)

| Fakta | Sumber |
|---|---|
| Set dua helai: blouse + seluar wide-leg | 05_deskripsi, 01, 02 |
| Material Korean crepe, lembut & licin di kulit | 05_deskripsi |
| Ringan, breathable, sesuai cuaca panas | 05_deskripsi |
| Minimal iron (tak perlu gosok lama) | 05_deskripsi |
| Half collar + butang depan | 04_detail_half_collar, 05_deskripsi |
| Belahan di kedua-dua sisi hem | 03_listing, 05_deskripsi |
| Seluar wide-leg, pinggang getah | 05_deskripsi, 01, 02 |
| Loose cut | 03_listing |
| 6 pilihan corak/warna (swatch) | 03_listing |
| Free size (label "F") | 04_detail_half_collar, 06_size_chart |

Tiada maklumat harga digunakan.

## Size chart yang diringkaskan (FREE SIZE, unit: inci)

Tiada data berat badan (KG), jadi ukuran dada digunakan (Priority 2).
Ukuran asal ialah LILIT DADA (ukur keliling), bukan lebar dada rata.

| Ukuran | Inci |
|---|---|
| Lilit dada | 57.5 |
| Panjang baju | 26.5 |
| Lilit pinggang seluar | 26 (stretch hingga 43) |
| Panjang seluar | 38.5 |

Nota kecil di skrin: *Rujukan sahaja, ralat 1–2 inci.*

## Draf skrip voice-over master (~46 patah perkataan bila disebut)

> Raya ni nak tampil cantik tapi tetap selesa? Set printed dua helai ni wajib ada!
> Kain Korean crepe, lembut, ringan, tak payah gosok lama.
> Half collar, butang depan, belah tepi, seluar pinggang getah.
> Free size, lilit dada lima puluh tujuh setengah inci.
> Klik beg kuning sekarang!

## Nota aset visual

- Aset ialah gambar statik sahaja (tiada footage video). Pergerakan akan dihasilkan
  dengan crop-in, reframing dan zoom terkawal pada gambar penuh skrin. Tiada PIP.
- 03_listing: hanya kawasan produk digunakan. Teks listing, UI telefon dan bulatan
  inset detail asal dibuang (elak magnified popup).
- 05 dan 06 digunakan sebagai sumber data sahaja, tidak dipaparkan.

## Voice-over master (dijana SEKALI)
- ElevenLabs `eleven_v3`, premade voice "Jessica", language `ms`, endpoint with-timestamps.
- Pause panjang dipendekkan, atempo 1.04, EQ, de-ess, kompresi, loudnorm 2-pass.
- `vo_master.wav`: 20.00 s, -14.5 LUFS, true peak -1.5 dBTP, CTA tamat 18.65 s.
- `words_master.json`: timestamp setiap perkataan (dari alignment ElevenLabs, tidak perlu Whisper).

## Render
`cd tools/promo && python3 videos.py <nama_video> <output.mp4>`
