#!/usr/bin/env python3
"""Tudung Berdagu Samir Ribbed - 4-video preview renderer.

1080x1920, 30 fps, 600 frames, shared VO master. One full-screen image layer at a time
(no PIP / split / floating windows). Overlays: typography, thin pointers, size chart, CTA.

usage: render.py <video_id 1-4> <source_image> <vo_wav> <font_dir> <out.mp4>
"""
import math, subprocess, sys
from functools import lru_cache

import cairo
import numpy as np
from PIL import Image, ImageFilter, ImageFont, ImageDraw

W, H, FPS, N = 1080, 1920, 30, 600
SAFE_L, SAFE_R, SAFE_T, SAFE_B = 80, 1080 - 180, 180, 1920 - 320

CHAR = (34, 34, 34); WARM = (250, 247, 240); YEL = (242, 194, 48); GOLD = (206, 160, 38)
GREY = (118, 112, 104); CREAM = (245, 240, 230)

# key points in the product photo (source px)
P_HEADTOP = (290, 20); P_FACE = (285, 195); P_CHIN = (300, 312); P_TEX = (255, 660)

SIZES = [("M", "17 inci"), ("L", "19 inci"), ("XL", "21 inci")]
FOOT = "Dari dagu ke bawah · ±1–2 cm"

# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def e_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def e_io(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def lerp(a, b, t): return a + (b - a) * t

