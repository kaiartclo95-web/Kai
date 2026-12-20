#!/usr/bin/env python3
"""Perang Badar — 9:16 motion-graphics renderer (audio-first, synced to VO word timestamps)."""
import json, math, random, subprocess, sys
from functools import lru_cache
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
DUR = 24.48
OUT = sys.argv[1] if len(sys.argv) > 1 else "video_noaudio.mp4"
WORDS = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else []

F_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
F_BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
F_SEMI = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
F_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"

GOLD = (240, 190, 96)
SAND = (232, 200, 140)
WHITE = (250, 246, 236)
RED = (214, 92, 70)
NAVY = (10, 14, 32)

# safe content box (TikTok UI: right buttons, bottom description)
SX0, SX1 = 44, 940
CX = (SX0 + SX1) // 2


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = clamp(x)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def prog(t, start, dur=0.35):
    return clamp((t - start) / dur)


def fade_window(t, a, b, fin=0.25, fout=0.25):
    return clamp((t - a) / fin) * clamp((b - t) / fout)


# ---------------------------------------------------------------- background
random.seed(7)
STARS = [(random.uniform(0, W), random.uniform(0, H * 0.55), random.uniform(0.6, 2.2), random.uniform(0, 6.28)) for _ in range(170)]
SANDP = [(random.uniform(0, W), random.uniform(H * 0.45, H), random.uniform(1.5, 4), random.uniform(20, 70)) for _ in range(110)]


def sky():
    y = np.linspace(0, 1, H)[:, None]
    top = np.array([8, 10, 28]); mid = np.array([44, 30, 56]); low = np.array([170, 96, 48])
    c = np.where(y < 0.55, top + (mid - top) * (y / 0.55), mid + (low - mid) * ((y - 0.55) / 0.45))
    arr = np.repeat(c[:, None, :], W, axis=1).reshape(H, W, 3)
    return Image.fromarray(arr.astype(np.uint8), "RGB")


SKY = sky()


def dune_poly(base, amp, freq, phase, shift):
    pts = [(0, H)]
    for x in range(0, W + 21, 20):
        y = base + amp * math.sin((x + shift) * freq + phase) + amp * 0.45 * math.sin((x + shift) * freq * 2.3 + phase * 1.7)
        pts.append((x, y))
    pts.append((W, H))
    return pts


def background(t, darken=0.0):
    img = SKY.copy()
    d = ImageDraw.Draw(img, "RGBA")
    for (x, y, r, ph) in STARS:
        a = int(140 + 110 * math.sin(t * 2.2 + ph))
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 245, 220, max(0, a)))
    # crescent moon
    mx, my = 820 - t * 3, 300
    d.ellipse([mx - 70, my - 70, mx + 70, my + 70], fill=(255, 236, 190, 255))
    d.ellipse([mx - 40, my - 86, mx + 96, my + 54], fill=(14, 16, 36, 255))
    # dunes (parallax)
    d.polygon(dune_poly(1250, 40, 0.006, 0.4, t * 10), fill=(92, 52, 40, 255))
    d.polygon(dune_poly(1420, 55, 0.0045, 2.0, t * 22), fill=(60, 34, 30, 255))
    d.polygon(dune_poly(1620, 60, 0.004, 4.1, t * 40), fill=(30, 18, 20, 255))
    for (x, y, r, sp) in SANDP:
        xx = (x + t * sp) % W
        yy = y + 8 * math.sin(t * 1.3 + x)
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(240, 200, 140, 70))
    if darken > 0:
        d.rectangle([0, 0, W, H], fill=(6, 8, 20, int(255 * darken)))
    return img


# ---------------------------------------------------------------- text helpers
@lru_cache(maxsize=256)
def font(path, size):
    return ImageFont.truetype(path, size)


@lru_cache(maxsize=512)
def text_img(text, path, size, color, glow=0, stroke=0):
    f = font(path, size)
    l, t_, r, b = f.getbbox(text, stroke_width=stroke)
    pad = 24 + glow * 2
    w, h = r - l + pad * 2, b - t_ + pad * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if glow:
        g = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((pad - l, pad - t_), text, font=f, fill=color + (230,), stroke_width=stroke + 2)
        g = g.filter(ImageFilter.GaussianBlur(glow))
        im = Image.alpha_composite(im, g)
        d = ImageDraw.Draw(im)
    # soft drop shadow for readability
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((pad - l + 3, pad - t_ + 5), text, font=f, fill=(0, 0, 0, 170), stroke_width=stroke)
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    im = Image.alpha_composite(sh, im)
    ImageDraw.Draw(im).text((pad - l, pad - t_), text, font=f, fill=color + (255,), stroke_width=stroke,
                            stroke_fill=(20, 12, 10, 255))
    return im


