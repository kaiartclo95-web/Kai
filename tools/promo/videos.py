"""Four edits of the Baju Raya printed set, all on one shared voice-over master.

Master VO timeline (s):  A hook 0-2.85 | B set 2.85-5.50 | C fabric 5.50-9.58 |
D collar/buttons 9.58-11.42 | E slit 11.42-12.26 | F waist 12.26-13.66 |
G size chart + CTA 13.66-20.00 (CTA spoken 17.43-18.65)
"""
import sys, os
from engine import *

A = "/home/user/Kai/assets/baju-raya-printed-set/"
AUDIO = A + "vo_master.wav"
IMG1, IMG2, IMG3, IMG4 = (A + "01_set_hitam_floral.jpg", A + "02_set_coklat_tile.jpg",
                          A + "03_listing_dua_warna.png", A + "04_detail_half_collar.jpg")
IMG3_CROP = (430, 705, 1200, 1895)      # product only: no listing text, inset circle, swatches or phone UI
IMG4_CROP = (0, 100, 1206, 1160)        # drop letterbox bars and baked-in "HALF COLLAR" text
SHADOW = (0, 0, 0)
END = 20.01

def bg_of(path, crop=None, box=(-60, 10, -10, 60)):
    im = Image.open(path).convert("RGB")
    if crop: im = im.crop(crop)
    x0, y0, x1, y1 = box
    x0 %= im.width; x1 %= im.width
    px = im.crop((x0, y0, x1, y1)).resize((1, 1), Image.BOX).getpixel((0, 0))
    return px

def sources(grade):
    g = grade
    b1, b2, b3 = bg_of(IMG1), bg_of(IMG2), bg_of(IMG3, IMG3_CROP)
    return {
        "1h": load_source(IMG1, pad=1900, feather=40, bg=b1, up=1, grade=g),
        "1d": load_source(IMG1, pad=300, feather=30, bg=b1, up=2, grade=g),
        "2h": load_source(IMG2, pad=1900, feather=40, bg=b2, up=1, grade=g),
        "2d": load_source(IMG2, pad=300, feather=30, bg=b2, up=2, grade=g),
        "3h": load_source(IMG3, crop=IMG3_CROP, pad=1900, feather=90, bg=b3, up=1, grade=g),
        "3d": load_source(IMG3, crop=IMG3_CROP, pad=300, feather=60, bg=b3, up=2, grade=g),
        "4d": load_source(IMG4, crop=IMG4_CROP, up=2, grade=g),
    }

# ------------------------------------------------------------------ VIDEO 01
def v1():
    S = sources(grade_fn(contrast=1.02, color=0.92))
    sh = [
        Shot(0.00, 2.85, S["1h"], (593, 640, 2350), (593, 620, 2150)),
        Shot(2.85, 5.50, S["2h"], (565, 700, 2300), (565, 720, 2180)),
        Shot(5.50, 9.58, S["1d"], (830, 620, 600), (830, 590, 540)),
        Shot(9.58, 11.42, S["4d"], (430, 520, 1000), (430, 560, 900)),
        Shot(11.42, 12.26, S["1d"], (330, 820, 760), (320, 840, 700)),
        Shot(12.26, 13.66, S["1d"], (820, 330, 760), (820, 310, 700)),
        Shot(13.66, END, S["1h"], (593, 1235, 3050), (593, 1235, 2980)),
    ]
    ov = [
        Caption(0.25, 2.85, ["KOLEKSI RAYA"], 80, 200, size=28, weight="SemiBold", color=(110, 104, 96), track=4),
        Caption(0.30, 2.85, ["Raya cantik,", "tetap selesa."], 80, 246, size=64, weight="ExtraBold", color=CHAR),
        Caption(2.90, 5.50, ["Set Dua Helai"], 80, 210, size=52, weight="Bold", color=CHAR),
        Caption(3.40, 5.50, ["Blouse + seluar wide-leg"], 80, 278, size=32, weight="Medium", color=(96, 90, 82)),
        Caption(5.53, 6.82, ["Korean Crepe"], 80, 1420, size=52, color=WHITE, shadow=SHADOW),
        Caption(6.85, 8.18, ["Lembut & Ringan"], 80, 1420, size=52, color=WHITE, shadow=SHADOW),
        Caption(8.21, 9.58, ["Minimal Gosok"], 80, 1420, size=52, color=WHITE, shadow=SHADOW),
        Pointer(9.62, 10.45, sh[3], (315, 350), "Half Collar", 620, 860, color=CHAR, side="right"),
        Pointer(10.48, 11.42, sh[3], (482, 552), "Butang Depan", 120, 1240, color=CHAR),
        Pointer(11.44, 12.26, sh[4], (252, 870), "Belah Tepi", 560, 1320, color=CHAR, side="right"),
        Pointer(12.29, 13.66, sh[5], (820, 140), "Pinggang Getah", 120, 230, color=CHAR),
        SizeChart(13.70, 100, 930, 780, style="table"),
        CTA(17.40, 100, 1385, style="left"),
    ]
    return sh, ov

