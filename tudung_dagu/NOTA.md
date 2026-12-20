# Kenapa muka nampak lebih kecil bila pakai tudung sarung berdagu?

Video pendidikan 9:16, 1080×1920, 30 fps, 86 s. Tiada promosi produk.

- `skrip.txt` — skrip penuh (tag emosi ElevenLabs v3)
- `vo_original.mp3` — voice-over ElevenLabs, dijana **sekali** (eleven_v3, suara premade "Adam")
- `words.json` — timestamp setiap perkataan (daripada ElevenLabs with-timestamps); semua visual disegerakkan dengan masa ini
- `render/` — enjin visual canvas (Chromium + Playwright), frame deterministik + semakan safe-zone automatik
- `audio/synth.py` — SFX & muzik latar disintesis sendiri (bebas hak cipta); `audio/mix.wav` — mix akhir (‑14.6 LUFS, TP ‑1.5 dB)
- `tudung_dagu_final.mp4` — video akhir

Render semula: `node render/render.js full out.mp4` → mux dengan `audio/mix.wav`.

## Sumber fakta
- Ilusi Helmholtz: segi empat berjalur melintang nampak lebih tinggi & sempit berbanding berjalur menegak.
- Thompson, P. & Mikellidou, K. (2011). *Applying the Helmholtz illusion to fashion: horizontal stripes won't make you look fatter.* i-Perception 2(1), 69–76. (University of York)
- Kesan kontur/contouring & siluet: prinsip persepsi umum — muka tidak berubah saiz; yang berubah ialah penanda visual yang dilihat otak.