@lru_cache(maxsize=32)
def emoji_img(ch, px):
    f = ImageFont.truetype(F_EMOJI, 109)
    im = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    s = px / max(im.size)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)


def paste(canvas, im, cx, cy, alpha=1.0, scale=1.0):
    if alpha <= 0.01 or scale <= 0.01:
        return
    if abs(scale - 1) > 0.01:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if alpha < 0.999:
        a = im.getchannel("A").point(lambda v: int(v * alpha))
        im = im.copy(); im.putalpha(a)
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def pop_text(canvas, t, start, text, path, size, color, cx, cy, end=99, glow=0, rise=40):
    p = prog(t, start, 0.32)
    if p <= 0:
        return
    a = p * clamp((end - t) / 0.25)
    s = 0.6 + 0.4 * ease_back(p)
    paste(canvas, text_img(text, path, size, color, glow), cx, cy + rise * (1 - ease_out(p)), a, s)


def card(d, box, alpha=1.0, outline=GOLD):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=28, fill=(12, 12, 26, int(185 * alpha)), outline=outline + (int(200 * alpha),), width=3)


# ---------------------------------------------------------------- caption (word-synced)
PHRASES = [(0, 6), (6, 16), (16, 20), (20, 26), (26, 35), (35, 39), (39, 99)]


def caption(canvas, t):
    if not WORDS:
        return
    idx = [i for i, w in enumerate(WORDS) if w["s"] <= t + 0.05]
    if not idx:
        return
    cur = idx[-1]
    for a, b in PHRASES:
        if a <= cur < b:
            break
    b = min(b, len(WORDS))
    seg = WORDS[a:b]
    if t > seg[-1]["e"] + 0.6 and b < len(WORDS) and t < WORDS[b]["s"]:
        return
    fixes = {"Quraish": "Quraisy", "bergile": "bergilir-gilir.", "-gile.": "", "Ramadhan,": "Ramadan,"}
    toks = [fixes.get(w["w"], w["w"]) for w in seg]
    if "" in toks:
        k = toks.index("")
        toks.pop(k); seg = seg[:k] + seg[k + 1:]
        if cur >= a + k:
            cur = max(a + k - 1, cur - 1)
        b -= 1
    f = font(F_BOLD, 38)
    space = 12
    widths = [f.getlength(x) for x in toks]
    # wrap into lines within safe width
    lines, line, lw = [], [], 0
    maxw = SX1 - SX0 - 40
    for i, wv in enumerate(widths):
        if line and lw + space + wv > maxw:
            lines.append(line); line, lw = [], 0
        line.append(i); lw += (space if lw else 0) + wv
    lines.append(line)
    y0 = 1400
    d = ImageDraw.Draw(canvas, "RGBA")
    tot_h = len(lines) * 52 + 20
    d.rounded_rectangle([SX0 + 20, y0 - 14, SX1 - 20, y0 - 14 + tot_h], radius=18, fill=(0, 0, 0, 120))
    for li, ln in enumerate(lines):
        lw = sum(widths[i] for i in ln) + space * (len(ln) - 1)
        x = CX - lw / 2
        for i in ln:
            gi = a + i
            col = GOLD if gi == cur else (WHITE if gi < cur else (200, 195, 185))
            d.text((x + 2, y0 + li * 52 + 3), toks[i], font=f, fill=(0, 0, 0, 160))
            d.text((x, y0 + li * 52), toks[i], font=f, fill=col + (255,))
            x += widths[i] + space


# ---------------------------------------------------------------- scenes
GRID_A = None