# ------------------------------------------------------------------ VIDEO 02
def v2():
    S = sources(grade_fn(contrast=1.08, color=1.0))
    sh = [
        Shot(0.00, 2.85, S["2d"], (420, 560, 700), (420, 500, 600), punch=[(1.14, 1.08), (2.10, 1.16)]),
        Shot(2.85, 3.35, S["2h"], (565, 720, 1300), (565, 700, 2250), ease=ease_out),
        Shot(3.35, 4.26, S["2h"], (565, 700, 2250), (565, 700, 2170)),
        Shot(4.26, 5.50, S["2d"], (900, 900, 560), (900, 880, 520)),
        Shot(5.50, 9.58, S["2d"], (860, 1040, 700), (860, 1030, 660), punch=[(6.85, 1.07), (7.60, 1.14), (8.21, 1.21)]),
        Shot(9.58, 11.42, S["4d"], (400, 460, 900), (450, 600, 900)),
        Shot(11.42, 12.26, S["2d"], (280, 950, 760), (280, 960, 700)),
        Shot(12.26, 13.66, S["2d"], (790, 330, 760), (790, 320, 700)),
        Shot(13.66, END, S["2h"], (565, 1463, 3620), (565, 1463, 3556)),
    ]
    ov = [
        Caption(0.30, 2.85, ["Raya cantik,", "tetap selesa."], 80, 1250, size=68, weight="ExtraBold",
                color=WHITE, accent=YELLOW, anim="slide", shadow=SHADOW),
        Caption(3.40, 4.26, ["Set Dua Helai"], 80, 210, size=52, color=CHAR, anim="slide"),
        Caption(4.29, 5.50, ["Print Unik"], 80, 1420, size=52, color=WHITE, anim="slide", shadow=SHADOW),
        Pointer(5.53, 6.82, sh[4], (900, 1000), "Korean Crepe", 80, 1180, color=WHITE, style="arrow", shadow=SHADOW),
        Caption(6.85, 8.18, ["Lembut & Ringan"], 80, 1420, size=52, color=WHITE, anim="slide", shadow=SHADOW),
        Caption(8.21, 9.58, ["Minimal Gosok"], 80, 1420, size=52, color=WHITE, anim="slide", shadow=SHADOW),
        Pointer(9.62, 10.45, sh[5], (315, 350), "Half Collar", 640, 1480, color=CHAR, style="arrow", side="right"),
        Pointer(10.48, 11.42, sh[5], (422, 859), "Butang Depan", 640, 1250, color=CHAR, style="arrow", side="right"),
        Pointer(11.44, 12.26, sh[6], (175, 930), "Belah Tepi", 560, 600, color=WHITE, style="arrow", shadow=SHADOW, side="right"),
        Pointer(12.29, 13.66, sh[7], (790, 165), "Pinggang Getah", 120, 230, color=CHAR, style="arrow"),
        SizeChart(13.70, 100, 990, 780, style="grid"),
        CTA(17.40, 100, 1400, style="left"),
    ]
    return sh, ov