# ---------------------------------------------------------------- fonts / text
FONT_DIR = None
FONTS = {
    "pjs": ("PJS.ttf", True), "inter": ("Inter-{w}.otf", False),
}
INTER_W = {500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold"}

@lru_cache(None)
def font(fam, size, weight):
    if fam == "pjs":
        f = ImageFont.truetype(f"{FONT_DIR}/PJS.ttf", size)
        f.set_variation_by_axes([weight])
        return f
    return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{INTER_W[weight]}.otf", size)

def text_w(fam, size, weight, s, track=0):
    f = font(fam, size, weight)
    return f.getlength(s) + track * max(0, len(s) - 1)

@lru_cache(None)
def text_layer(lines, fam, size, weight, color, shadow=False, align="left", lh=1.18,
               track=0, hl=None):
    """lines: tuple of str. hl: word to put on a yellow highlighter bar (drawn dark).
    Returns (cairo surface, width, height, pad)."""
    f = font(fam, size, weight)
    asc, desc = f.getmetrics()
    lhpx = int(size * lh)
    widths = [text_w(fam, size, weight, l, track) for l in lines]
    tw = int(max(widths)) + 4
    th = lhpx * (len(lines) - 1) + asc + desc
    pad = 24
    img = Image.new("RGBA", (tw + 2 * pad, th + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def draw_line(dd, y, line, w, col, only_bar=False):
        x = pad + (0 if align == "left" else (tw - w) / 2 if align == "center" else tw - w)
        words = line.split(" ")
        for i, wd in enumerate(words):
            token = wd + (" " if i < len(words) - 1 else "")
            ww = text_w(fam, size, weight, wd, track)
            is_hl = hl is not None and wd.strip("?!.,") in hl.split("|")
            if only_bar and is_hl:
                dd.rounded_rectangle([x - 10, y + asc * 0.18, x + ww + 10, y + asc + desc * 0.55],
                                     radius=6, fill=YEL + (255,))
            if not only_bar:
                c = CHAR if is_hl else col
                if track:
                    cx = x
                    for ch in wd:
                        dd.text((cx, y), ch, font=f, fill=c + (255,))
                        cx += f.getlength(ch) + track
                else:
                    dd.text((x, y), wd, font=f, fill=c + (255,))
            x += text_w(fam, size, weight, token, track)

    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        for i, l in enumerate(lines):
            draw_line(sd, pad + i * lhpx + 2, l, widths[i], (0, 0, 0))
        a = sh.split()[3].filter(ImageFilter.GaussianBlur(7)).point(lambda v: int(v * .42))
        img = Image.merge("RGBA", (*Image.new("RGB", img.size, (0, 0, 0)).split(), a))
        d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        draw_line(d, pad + i * lhpx, l, widths[i], color, only_bar=True)
    for i, l in enumerate(lines):
        draw_line(d, pad + i * lhpx, l, widths[i], color)
    return pil_to_surface(img), tw, th, pad

_KEEP = []

def pil_to_surface(img):
    a = np.asarray(img).astype(np.float32)
    al = a[..., 3:4] / 255.0
    pm = np.empty(a.shape[:2] + (4,), np.uint8)
    pm[..., 0] = (a[..., 2] * al[..., 0]).astype(np.uint8)
    pm[..., 1] = (a[..., 1] * al[..., 0]).astype(np.uint8)
    pm[..., 2] = (a[..., 0] * al[..., 0]).astype(np.uint8)
    pm[..., 3] = a[..., 3].astype(np.uint8)
    h, w = pm.shape[:2]
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, w)
    buf = np.zeros((h, stride // 4, 4), np.uint8); buf[:, :w] = pm
    surf = cairo.ImageSurface.create_for_data(memoryview(buf), cairo.FORMAT_ARGB32, w, h, stride)
    _KEEP.append(buf)
    return surf

def put_text(ctx, lines, x, y, fam, size, weight, color, alpha=1.0, shadow=False, align="left",
             dy=0.0, track=0, hl=None, scale=1.0, lh=1.18):
    """(x,y) = top-left of text box (align left) or top-centre (align center)."""
    if alpha <= 0.003: return 0, 0
    surf, tw, th, pad = text_layer(tuple(lines), fam, size, weight, color, shadow, align, lh, track, hl)
    ox = x if align == "left" else x - tw / 2
    ctx.save()
    if scale != 1.0:
        cx, cy = ox + tw / 2, y + dy + th / 2
        ctx.translate(cx, cy); ctx.scale(scale, scale); ctx.translate(-cx, -cy)
    ctx.set_source_surface(surf, ox - pad, y + dy - pad)
    ctx.paint_with_alpha(alpha)
    ctx.restore()
    return tw, th

# ---------------------------------------------------------------- background / framing
class Framing:
    def __init__(self, s, src, dst):
        self.s, self.src, self.dst = s, src, dst
    def lerp(self, o, t):
        return Framing(lerp(self.s, o.s, t), (lerp(self.src[0], o.src[0], t), lerp(self.src[1], o.src[1], t)),
                       (lerp(self.dst[0], o.dst[0], t), lerp(self.dst[1], o.dst[1], t)))
    def map(self, p):
        return ((p[0] - self.src[0]) * self.s + self.dst[0], (p[1] - self.src[1]) * self.s + self.dst[1])

def F(s, src, dst): return Framing(s, src, dst)

PADX, PADT, PADB, UPS = 520, 520, 220, 2

def build_canvas(path):
    src = Image.open(path).convert("RGB").crop((0, 0, 655, 1155))
    a = np.asarray(src).astype(np.float32)
    hgt, wid = a.shape[:2]
    m = np.ones((hgt, wid), np.float32)
    fx = np.clip(np.arange(wid) / 50.0, 0, 1); m *= fx[None, :]           # left feather
    fy = np.clip((hgt - 1 - np.arange(hgt)) / 90.0, 0, 1); m *= fy[:, None]  # bottom feather
    a = a * m[..., None] + 254 * (1 - m[..., None])
    canvas = Image.new("RGB", (wid + 2 * PADX, hgt + PADT + PADB), (254, 254, 254))
    canvas.paste(Image.fromarray(a.astype(np.uint8)), (PADX, PADT))
    canvas = canvas.resize((canvas.width * UPS, canvas.height * UPS), Image.LANCZOS)
    return canvas.filter(ImageFilter.UnsharpMask(radius=2.2, percent=70, threshold=2))

def render_bg(canvas, fr):
    s = fr.s / UPS
    a = 1 / s
    c = (fr.src[0] + PADX) * UPS - fr.dst[0] / s
    f = (fr.src[1] + PADT) * UPS - fr.dst[1] / s
    im = canvas.transform((W, H), Image.AFFINE, (a, 0, c, 0, a, f), resample=Image.BICUBIC,
                          fillcolor=(254, 254, 254))
    return np.asarray(im).astype(np.float32)

def grade(arr, kind):
    if kind == "editorial":
        l = arr.mean(axis=2, keepdims=True); arr = l + (arr - l) * 0.86
    elif kind == "demo":
        arr = (arr - 128) * 1.06 + 128
    elif kind == "warm":
        arr = arr * np.array([1.025, 1.0, 0.962], np.float32) + np.array([3, 1, 0], np.float32)
    elif kind == "crisp":
        arr = (arr - 128) * 1.035 + 128
    return np.clip(arr, 0, 255)

class Shot:
    def __init__(self, t0, t1, a, b=None, trans="cut", d=0.0, punch=0.0, ease=e_io):
        self.t0, self.t1, self.a, self.b = t0, t1, a, b or a
        self.trans, self.d, self.punch, self.ease = trans, d, punch, ease
    def framing(self, t):
        u = (t - self.t0) / (self.t1 - self.t0)
        fr = self.a.lerp(self.b, self.ease(clamp(u, -0.3, 1.3)))
        if self.punch:
            k = 1 + self.punch * (1 - e_out((t - self.t0) / 0.32))
            fr = Framing(fr.s * k, fr.src, fr.dst)
        return fr

def active_framing(shots, t):
    for i, sh in enumerate(shots):
        if sh.t0 <= t < sh.t1 or (i == len(shots) - 1 and t >= sh.t0):
            return i, sh.framing(t)
    return len(shots) - 1, shots[-1].framing(t)

# ---------------------------------------------------------------- overlay primitives
def env(t, t_in, t_out=99.0, fi=0.28, fo=0.22):
    if t < t_in or t >= t_out: return 0.0
    a = e_out((t - t_in) / fi)
    if t_out < 99: a *= clamp((t_out - t) / fo)
    return a

def rgb(c, a=1.0): return (c[0] / 255, c[1] / 255, c[2] / 255, a)

def polyline_partial(pts, frac):
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum(seg); want = total * frac; out = [pts[0]]
    for i, L in enumerate(seg):
        if want >= L: out.append(pts[i + 1]); want -= L
        else:
            t = want / L if L else 0
            out.append((lerp(pts[i][0], pts[i + 1][0], t), lerp(pts[i][1], pts[i + 1][1], t))); break
    return out

def stroke_shadow(ctx, draw, width, color, alpha, shadow):
    if shadow:
        ctx.save(); ctx.translate(0, 1.5); draw()
        ctx.set_source_rgba(0, 0, 0, 0.28 * alpha); ctx.set_line_width(width + 2.5); ctx.stroke(); ctx.restore()
    draw(); ctx.set_source_rgba(*rgb(color, alpha)); ctx.set_line_width(width); ctx.stroke()

def pointer(ctx, pts, t, t_in, t_out, color=WARM, width=3.0, arrow=True, shadow=True, dur=0.38):
    a = env(t, t_in, t_out, fi=0.12)
    if a <= 0: return
    frac = e_out((t - t_in) / dur)
    pp = polyline_partial(pts, frac)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)

    def path():
        ctx.move_to(*pp[0])
        for p in pp[1:]: ctx.line_to(*p)
    stroke_shadow(ctx, path, width, color, a, shadow)
    if arrow and frac > 0.92:
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        ang = math.atan2(y1 - y0, x1 - x0); L = 16; sp = 0.48
        def head():
            ctx.move_to(x1 - L * math.cos(ang - sp), y1 - L * math.sin(ang - sp)); ctx.line_to(x1, y1)
            ctx.line_to(x1 - L * math.cos(ang + sp), y1 - L * math.sin(ang + sp))
        stroke_shadow(ctx, head, width, color, a * e_out((frac - .92) / .08), shadow)

def underline(ctx, x0, x1, y, t, t_in, t_out, color, width=4, from_center=False, shadow=False, dur=0.4):
    a = env(t, t_in, t_out, fi=0.1)
    if a <= 0: return
    p = e_out((t - t_in) / dur)
    if from_center:
        c = (x0 + x1) / 2; xa, xb = c - (c - x0) * p, c + (x1 - c) * p
    else:
        xa, xb = x0, lerp(x0, x1, p)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    def path(): ctx.move_to(xa, y); ctx.line_to(xb, y)
    stroke_shadow(ctx, path, width, color, a, shadow)

def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()

def outline_box(ctx, cx, cy, w, h, t, t_in, t_out, color=WARM, width=2.5):
    a = env(t, t_in, t_out, fi=0.2)
    if a <= 0: return
    k = 1.08 - 0.08 * e_out((t - t_in) / 0.35)
    ww, hh = w * k, h * k
    def path(): rrect(ctx, cx - ww / 2, cy - hh / 2, ww, hh, 16)
    stroke_shadow(ctx, path, width, color, a, True)

def panel(ctx, x, y, w, h, color, alpha, r=20):
    rrect(ctx, x, y, w, h, r); ctx.set_source_rgba(*rgb(color, alpha)); ctx.fill()

def down_arrow(ctx, x, y0, y1, t, t_in, color, width=3, shadow=False):
    a = env(t, t_in, fi=0.2)
    if a <= 0: return
    bob = 6 * math.sin(max(0, t - t_in - 0.5) * 2 * math.pi * 0.9) * clamp(t - t_in - 0.5)
    pointer(ctx, [(x, y0 + bob), (x, y1 + bob)], t, t_in, 99, color, width, True, shadow, dur=0.35)

# ---------------------------------------------------------------- timeline helpers
T_HOOK, T_PROD, T_DAGU_S, T_DAGU, T_MUKA, T_TEX, T_SARUNG, T_CHART, T_SEMAK, T_CTA, T_BEG = \
    0.0, 1.92, 4.54, 4.94, 6.72, 10.0, 12.8, 14.4, 14.84, 16.6, 16.88

def caption(ctx, t, t_in, t_out, lines, x, y, fam, size=48, weight=700, color=CHAR, shadow=False,
            align="left", hl=None, slide=14):
    a = env(t, t_in, t_out)
    put_text(ctx, lines, x, y, fam, size, weight, color, a, shadow, align, dy=(1 - a) * slide, hl=hl)

# ---------------------------------------------------------------- size-chart layouts
def chart_vertical(ctx, t, x, y, fam, dark=False, w=None, title=True):
    """Two-column table: SAIZ | PANJANG DEPAN. Returns (w, h)."""
    a = env(t, T_CHART, fi=0.35)
    fg = WARM if dark else CHAR; sub = (205, 200, 190) if dark else GREY
    pad = 30
    col2 = "PANJANG DEPAN"
    inner = max(text_w("inter", 28, 500, FOOT), 120 + text_w("inter", 26, 600, col2) + 40)
    w = w or int(inner + 2 * pad)
    h = (44 if title else 0) + 46 + 3 * 60 + 56 + pad
    ctx.push_group()
    panel(ctx, x, y, w, h, (26, 26, 26) if dark else CREAM, 0.86 if dark else 0.94)
    yy = y + pad - 6
    if title:
        put_text(ctx, ["PILIH SAIZ"], x + pad, yy, fam, 30, 800, YEL if dark else CHAR, track=2)
        yy += 44
    put_text(ctx, ["SAIZ"], x + pad, yy, "inter", 26, 600, sub)
    put_text(ctx, [col2], x + pad + 120, yy, "inter", 26, 600, sub)
    yy += 42
    for i, (sz, v) in enumerate(SIZES):
        ra = e_out((t - T_CHART - 0.12 - i * 0.1) / 0.3)
        ctx.set_source_rgba(*rgb(fg, 0.22)); ctx.set_line_width(1.5)
        ctx.move_to(x + pad, yy + 0.5); ctx.line_to(x + w - pad, yy + 0.5); ctx.stroke()
        put_text(ctx, [sz], x + pad, yy + 10, fam, 40, 800, fg, ra, dy=(1 - ra) * 8)
        put_text(ctx, [v], x + pad + 120, yy + 10, fam, 40, 700, fg, ra, dy=(1 - ra) * 8)
        yy += 60
    ctx.set_source_rgba(*rgb(fg, 0.22)); ctx.move_to(x + pad, yy + .5); ctx.line_to(x + w - pad, yy + .5); ctx.stroke()
    put_text(ctx, [FOOT], x + pad, yy + 14, "inter", 28, 500, sub)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(a)
    return w, h

def chart_inline(ctx, t, cx, y, fam):
    """Panel-less horizontal layout over clean background."""
    a = env(t, T_CHART, fi=0.35)
    put_text(ctx, ["PILIHAN SAIZ"], cx, y, "inter", 28, 700, GREY, a, align="center", track=3)
    xs = [cx - 260, cx, cx + 260]
    for i, (sz, v) in enumerate(SIZES):
        ra = a * e_out((t - T_CHART - 0.15 - i * 0.12) / 0.35)
        put_text(ctx, [sz], xs[i], y + 52, fam, 44, 800, CHAR, ra, align="center", dy=(1 - ra) * 10)
        put_text(ctx, [v], xs[i], y + 112, fam, 38, 600, CHAR, ra, align="center", dy=(1 - ra) * 10)
    ctx.set_source_rgba(*rgb(CHAR, 0.25 * a)); ctx.set_line_width(1.5)
    for xd in (cx - 130, cx + 130):
        ctx.move_to(xd + .5, y + 60); ctx.line_to(xd + .5, y + 160); ctx.stroke()
    put_text(ctx, ["Panjang depan dari dagu · ±1–2 cm"], cx, y + 186, "inter", 28, 500, GREY, a, align="center")

def chart_horizontal_panel(ctx, t, x, y, w, fam):
    """White panel, sizes across: rows SAIZ / DEPAN. Returns h (CTA area is added by caller)."""
    pad = 32; colx = [x + pad, x + pad + 200, x + pad + 360, x + pad + 520]
    yy = y + pad - 4
    put_text(ctx, ["SAIZ"], colx[0], yy + 8, "inter", 28, 600, GREY)
    for i, (sz, _) in enumerate(SIZES):
        put_text(ctx, [sz], colx[i + 1], yy, fam, 44, 800, CHAR)
    yy += 66
    ctx.set_source_rgba(*rgb(CHAR, .2)); ctx.set_line_width(1.5)
    ctx.move_to(x + pad, yy + .5); ctx.line_to(x + w - pad, yy + .5); ctx.stroke()
    yy += 14
    put_text(ctx, ["DEPAN"], colx[0], yy + 8, "inter", 28, 600, GREY)
    for i, (_, v) in enumerate(SIZES):
        put_text(ctx, [v.replace(" inci", "″")], colx[i + 1], yy, fam, 42, 700, CHAR)
    yy += 62
    put_text(ctx, ["Inci · dari dagu ke bawah · ±1–2 cm"], x + pad, yy, "inter", 28, 500, GREY)
    return yy + 40 - y

# ---------------------------------------------------------------- the four videos
def video_config(vid):
    if vid == 1:   # PREMIUM EDITORIAL
        shots = [
            Shot(0.00, 1.92, F(1.66, P_HEADTOP, (560, 560)), F(1.71, P_HEADTOP, (560, 560))),
            Shot(1.92, 4.50, F(1.90, P_FACE, (560, 720)), F(1.95, P_FACE, (560, 720))),
            Shot(4.50, 6.70, F(2.70, P_CHIN, (620, 1080)), F(2.76, P_CHIN, (620, 1080))),
            Shot(6.70, 9.80, F(2.30, P_FACE, (540, 880)), F(2.40, P_FACE, (540, 880))),
            Shot(9.80, 12.60, F(2.60, P_TEX, (260, 960)), F(2.66, P_TEX, (260, 960))),
            Shot(12.60, 14.40, F(1.90, P_CHIN, (540, 920)), F(1.94, P_CHIN, (540, 920))),
            Shot(14.40, 20.0, F(1.45, P_HEADTOP, (620, 250)), F(1.49, P_HEADTOP, (620, 250))),
        ]
        def ov(ctx, t, fr, si):
            caption(ctx, t, 0.05, 1.92, ["Nak muka nampak", "lebih kecil?"], SAFE_L, 200, "pjs", 66, 800)
            caption(ctx, t, 2.05, 4.50, ["Berdagu Samir Ribbed"], SAFE_L, 210, "pjs", 48, 700)
            if si == 2:
                tx, ty = fr.map(P_CHIN)
                caption(ctx, t, T_DAGU - 0.1, 6.60, ["Dagu", "Terbentuk"], SAFE_L, ty - 140, "pjs", 38, 700, slide=0)
                pointer(ctx, [(SAFE_L, ty - 22), (tx - 70, ty - 22), (tx - 14, ty)], t, T_DAGU, 6.62, CHAR, 3, shadow=False)
            caption(ctx, t, 6.85, 9.80, ["Muka Nampak Kecil"], SAFE_L, 210, "pjs", 50, 800)
            caption(ctx, t, 10.0, 12.60, ["Ribbed Elegan"], SAFE_L, 1430, "pjs", 50, 800, WARM, shadow=True)
            caption(ctx, t, 12.8, 14.40, ["Sarung Terus Siap"], SAFE_L, 210, "pjs", 50, 800)
            if t >= T_CHART:
                chart_vertical(ctx, t, SAFE_L, 1030, "pjs", dark=False)
                a = env(t, T_CTA, fi=0.3)
                put_text(ctx, ["KLIK BEG KUNING"], SAFE_L, 1440, "pjs", 54, 800, CHAR, a, dy=(1 - a) * 12)
                w = text_w("pjs", 54, 800, "KLIK BEG KUNING")
                underline(ctx, SAFE_L, SAFE_L + w, 1514, t, T_BEG, 99, YEL, 6)
                down_arrow(ctx, SAFE_L + w + 34, 1452, 1528, t, T_BEG, CHAR, 3)
        return shots, ov, "editorial"

    if vid == 2:   # MODERN PRODUCT DEMONSTRATION
        shots = [
            Shot(0.00, 1.92, F(2.60, P_CHIN, (540, 900)), F(1.70, P_HEADTOP, (540, 330)), ease=e_out),
            Shot(1.92, 4.50, F(2.00, (300, 420), (540, 1000)), F(2.05, (300, 250), (540, 1000))),
            Shot(4.50, 6.70, F(2.60, P_CHIN, (540, 1000)), F(2.78, P_CHIN, (540, 1000))),
            Shot(6.70, 9.80, F(2.00, P_FACE, (540, 840)), F(2.35, P_FACE, (540, 840))),
            Shot(9.80, 12.60, F(2.70, (200, 640), (540, 960)), F(2.70, (330, 700), (540, 960))),
            Shot(12.60, 14.40, F(2.40, P_CHIN, (540, 760)), F(1.70, P_CHIN, (540, 760)), ease=e_out),
            Shot(14.40, 20.0, F(1.50, P_HEADTOP, (420, 290)), F(1.54, P_HEADTOP, (420, 290))),
        ]
        def ov(ctx, t, fr, si):
            caption(ctx, t, 0.05, 1.92, ["Nak muka nampak", "lebih kecil?"], 540, 1445, "inter", 64, 800,
                    WARM, True, "center")
            caption(ctx, t, 2.05, 4.50, ["Berdagu Samir Ribbed"], 540, 1420, "inter", 48, 700, WARM, True, "center")
            if si == 2:
                tx, ty = fr.map(P_CHIN)
                caption(ctx, t, T_DAGU - 0.1, 6.60, ["Siap Terbentuk"], 330, 1360, "inter", 38, 700, WARM, True,
                        "center", slide=0)
                pointer(ctx, [(330, 1346), (tx - 8, ty + 26)], t, T_DAGU, 6.62, WARM, 3)
            caption(ctx, t, 6.85, 9.80, ["Muka Nampak Kecil"], 330, 1460, "inter", 50, 800, WARM, True, "center")
            caption(ctx, t, 10.0, 12.60, ["Tekstur Ribbed"], 540, 1440, "inter", 50, 800, WARM, True, "center")
            caption(ctx, t, 12.8, 14.40, ["Sarung Terus Siap"], 540, 1440, "inter", 50, 800, WARM, True, "center")
            if t >= T_CHART:
                px, py = 440, 980
                pw, ph = chart_vertical(ctx, t, px, py, "inter", dark=True, w=SAFE_R - 440)
                a = env(t, T_CTA, fi=0.3)
                # CTA continues the same dark panel downward (one information panel)
                ctx.push_group()
                panel(ctx, px, py + ph - 20, pw, 170, (26, 26, 26), 0.86)
                ctx.pop_group_to_source(); ctx.paint_with_alpha(a)
                put_text(ctx, ["KLIK"], px + 30, py + ph - 4, "inter", 50, 800, WARM, a, dy=(1 - a) * 10, lh=1.0)
                put_text(ctx, ["BEG KUNING"], px + 30, py + ph + 56, "inter", 50, 800, YEL, a, dy=(1 - a) * 10)
                down_arrow(ctx, px + pw - 44, py + ph + 10, py + ph + 112, t, T_BEG, YEL, 3)
        return shots, ov, "demo"

    if vid == 3:   # CLEAN FASHION COMMERCIAL
        X = dict(trans="fade", d=0.27)
        shots = [
            Shot(0.00, 1.92, F(1.55, P_HEADTOP, (540, 700)), F(1.63, P_HEADTOP, (540, 690))),
            Shot(1.92, 4.50, F(2.10, P_FACE, (520, 760)), F(2.16, P_FACE, (560, 760)), **X),
            Shot(4.50, 6.70, F(2.80, P_CHIN, (540, 960)), F(2.88, P_CHIN, (540, 960)), **X),
            Shot(6.70, 9.80, F(2.00, P_FACE, (540, 900)), F(2.10, P_FACE, (540, 900)), **X),
            Shot(9.80, 12.60, F(2.50, (260, 600), (540, 960)), F(2.50, (260, 700), (540, 960)), **X),
            Shot(12.60, 14.40, F(1.80, P_CHIN, (540, 1000)), F(1.84, P_CHIN, (540, 1000)), **X),
            Shot(14.40, 20.0, F(1.40, P_HEADTOP, (540, 790)), F(1.43, P_HEADTOP, (540, 790)), **X),
        ]
        def ov(ctx, t, fr, si):
            a = env(t, 0.1, 1.92, fi=0.4)
            put_text(ctx, ["Muka nampak", "lebih kecil"], 540, 240, "pjs", 64, 800, CHAR, a, align="center",
                     dy=(1 - a) * 10)
            w2 = text_w("pjs", 64, 800, "lebih kecil")
            underline(ctx, 540 - w2 / 2, 540 + w2 / 2, 410, t, 0.55, 1.92, GOLD, 4, from_center=True)
            caption(ctx, t, 2.15, 4.50, ["Berdagu Samir Ribbed"], 540, 290, "pjs", 46, 700, CHAR, align="center", slide=8)
            if si == 2:
                tx, ty = fr.map(P_CHIN)
                underline(ctx, tx - 85, tx + 85, ty + 36, t, T_DAGU, 6.55, WARM, 3, from_center=True, shadow=True)
                caption(ctx, t, T_DAGU + 0.15, 6.55, ["Dagu Terbentuk"], tx, ty + 62, "pjs", 38, 700, WARM, True,
                        "center", slide=6)
            caption(ctx, t, 6.95, 9.80, ["Muka Nampak Kecil"], 540, 300, "pjs", 48, 700, CHAR, align="center", slide=8)
            caption(ctx, t, 10.1, 12.60, ["Tekstur Ribbed"], 540, 1440, "pjs", 48, 700, WARM, True, "center", slide=8)
            caption(ctx, t, 12.9, 14.40, ["Sarung Terus Siap"], 540, 300, "pjs", 48, 700, CHAR, align="center", slide=8)
            if t >= T_CHART:
                chart_inline(ctx, t, 490, 220, "pjs")
                a = env(t, T_CTA, fi=0.4)
                put_text(ctx, ["KLIK BEG KUNING"], 540, 1522, "pjs", 50, 800, WARM, a, True, "center", dy=(1 - a) * 8)
                w = text_w("pjs", 50, 800, "KLIK BEG KUNING")
                underline(ctx, 540 - w / 2, 540 + w / 2, 1594, t, T_BEG, 99, WARM, 3, from_center=True, shadow=True)
        return shots, ov, "warm"

    if vid == 4:   # HIGH-RETENTION MINIMAL COMMERCIAL
        P = dict(punch=0.14)
        shots = [
            Shot(0.00, 0.95, F(2.70, P_CHIN, (540, 960)), **P),
            Shot(0.95, 1.92, F(2.20, P_FACE, (540, 800)), **P),
            Shot(1.92, 3.00, F(1.60, P_HEADTOP, (540, 420)), **P),
            Shot(3.00, 4.50, F(2.00, (300, 400), (540, 960)), F(2.05, (300, 380), (540, 960)), **P),
            Shot(4.50, 6.70, F(2.90, P_CHIN, (560, 1000)), F(2.96, P_CHIN, (560, 1000)), **P),
            Shot(6.70, 8.20, F(2.40, P_FACE, (540, 820)), **P),
            Shot(8.20, 9.80, F(1.75, P_HEADTOP, (540, 360)), **P),
            Shot(9.80, 11.20, F(2.80, (240, 620), (400, 960)), **P),
            Shot(11.20, 12.60, F(2.60, (330, 760), (420, 960)), **P),
            Shot(12.60, 14.40, F(1.90, P_CHIN, (540, 900)), **P),
            Shot(14.40, 20.0, F(1.50, P_HEADTOP, (540, 220)), F(1.52, P_HEADTOP, (540, 220)), punch=0.06),
        ]
        def ov(ctx, t, fr, si):
            caption(ctx, t, 0.0, 1.92, ["Muka nampak", "lebih KECIL?"], 540, 1180, "inter", 68, 800, WARM,
                    True, "center", hl="KECIL", slide=0)
            caption(ctx, t, 2.0, 4.50, ["Berdagu Samir Ribbed"], 540, 1400, "inter", 50, 800, WARM, True, align="center", slide=0)
            if si == 4:
                tx, ty = fr.map(P_CHIN)
                outline_box(ctx, tx, ty + 4, 230, 120, t, T_DAGU, 6.62)
                caption(ctx, t, T_DAGU + 0.1, 6.62, ["Dagu Terbentuk"], tx - 115, ty + 90, "inter", 38, 800, WARM,
                        True, slide=0)
            caption(ctx, t, 6.72, 9.80, ["Muka Nampak KECIL"], 540, 1190, "inter", 52, 800, WARM, True,
                    "center", hl="KECIL", slide=0)
            caption(ctx, t, 9.85, 12.60, ["Tekstur Ribbed"], 540, 1400, "inter", 52, 800, WARM, True, align="center", slide=0)
            caption(ctx, t, 12.65, 14.40, ["Sarung Terus Siap"], 540, 1400, "inter", 52, 800, WARM, True, align="center", slide=0)
            if t >= T_CHART:
                px, py, pw = 120, 990, 740
                a = env(t, T_CHART, fi=0.3)
                ctx.push_group()
                panel(ctx, px, py, pw, 420, (255, 255, 255), 0.95)
                chart_horizontal_panel(ctx, t, px, py, pw, "inter")
                ctx.pop_group_to_source(); ctx.paint_with_alpha(a)
                ca = env(t, T_CTA, fi=0.25)
                pulse = 1 + 0.045 * math.sin(clamp((t - T_BEG) / 0.5) * math.pi)
                put_text(ctx, ["KLIK BEG KUNING"], 490, py + 310, "inter", 56, 800, CHAR, ca, align="center",
                         hl="BEG|KUNING", scale=pulse)
                down_arrow(ctx, 490, py + 436, py + 548, t, T_BEG, WARM, 3, shadow=True)
        return shots, ov, "crisp"
    raise ValueError(vid)

# ---------------------------------------------------------------- main
def main():
    global FONT_DIR
    vid, src, vo, FONT_DIR, out = int(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
    canvas = build_canvas(src)
    shots, ov, gk = video_config(vid)
    ff = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", vo, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium",
                           "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS), "-frames:v", str(N),
                           "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", "20", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    for n in range(N):
        t = n / FPS
        si, fr = active_framing(shots, t)
        bg = render_bg(canvas, fr)
        sh = shots[si]
        if sh.trans == "fade" and si > 0 and t < sh.t0 + sh.d:
            k = e_io((t - sh.t0) / sh.d)
            bg = render_bg(canvas, shots[si - 1].framing(t)) * (1 - k) + bg * k
        bg = grade(bg, gk)
        ctx = cairo.Context(surf)
        ctx.set_operator(cairo.OPERATOR_CLEAR); ctx.paint(); ctx.set_operator(cairo.OPERATOR_OVER)
        ov(ctx, t, fr, si)
        surf.flush()
        o = np.ndarray((H, W, 4), np.uint8, surf.get_data()).astype(np.float32)
        al = o[..., 3:4] / 255.0
        comp = bg * (1 - al) + o[..., [2, 1, 0]]
        ff.stdin.write(np.clip(comp, 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()
    print("done", out)

if __name__ == "__main__":
    main()