def dot_grid(n, cols, x0, y0, cell):
    return [(x0 + (i % cols) * cell, y0 + (i // cols) * cell) for i in range(n)]


DOTS313 = dot_grid(313, 27, CX - 13 * 26, 470, 26)        # 12 rows
DOTS1000 = dot_grid(1000, 50, CX - 24.5 * 16.5, 1010, 16.5)   # 20 rows


def scene1(c, t):  # 0 - 3.3  hook title
    a = fade_window(t, -1, 3.35, 0.01, 0.3)
    pop_text(c, t, 0.0, "KISAH", F_BOLD, 56, SAND, CX, 640, 3.35)
    pop_text(c, t, 0.6, "PERANG", F_BLACK, 132, WHITE, CX, 760, 3.35, glow=0)
    pop_text(c, t, 0.88, "BADAR", F_BLACK, 168, GOLD, CX, 910, 3.35, glow=18)
    if t > 1.36:
        p = prog(t, 1.36, 0.3) * clamp((3.35 - t) / 0.25)
        d = ImageDraw.Draw(c, "RGBA")
        w = 420 * ease_out(prog(t, 1.36, 0.4))
        d.rectangle([CX - w, 1012, CX + w, 1018], fill=GOLD + (int(255 * p),))
    pop_text(c, t, 2.02, "yang ramai tak tahu", F_SEMI, 46, WHITE, CX, 1080, 3.35)


def scene2(c, t):  # 3.38 - 9.8  313 vs 1000
    end = 9.85
    d = ImageDraw.Draw(c, "RGBA")
    pa = prog(t, 3.3, 0.3) * clamp((end - t) / 0.3)
    card(d, (SX0, 270, SX1, 790), pa)
    # counter 313
    n = int(313 * ease_out(prog(t, 3.38, 0.7)))
    if t >= 3.38:
        paste(c, text_img(str(n), F_BLACK, 120, GOLD, 14), CX - 170, 365, pa, 0.85 + 0.15 * ease_back(prog(t, 3.38, 0.3)))
        pop_text(c, t, 4.22, "orang", F_BOLD, 50, WHITE, CX + 120, 345, end)
        pop_text(c, t, 4.22, "tentera Islam", F_SEMI, 34, SAND, CX + 120, 400, end)
    shown = int(313 * ease_out(prog(t, 3.5, 1.2)))
    for i, (x, y) in enumerate(DOTS313[:shown]):
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=GOLD + (int(240 * pa),))
    pop_text(c, t, 5.06, "VS", F_BLACK, 70, RED, CX, 832, end, glow=10)
    # 1000
    pb = prog(t, 6.0, 0.3) * clamp((end - t) / 0.3)
    if t >= 6.0:
        card(d, (SX0, 875, SX1, 1350), pb, outline=RED)
        n2 = int(1000 * ease_out(prog(t, 6.22, 0.7)))
        paste(c, text_img("±" + f"{n2:,}".replace(",", "."), F_BLACK, 96, RED, 12), CX - 160, 945, pb,
              0.85 + 0.15 * ease_back(prog(t, 6.22, 0.3)))
        pop_text(c, t, 7.32, "tentera Quraisy", F_BOLD, 40, WHITE, CX + 170, 945, end)
        shown2 = int(1000 * ease_out(prog(t, 6.3, 1.4)))
        for (x, y) in DOTS1000[:shown2]:
            yy = 1020 + (y - 1010) * 0.72
            d.ellipse([x - 5, yy - 4.5, x + 5, yy + 4.5], fill=RED + (int(230 * pb),))
    if t >= 8.1:
        p = prog(t, 8.1, 0.3) * clamp((end - t) / 0.3)
        im = text_img("LENGKAP BERSENJATA", F_BLACK, 44, WHITE)
        w = im.width + 10
        d.rounded_rectangle([CX - w / 2, 1300 - 32, CX + w / 2, 1300 + 32], radius=14, fill=RED + (int(230 * p),))
        paste(c, im, CX, 1300, p, 0.8 + 0.2 * ease_back(prog(t, 8.1, 0.3)))


CAMELS = dot_grid(70, 10, CX - 4.5 * 76, 800, 66)


def scene3(c, t):  # 10.0 - 14.6  horses & camels
    end = 14.6
    d = ImageDraw.Draw(c, "RGBA")
    pa = prog(t, 9.9, 0.3) * clamp((end - t) / 0.3)
    card(d, (SX0, 280, SX1, 610), pa)
    pop_text(c, t, 10.0, "KUDA", F_BLACK, 70, SAND, CX - 265, 355, end)
    pop_text(c, t, 10.62, "CUMA 2 EKOR", F_BLACK, 70, WHITE, CX + 95, 355, end, glow=0)
    for k in range(2):
        p = prog(t, 10.62 + k * 0.15, 0.35)
        paste(c, emoji_img("🐎", 150), CX - 95 + k * 190, 505, p * pa, 0.5 + 0.5 * ease_back(p))
    pb = prog(t, 11.7, 0.3) * clamp((end - t) / 0.3)
    if t >= 11.7:
        card(d, (SX0, 645, SX1, 1350), pb)
        pop_text(c, t, 11.82, "±70 ekor unta", F_BLACK, 62, GOLD, CX, 725, end, glow=10)
        cam = emoji_img("🐪", 60)
        for i, (x, y) in enumerate(CAMELS):
            p = prog(t, 11.9 + i * 0.012, 0.25)
            # 'bergilir-gilir' — highlight sweeps through the herd
            hl = 0.0
            if t > 12.88:
                ph = ((t - 12.88) * 2.2 - (i // 10) * 0.35) % 3.0
                hl = max(0.0, 1 - abs(ph - 0.5) * 2.5)
            if hl > 0:
                d.rounded_rectangle([x - 32, y + 22, x + 32, y + 30], radius=4, fill=GOLD + (int(230 * hl * pb),))
            paste(c, cam, x, y - 4 * hl, p * pb, 1 + 0.15 * hl)
        if t >= 12.88:
            p = prog(t, 12.88, 0.3) * clamp((end - t) / 0.3)
            im = text_img("DITUNGGANG BERGILIR-GILIR", F_BLACK, 40, NAVY)
            w = im.width
            d.rounded_rectangle([CX - w / 2, 1290 - 32, CX + w / 2, 1290 + 32], radius=14, fill=GOLD + (int(240 * p),))
            paste(c, im, CX, 1290, p, 0.8 + 0.2 * ease_back(prog(t, 12.88, 0.3)))


def scene4(c, t):  # 14.7 - 20.75  17 Ramadan, Badar, led by the Prophet
    end = 20.75
    d = ImageDraw.Draw(c, "RGBA")
    pa = prog(t, 14.6, 0.3) * clamp((end - t) / 0.3)
    # calendar card
    if t >= 14.7:
        card(d, (CX - 250, 280, CX + 250, 640), pa)
        d.rounded_rectangle([CX - 250, 280, CX + 250, 360], radius=28, fill=RED + (int(230 * pa),))
        paste(c, text_img("RAMADAN", F_BLACK, 46, WHITE), CX, 320, pa)
        n = int(1 + 16 * ease_out(prog(t, 15.44, 0.5))) if t >= 15.44 else 1
        if t >= 15.1:
            paste(c, text_img(str(n), F_BLACK, 170, WHITE, 0), CX, 485, pa * prog(t, 15.1, 0.2),
                  0.85 + 0.15 * ease_back(prog(t, 15.44, 0.3)))
        pop_text(c, t, 16.02, "Tahun 2 Hijrah · 624 Masihi", F_SEMI, 34, SAND, CX, 600, end)
    # stylised map
    if t >= 17.0:
        pm = prog(t, 17.0, 0.3) * clamp((end - t) / 0.3)
        card(d, (SX0, 680, SX1, 1180), pm)
        # coastline (Laut Merah) on the left
        coast = [(SX0 + 20, 700), (150, 800), (130, 900), (190, 1010), (170, 1160)]
        d.polygon([(SX0 + 4, 684)] + coast + [(SX0 + 4, 1176)], fill=(40, 70, 110, int(200 * pm)))
        d.line(coast, fill=(120, 170, 220, int(255 * pm)), width=4)
        paste(c, text_img("Laut Merah", F_SEMI, 26, (170, 205, 240)), 150, 1135, pm)
        med, bad = (760, 790), (300, 1010)
        dp = ease_out(prog(t, 17.18, 0.9))
        # dashed route
        steps = 28
        for k in range(int(steps * dp)):
            if k % 2 == 0:
                a0, a1 = k / steps, (k + 1) / steps
                p0 = (med[0] + (bad[0] - med[0]) * a0, med[1] + (bad[1] - med[1]) * a0)
                p1 = (med[0] + (bad[0] - med[0]) * a1, med[1] + (bad[1] - med[1]) * a1)
                d.line([p0, p1], fill=GOLD + (int(255 * pm),), width=6)
        d.ellipse([med[0] - 14, med[1] - 14, med[0] + 14, med[1] + 14], fill=WHITE + (int(255 * pm),))
        paste(c, text_img("Madinah", F_BOLD, 38, WHITE), med[0] + 10, med[1] - 50, pm)
        pb = prog(t, 17.48, 0.35)
        if pb > 0:
            r = 18 + 10 * math.sin(t * 6)
            d.ellipse([bad[0] - r - 14, bad[1] - r - 14, bad[0] + r + 14, bad[1] + r + 14], outline=GOLD + (int(200 * pm * pb),), width=4)
            d.ellipse([bad[0] - 16, bad[1] - 16, bad[0] + 16, bad[1] + 16], fill=GOLD + (int(255 * pm * pb),))
            paste(c, text_img("BADAR", F_BLACK, 64, GOLD, 10), bad[0] + 150, bad[1] + 10, pm * pb, 0.7 + 0.3 * ease_back(pb))
        paste(c, text_img("ilustrasi peta, bukan skala", F_SEMI, 22, (190, 185, 175)), CX + 230, 1155, pm)
    # small army, led by the Prophet
    pop_text(c, t, 18.38, "PASUKAN KECIL", F_BLACK, 58, WHITE, CX, 1240, end)
    pop_text(c, t, 19.3, "dipimpin Rasulullah SAW", F_BOLD, 44, GOLD, CX, 1310, end)


def scene5(c, t):  # 20.78 - end  victory
    d = ImageDraw.Draw(c, "RGBA")
    p = prog(t, 20.7, 0.6)
    # light rays from the horizon
    if p > 0:
        rays = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rays)
        ox, oy = CX, 1300
        for k in range(16):
            ang = -math.pi + (k + 0.5) * math.pi / 16 + 0.04 * math.sin(t + k)
            a2 = ang + 0.06
            L = 1900
            rd.polygon([(ox, oy), (ox + L * math.cos(ang), oy + L * math.sin(ang)), (ox + L * math.cos(a2), oy + L * math.sin(a2))],
                       fill=(255, 210, 130, int(46 * p)))
        rays = rays.filter(ImageFilter.GaussianBlur(10))
        c.alpha_composite(rays)
    pop_text(c, t, 20.78, "inilah yang mencipta", F_SEMI, 46, WHITE, CX, 560)
    pop_text(c, t, 21.7, "KEMENANGAN", F_BLACK, 120, GOLD, CX, 700, glow=22)
    pop_text(c, t, 22.22, "PALING", F_BLACK, 84, WHITE, CX, 840)
    pop_text(c, t, 22.78, "BERSEJARAH", F_BLACK, 104, WHITE, CX, 950, glow=0)
    if t > 23.58:
        q = prog(t, 23.58, 0.35)
        w = 330 * ease_out(q)
        d.rectangle([CX - w, 1040, CX + w, 1046], fill=GOLD + (int(255 * q),))
    pop_text(c, t, 23.58, "DALAM ISLAM", F_BLACK, 76, GOLD, CX, 1110, glow=12)


def frame(i):
    t = i / FPS
    dark = 0.35 if t > 3.3 else 0.15 * clamp(t / 3.3)
    if t > 20.7:
        dark = 0.35 * (1 - prog(t, 20.7, 0.8)) + 0.12
    # gentle camera push-in on the background
    bg = background(t, dark).convert("RGBA")
    z = 1 + 0.03 * (t / DUR)
    if z > 1.001:
        bw, bh = int(W * z), int(H * z)
        bg = bg.resize((bw, bh), Image.BILINEAR).crop(((bw - W) // 2, (bh - H) // 2, (bw - W) // 2 + W, (bh - H) // 2 + H))
    c = bg
    if t < 3.4:
        scene1(c, t)
    if 3.3 <= t < 9.9:
        scene2(c, t)
    if 9.9 <= t < 14.65:
        scene3(c, t)
    if 14.6 <= t < 20.8:
        scene4(c, t)
    if t >= 20.7:
        scene5(c, t)
    caption(c, t)
    return c.convert("RGB").tobytes()


if __name__ == "__main__":
    n = int(round(DUR * FPS))
    if len(sys.argv) > 3:  # preview stills
        for tt in sys.argv[3].split(","):
            i = int(float(tt) * FPS)
            Image.frombytes("RGB", (W, H), frame(i)).save(f"still_{tt}.png")
        sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                           "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for k, buf in enumerate(pool.imap(frame, range(n), chunksize=4)):
            ff.stdin.write(buf)
            if k % 150 == 0:
                print("frame", k, "/", n, flush=True)
    ff.stdin.close(); ff.wait()
    print("done", OUT)