# ------------------------------------------------------------------ VIDEO 03
def v3():
    S = sources(grade_fn(contrast=0.98, color=0.95, bright=1.02, warm=4))
    sh = [
        Shot(0.00, 2.85, S["3h"], (385, 560, 1800), (385, 540, 1720)),
        Shot(2.85, 5.50, S["1h"], (593, 600, 2150), (593, 580, 2060), trans=0.30),
        Shot(5.50, 9.58, S["3d"], (200, 850, 640), (200, 820, 600), trans=0.30),
        Shot(9.58, 11.42, S["4d"], (480, 540, 1000), (470, 560, 940), trans=0.25),
        Shot(11.42, 12.26, S["2d"], (300, 900, 900), (290, 910, 860)),
        Shot(12.26, 13.66, S["1d"], (820, 400, 1000), (820, 380, 940)),
        Shot(13.66, END, S["3h"], (385, 1288, 3200), (385, 1288, 3132), trans=0.30),
    ]
    ov = [
        Caption(0.30, 2.85, ["Raya cantik,", "tetap selesa."], 510, 200, size=62, weight="ExtraBold",
                color=CHAR, align="ma", anim="reveal", underline=True),
        Caption(2.95, 5.50, ["Set Dua Helai"], 510, 200, size=52, color=CHAR, align="ma", underline=True),
        Caption(5.53, 6.82, ["Korean Crepe"], 510, 1400, size=50, color=CHAR, align="ma", underline=True, shadow=WHITE),
        Caption(6.85, 8.18, ["Lembut & Ringan"], 510, 1400, size=50, color=CHAR, align="ma", underline=True, shadow=WHITE),
        Caption(8.21, 9.58, ["Minimal Gosok"], 510, 1400, size=50, color=CHAR, align="ma", underline=True, shadow=WHITE),
        Pointer(9.62, 10.45, sh[3], (315, 350), "Half Collar", 620, 900, color=CHAR, side="right"),
        Pointer(10.48, 11.42, sh[3], (482, 552), "Butang Depan", 600, 1300, color=CHAR, side="right"),
        Pointer(11.44, 12.26, sh[4], (175, 930), "Belah Tepi", 560, 1320, color=CHAR, side="right"),
        Pointer(12.29, 13.66, sh[5], (820, 140), "Pinggang Getah", 120, 1300, color=WHITE, shadow=SHADOW),
        SizeChart(13.70, 100, 960, 820, style="centered"),
        CTA(17.40, 510, 1395, style="center"),
    ]
    return sh, ov

# ------------------------------------------------------------------ VIDEO 04
def v4():
    S = sources(grade_fn(contrast=1.12, color=1.05))
    sh = [
        Shot(0.00, 1.00, S["1d"], (500, 320, 600), (500, 300, 540)),
        Shot(1.00, 1.95, S["2d"], (300, 620, 560), (300, 600, 500)),
        Shot(1.95, 2.85, S["1d"], (420, 690, 560), (420, 700, 500)),
        Shot(2.85, 5.50, S["2h"], (565, 700, 2250), (565, 710, 2150), punch=[(4.26, 1.10)]),
        Shot(5.50, 9.58, S["1d"], (330, 520, 620), (330, 520, 590), punch=[(6.85, 1.07), (7.60, 1.14), (8.21, 1.21)]),
        Shot(9.58, 10.48, S["4d"], (420, 420, 820), (420, 430, 780)),
        Shot(10.48, 11.42, S["4d"], (460, 690, 700), (460, 700, 660)),
        Shot(11.42, 12.26, S["1d"], (300, 860, 640), (300, 870, 600)),
        Shot(12.26, 13.66, S["2d"], (790, 300, 700), (790, 290, 660)),
        Shot(13.66, END, S["1h"], (640, 1235, 3050), (640, 1235, 2960), punch=[(17.43, 1.03)]),
    ]
    ov = [
        Caption(0.20, 2.85, ["Raya cantik,", "tetap selesa."], 80, 1250, size=72, weight="ExtraBold",
                color=WHITE, accent=YELLOW, anim="fade", shadow=SHADOW),
        Caption(2.90, 5.50, ["Set Dua Helai"], 80, 210, size=54, weight="ExtraBold", color=CHAR),
        Caption(4.29, 5.50, ["6 pilihan corak"], 80, 282, size=32, weight="Medium", color=(96, 90, 82)),
        Caption(5.53, 6.82, ["Korean Crepe"], 80, 1420, size=54, weight="ExtraBold", color=WHITE, shadow=SHADOW),
        Caption(6.85, 8.18, ["Lembut & Ringan"], 80, 1420, size=54, weight="ExtraBold", color=WHITE, shadow=SHADOW),
        Caption(8.21, 9.58, ["Minimal Gosok"], 80, 1420, size=54, weight="ExtraBold", color=WHITE, shadow=SHADOW),
        Pointer(9.62, 10.48, sh[5], None, "Half Collar", 120, 1150, color=CHAR, style="box",
                box=((215, 140), (400, 420)), side="left"),
        Pointer(10.50, 11.42, sh[6], None, "Butang Depan", 80, 700, color=CHAR, style="box",
                box=((380, 500), (530, 920)), side="left"),
        Pointer(11.44, 12.26, sh[7], None, "Belah Tepi", 560, 1330, color=CHAR, style="box",
                box=((225, 770), (285, 985)), side="right"),
        Pointer(12.29, 13.66, sh[8], None, "Pinggang Getah", 120, 230, color=CHAR, style="box",
                box=((620, 128), (960, 208))),
        SizeChart(13.70, 100, 930, 780, style="compact", panel=(250, 248, 244)),
        CTA(17.40, 100, 1385, style="strong", size=56),
    ]
    return sh, ov

VIDEOS = {"01_premium_editorial": v1, "02_product_demo": v2,
          "03_fashion_commercial": v3, "04_high_retention": v4}

def stills(name, times, out):
    shots, ov = VIDEOS[name]()
    frames = []
    for t in times:
        cur = [s for s in shots if s.t0 <= t < s.t1][-1]
        fr = cur.render(t).convert("RGBA")
        layer = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
        for o in ov:
            if getattr(o, "t0", 0) <= t < getattr(o, "t1", 99): o.draw(d, t)
        fr.alpha_composite(layer.resize((W, H), Image.LANCZOS))
        dd = ImageDraw.Draw(fr)  # safe-zone guide for QC only
        dd.rectangle([80, 180, W - 180, H - 320], outline=(255, 0, 0, 160), width=2)
        frames.append(fr.convert("RGB").resize((360, 640)))
    sheet = Image.new("RGB", (360 * len(frames) + 8 * (len(frames) - 1), 640), (20, 20, 20))
    for i, f in enumerate(frames): sheet.paste(f, (i * 368, 0))
    sheet.save(out)

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "stills":
        name = sys.argv[2]; times = [float(x) for x in sys.argv[3].split(",")]
        stills(name, times, sys.argv[4])
    else:
        name = mode; out = sys.argv[2]
        shots, ov = VIDEOS[name]()
        thumbs = render(shots, ov, out, AUDIO)
        os.makedirs(os.path.dirname(out) + "/qc", exist_ok=True)
        for k, im in thumbs.items():
            im.resize((540, 960)).save(f"{os.path.dirname(out)}/qc/{name}_f{k:03d}.jpg", quality=85)
