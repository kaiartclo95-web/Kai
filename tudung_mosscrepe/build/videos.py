"""Four creative directions sharing one VO master.
usage: python3 videos.py <1-4|all> <plates_dir> <out_dir> [vo_master.wav] [alignment.json]
"""
import math, os, sys, subprocess
import numpy as np
import engine as E
from engine import CHAR, WHITE, CREAM, YELLOW, SAFE, W, H
import timing

PL = sys.argv[2]; OUT = sys.argv[3]
VO = sys.argv[4] if len(sys.argv) > 4 and os.path.exists(sys.argv[4]) else None
WORDS, ESTIMATED = timing.load(sys.argv[5] if len(sys.argv) > 5 else None)
A = timing.anchors(WORDS)

_dur = {}
def pdur(name):
    if name not in _dur:
        _dur[name] = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                                    "-of", "csv=p=0", f"{PL}/{name}.mp4"]))
    return _dur[name]


def shots_from(seq):
    """seq: list of (t0, plate, opts). Rate auto-slows a plate that is shorter than its shot."""
    out = []
    for i, (t0, plate, o) in enumerate(seq):
        t1 = seq[i + 1][0] if i + 1 < len(seq) else E.DUR
        d = t1 - t0 + (seq[i + 1][2].get("xfade", 0) if i + 1 < len(seq) else 0)
        s = dict(t0=t0, plate=f"{PL}/{plate}.mp4", name=o.get("name", plate), **{k: v for k, v in o.items() if k != "name"})
        avail = pdur(plate) - s.get("off", 0)
        s.setdefault("rate", min(1.0, avail / d))
        out.append(s)
    return out


# --------------------------------------------------------------- shared overlay pieces
_colour_cache = {}
def auto_col(ctx, key, box):
    """charcoal on bright background, white (with soft shadow) on dark: decided once per element."""
    if key not in _colour_cache:
        x0, y0, x1, y1 = [int(v) for v in box]
        f = ctx["frame"][max(0, y0):min(H, y1), max(0, x0):min(W, x1)]
        lum = float((f[..., 0] * .299 + f[..., 1] * .587 + f[..., 2] * .114).mean()) if f.size else 255
        _colour_cache[key] = (CHAR, 0.0) if lum > 175 else (WHITE, 1.0)
    return _colour_cache[key]


def caption(c, t, ctx, key, lines, t0, t1, x, y, size=48, kind="bold", align="left", slide=14, lh=1.18):
    a = E.fade(t, t0, t1)
    if a <= 0: return
    wmax = max(E.text_w(c, s, kind, size) for s in lines)
    bx0 = x - (wmax / 2 if align == "center" else (wmax if align == "right" else 0))
    col, sh = auto_col(ctx, key, (bx0 - 10, y - size, bx0 + wmax + 10, y + size * lh * (len(lines) - 1) + 12))
    dy = (1 - E.ease_out((t - t0) / 0.35)) * slide
    for i, s in enumerate(lines):
        E.draw_text(c, s, x, y + dy + i * size * lh, kind, size, col, a, align, shadow=sh)
    return col


def label_box(c, s, size, kind="bold"):
    return E.text_w(c, s, kind, size), size


# --------------------------------------------------------------- beats shared by all videos
B = dict(hook=(0.0, A["sarung"][0] - 0.12), sarung=(A["sarung"][0] - 0.12, A["kain"][0] - 0.12),
         kain=(A["kain"][0] - 0.12, A["w_selesa"] - 0.1), selesa=(A["w_selesa"] - 0.1, A["awning"][0] - 0.12),
         awning=(A["awning"][0] - 0.12, A["w_jahitan"] - 0.1), jahitan=(A["w_jahitan"] - 0.1, A["w_mudah"] - 0.1),
         stretch=(A["w_mudah"] - 0.1, A["basuh"][0] - 0.12), basuh=(A["basuh"][0] - 0.12, A["final"]),
         final=(A["final"], E.DUR))
CAP_END = lambda k: B[k][1] - 0.08


# ================================================================= VIDEO 01: PREMIUM EDITORIAL
def v01():
    seq = [(0.0, "F4_blk_c08", dict(name="hook", z0=1.0, z1=1.06, cy0=.48)),
           (B["sarung"][0], "mau_c01", dict(z0=1.04, cy0=.55)),
           (B["kain"][0], "mau_c05", dict(z0=1.32, z1=1.42, cx0=.50, cy0=.64)),
           (B["selesa"][0], "grn_c07", dict(z0=1.08, cy0=.47)),
           (B["awning"][0], "blk_c05", dict(name="aw", z0=1.55, z1=1.62, cx0=.46, cy0=.24)),
           (B["jahitan"][0], "chr_c09", dict(name="seam", z0=1.40, cx0=.52, cy0=.56)),
           (B["stretch"][0], "mau_c02", dict(z0=1.1, cy0=.42)),
           (B["basuh"][0], "nav_c03", dict(z0=1.04, cy0=.5)),
           (B["final"][0], "F1_gry_c04", dict(name="final", z0=1.0, z1=1.05, cy0=.47))]

    def ov(c, t, ctx):
        # hook: kicker + 2-line title, right-aligned on the dark drape
        a = E.fade(t, 0.15, CAP_END("hook"))
        if a > 0:
            dy = (1 - E.ease_out((t - .15) / .4)) * 16; xr = SAFE["r"]
            E.draw_text(c, "TUDUNG SARUNG", xr, 1250 + dy, "semi", 30, WHITE, a, "right", track=5, shadow=1)
            E.line(c, (xr - 64, 1274 + dy), (xr, 1274 + dy), YELLOW, 3, a, E.ease_out((t - .3) / .4))
            E.draw_text(c, "Mosscrepe", xr, 1356 + dy, "display", 72, WHITE, a, "right", shadow=1)
            E.draw_text(c, "Wajib Ada.", xr, 1436 + dy, "display", 72, WHITE, a, "right", shadow=1)
        caption(c, t, ctx, "v1sar", ["Sarung Terus, Siap"], B["sarung"][0] + .05, CAP_END("sarung"), SAFE["r"], 1500, align="right")
        caption(c, t, ctx, "v1kain", ["Lembut & Ringan"], B["kain"][0] + .05, A["w_ringan"] + .9, SAFE["r"], 1500, align="right")
        caption(c, t, ctx, "v1br", ["Breathable"], A["w_ringan"] + .9, CAP_END("kain"), SAFE["r"], 1500, align="right")
        caption(c, t, ctx, "v1sel", ["Selesa Seharian"], B["selesa"][0] + .05, CAP_END("selesa"), SAFE["r"], 1500, align="right")
        caption(c, t, ctx, "v1bas", ["Boleh Basuh Mesin"], B["basuh"][0] + .05, CAP_END("basuh"), SAFE["r"], 1500, align="right")
        # editorial annotation: thin line from label to the detail, no end cap decoration
        for (shot, pt, lab, t0, t1, lx, ly) in (("aw", (575, 262), "Awning Lembut", *B["awning"], SAFE["l"], 250),
                                               ("seam", (664, 1250), "Jahitan Kemas", *B["jahitan"], 560, 1500)):
            p = E.tracked_point(ctx, t, shot, pt)
            a = E.fade(t, t0 + .08, t1 - .1, .2, .15)
            if p is None or a <= 0: continue
            k = E.ease_out((t - t0 - .08) / .35)
            set_w = E.text_w(c, lab, "bold", 40)
            col, sh = auto_col(ctx, "v1" + shot, (lx, ly - 38, lx + set_w, ly + 8))
            E.draw_text(c, lab, lx, ly, "bold", 40, col, a, shadow=sh)
            if shot == "seam": lx = SAFE["r"] - set_w
            anchor = (lx + set_w + 14, ly - 12) if shot == "aw" else (lx + set_w / 2, ly - 46)
            E.line(c, anchor, p, col, 3, a, k)
        caption(c, t, ctx, "v1str", ["Mudah Stretch"], B["stretch"][0] + .05, CAP_END("stretch"), SAFE["r"], 1500, align="right")
        final_v01(c, t)
    return dict(shots=shots_from(seq), overlays=ov, grade="neutral")


def final_v01(c, t):
    t0 = B["final"][0]; a = E.fade(t, t0 + .1, 99, .35)
    if a <= 0: return
    x, y, w, h = SAFE["l"], 1150, 470, 250
    dy = (1 - E.ease_out((t - t0) / .45)) * 18
    c.save(); E.rrect(c, x, y + dy, w, h, 18); c.set_source_rgba(*CREAM, .9 * a); c.fill(); c.restore()
    E.draw_text(c, "PANDUAN SAIZ", x + 32, y + 58 + dy, "semi", 30, CHAR, a, track=4)
    E.line(c, (x + 32, y + 80 + dy), (x + w - 32, y + 80 + dy), CHAR, 2, a * .35)
    for i, s in enumerate(["Semak ukuran &", "pilihan saiz di", "halaman produk"]):
        E.draw_text(c, s, x + 32, y + 132 + i * 46 + dy, "bold", 38, CHAR, a)
    tc = A["w_klik"] - .1; b = E.fade(t, tc, 99, .3)
    if b > 0:
        by = 1500 + (1 - E.ease_out((t - tc) / .4)) * 14
        wcta = E.text_w(c, "KLIK BEG KUNING", "xbold", 54)
        c.set_source_rgba(*YELLOW, b); c.rectangle(x, by + 12, wcta * E.ease_out((t - tc) / .5), 8); c.fill()
        E.draw_text(c, "KLIK BEG KUNING", x, by, "xbold", 54, CHAR, b)
        # one thin downward arrow toward the yellow bag, with a gentle bob
        bob = 6 * math.sin((t - tc) * 4) if t > tc + .5 else 0
        ax = x + wcta + 34
        E.line(c, (ax, by - 44 + bob), (ax, by + 8 + bob), CHAR, 3, b)
        E.chevron(c, (ax, by + 10 + bob), math.pi / 2, CHAR, 3, b, 14)


# ================================================================= VIDEO 02: MODERN PRODUCT DEMO
def v02():
    mid = 1.45
    seq = [(0.0, "blk_c09", dict(z0=1.18, z1=1.0, cy0=.45, zease=E.ease_out)),
           (mid, "mau_c08", dict(z0=1.0, z1=1.08, cy0=.47)),
           (B["sarung"][0], "grn_c03s", dict(z0=1.25, z1=1.15, cy0=.42)),
           (B["kain"][0], "nav_c01", dict(off=.45, z0=1.45, z1=1.30, cx0=.50, cy0=.64)),
           (A["w_ringan"] + .3, "gry_c08", dict(z0=1.0, z1=1.1, cy0=.5)),
           (B["selesa"][0], "nav_c02", dict(off=.45, z0=1.0, z1=1.08, cy0=.46)),
           (B["awning"][0], "blk_c04", dict(name="aw", z0=1.0, z1=1.85, cx0=.40, cy0=.30, zease=E.ease_out)),
           (B["jahitan"][0], "F1_gry_c04", dict(name="seam", off=3.0, z0=1.5, cx0=.5, cy0=.45)),
           (B["stretch"][0], "nav_c07", dict(z0=1.12, z1=1.0, cy0=.44)),
           (B["basuh"][0], "chr_c09", dict(z0=1.0, z1=1.1, cy0=.47)),
           (B["final"][0], "F2_gry_c02", dict(name="final", z0=1.08, z1=1.0, cy0=.47))]

    def cap(t, ctx, c, key, s, t0, t1):     # compact keyword, bottom-centre, white on the dark drape
        a = E.fade(t, t0, t1, .18, .12)
        if a <= 0: return
        dy = (1 - E.ease_out((t - t0) / .3)) * 22
        w = E.text_w(c, s, "xbold", 50)
        col, sh = auto_col(ctx, key, (W / 2 - w / 2, 1440, W / 2 + w / 2, 1500))
        E.draw_text(c, s, W / 2 - 50, 1500 + dy, "xbold", 50, col, a, "center", shadow=sh)

    def ov(c, t, ctx):
        a = E.fade(t, .1, CAP_END("hook"), .2)
        if a > 0:
            dy = (1 - E.ease_out((t - .1) / .35)) * 24
            E.draw_text(c, "Tudung Sarung", W / 2 - 50, 1420 + dy, "xbold", 64, WHITE, a, "center", shadow=1)
            E.draw_text(c, "Mosscrepe", W / 2 - 50, 1500 + dy, "xbold", 64, YELLOW, a, "center", shadow=1)
        cap(t, ctx, c, "v2s", "Sarung Terus, Siap", B["sarung"][0] + .05, CAP_END("sarung"))
        cap(t, ctx, c, "v2k", "Kain Lembut", B["kain"][0] + .05, A["w_ringan"] + .85)
        cap(t, ctx, c, "v2r", "Ringan & Breathable", A["w_ringan"] + .85, CAP_END("kain"))
        cap(t, ctx, c, "v2se", "Selesa Seharian", B["selesa"][0] + .05, CAP_END("selesa"))
        cap(t, ctx, c, "v2st", "Mudah Stretch", B["stretch"][0] + .05, CAP_END("stretch"))
        cap(t, ctx, c, "v2b", "Boleh Basuh Mesin", B["basuh"][0] + .05, CAP_END("basuh"))
        # minimal directional arrows
        for (shot, pt, lab, t0, t1, lp, side) in (("aw", (487, 356), "Awning Lembut", *B["awning"], (SAFE["l"], 330), "top"),
                                                 ("seam", (620, 1050), "Jahitan Kemas", *B["jahitan"], (SAFE["l"], 1500), "bot")):
            p = E.tracked_point(ctx, t, shot, pt)
            a = E.fade(t, t0 + .25 if shot == "aw" else t0 + .08, t1 - .08, .18, .12)
            if p is None or a <= 0: continue
            col = CHAR if side == "top" else WHITE
            E.draw_text(c, lab, lp[0], lp[1], "xbold", 40, col, a, shadow=0 if side == "top" else 1)
            lw = E.text_w(c, lab, "xbold", 40)
            s0 = (lp[0] + lw + 16, lp[1] - 14) if side == "top" else (lp[0] + lw * .5, lp[1] - 52)
            d = math.hypot(p[0] - s0[0], p[1] - s0[1]); ang = math.atan2(p[1] - s0[1], p[0] - s0[0])
            tip = (p[0] - 14 * math.cos(ang), p[1] - 14 * math.sin(ang))
            k = E.ease_out((t - t0 - .1) / .3)
            E.line(c, s0, tip, col, 3, a, k)
            if k > .95: E.chevron(c, tip, ang, col, 3, a, 16)
        final_v02(c, t)
    return dict(shots=shots_from(seq), overlays=ov, grade="crisp")


def final_v02(c, t):
    t0 = B["final"][0]; a = E.fade(t, t0 + .1, 99, .3)
    if a <= 0: return
    x, y, w = SAFE["l"], 1160, 500
    tc = A["w_klik"] - .1; b = E.fade(t, tc, 99, .3)
    h = 236 + 118 * E.ease_out((t - tc) / .4) if t > tc else 236
    c.save(); E.rrect(c, x, y, w, h, 20); c.set_source_rgba(.09, .09, .1, .78 * a); c.fill(); c.restore()
    E.draw_text(c, "PANDUAN SAIZ", x + 32, y + 56, "semi", 30, YELLOW, a, track=4)
    for i, s in enumerate(["Semak ukuran & saiz", "di halaman produk"]):
        E.draw_text(c, s, x + 32, y + 116 + i * 48, "bold", 38, WHITE, a)
    if b > 0:
        E.line(c, (x + 32, y + 236), (x + w - 32, y + 236), WHITE, 2, b * .3)
        E.draw_text(c, "KLIK BEG KUNING", x + 32, y + 310, "xbold", 50, YELLOW, b)
        ax = x + w - 50; bob = 5 * math.sin((t - tc) * 4) if t > tc + .5 else 0
        E.line(c, (ax, y + 262 + bob), (ax, y + 308 + bob), YELLOW, 3, b)
        E.chevron(c, (ax, y + 310 + bob), math.pi / 2, YELLOW, 3, b, 13)


# ================================================================= VIDEO 03: CLEAN FASHION COMMERCIAL
def v03():
    X = .2   # 6-frame cross-dissolves
    seq = [(0.0, "blk_c08", dict(z0=1.0, z1=1.07, cy0=.47)),
           (1.55, "gry_c08", dict(xfade=X, z0=1.02, z1=1.08, cy0=.46)),
           (B["sarung"][0], "nav_c04", dict(xfade=X, z0=1.0, z1=1.06, cy0=.47)),
           (B["kain"][0], "mau_c08", dict(xfade=X, z0=1.20, z1=1.30, cy0=.60)),
           (B["selesa"][0], "grn_c05", dict(xfade=X, z0=1.0, z1=1.06, cy0=.47)),
           (B["awning"][0], "nav_c03", dict(name="aw", xfade=X, z0=1.55, z1=1.62, cx0=.44, cy0=.22)),
           (B["jahitan"][0], "mau_c01", dict(name="seam", xfade=X, z0=1.35, z1=1.42, cx0=.5, cy0=.55)),
           (B["stretch"][0], "grn_c03s", dict(xfade=X, z0=1.15, z1=1.2, cy0=.42)),
           (B["basuh"][0], "nav_c07", dict(xfade=X, z0=1.0, z1=1.05, cy0=.47)),
           (B["final"][0], "F3_mau_c05", dict(name="final", xfade=X, z0=1.0, z1=1.07, cy0=.46))]

    def cap(t, ctx, c, key, s, t0, t1, y=1480):   # centred, subtle motion, thin underline reveal
        a = E.fade(t, t0, t1, .35, .25)
        if a <= 0: return
        dy = (1 - E.ease_out((t - t0) / .5)) * 10
        w = E.text_w(c, s, "bold", 46)
        col, sh = auto_col(ctx, key, (W / 2 - 50 - w / 2, y - 46, W / 2 - 50 + w / 2, y + 30))
        E.draw_text(c, s, W / 2 - 50, y + dy, "bold", 46, col, a, "center", shadow=sh)
        k = E.ease_out((t - t0 - .2) / .5); uw = 70
        E.line(c, (W / 2 - 50 - uw / 2, y + 26 + dy), (W / 2 - 50 + uw / 2, y + 26 + dy), YELLOW, 3, a, k)

    def ov(c, t, ctx):
        a = E.fade(t, .2, CAP_END("hook"), .45)
        if a > 0:
            dy = (1 - E.ease_out((t - .2) / .6)) * 12
            E.draw_text(c, "TUDUNG SARUNG", W / 2 - 50, 1380 + dy, "semi", 30, WHITE, a, "center", track=6, shadow=1)
            E.draw_text(c, "Mosscrepe", W / 2 - 50, 1462 + dy, "display", 70, WHITE, a, "center", shadow=1)
            k = E.ease_out((t - .6) / .6)
            E.line(c, (W / 2 - 50 - 90, 1492 + dy), (W / 2 - 50 + 90, 1492 + dy), YELLOW, 3, a, k)
        cap(t, ctx, c, "v3s", "Sarung Terus, Siap", B["sarung"][0] + .1, CAP_END("sarung"))
        cap(t, ctx, c, "v3k", "Lembut & Ringan", B["kain"][0] + .1, CAP_END("kain"))
        cap(t, ctx, c, "v3se", "Selesa Seharian", B["selesa"][0] + .1, CAP_END("selesa"))
        cap(t, ctx, c, "v3st", "Mudah Dibentuk", B["stretch"][0] + .1, CAP_END("stretch"))
        cap(t, ctx, c, "v3b", "Boleh Basuh Mesin", B["basuh"][0] + .1, CAP_END("basuh"))
        # minimal underline that traces the detail, plus a small label
        for (shot, pt, lab, t0, t1, span, ly) in (("aw", (550, 235), "Awning Lembut", *B["awning"], 150, 1480),
                                                 ("seam", (645, 1020), "Jahitan Kemas", *B["jahitan"], 0, 1480)):
            p = E.tracked_point(ctx, t, shot, pt)
            a = E.fade(t, t0 + .15, t1 - .1, .3, .2)
            if p is None or a <= 0: continue
            k = E.ease_out((t - t0 - .2) / .45)
            if shot == "aw":     # arc hugging the awning edge, a little above it
                c.set_source_rgba(*WHITE, a); c.set_line_width(3); c.set_line_cap(1)
                c.arc_negative(p[0], p[1] + span * .9, span, -math.pi / 2 + .9 * k, -math.pi / 2 - .9 * k)
                c.stroke()
            else:                # vertical stroke along the centre seam
                E.line(c, (p[0], p[1] - 110), (p[0], p[1] + 110), WHITE, 3, a * .9, k)
            w = E.text_w(c, lab, "bold", 46)
            col, sh = auto_col(ctx, "v3" + shot, (W / 2 - 50 - w / 2, ly - 46, W / 2 - 50 + w / 2, ly + 30))
            E.draw_text(c, lab, W / 2 - 50, ly, "bold", 46, col, a, "center", shadow=sh)
        final_v03(c, t)
    return dict(shots=shots_from(seq), overlays=ov, grade="warm")


def final_v03(c, t):
    t0 = B["final"][0]; a = E.fade(t, t0 + .1, 99, .5)
    if a <= 0: return
    # soft bottom scrim for legibility (no box)
    import cairo
    g = cairo.LinearGradient(0, 1080, 0, 1700)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .42 * a)
    c.rectangle(0, 1080, W, 620); c.set_source(g); c.fill()
    cx = W / 2 - 50
    E.draw_text(c, "PANDUAN SAIZ", cx, 1240, "semi", 30, YELLOW, a, "center", track=6)
    E.draw_text(c, "Semak ukuran & pilihan saiz", cx, 1300, "bold", 38, WHITE, a, "center", shadow=1)
    E.draw_text(c, "di halaman produk", cx, 1348, "bold", 38, WHITE, a, "center", shadow=1)
    tc = A["w_klik"] - .1; b = E.fade(t, tc, 99, .4)
    if b > 0:
        E.line(c, (cx - 40, 1398), (cx + 40, 1398), WHITE, 2, b * .6)
        E.draw_text(c, "KLIK BEG KUNING", cx, 1480, "xbold", 54, WHITE, b, "center", shadow=1)
        wc = E.text_w(c, "KLIK BEG KUNING", "xbold", 54)
        E.line(c, (cx - wc / 2, 1500), (cx + wc / 2, 1500), YELLOW, 4, b, E.ease_out((t - tc - .15) / .6))
        bob = 5 * math.sin((t - tc) * 4) if t > tc + .6 else 0
        E.line(c, (cx, 1528 + bob), (cx, 1578 + bob), WHITE, 3, b)
        E.chevron(c, (cx, 1580 + bob), math.pi / 2, WHITE, 3, b, 13)


# ================================================================= VIDEO 04: HIGH-RETENTION MINIMAL
def v04():
    seq = [(0.0, "blk_c05", dict(z0=1.35, z1=1.0, cy0=.36, zease=E.ease_out)),
           (0.95, "mau_c02", dict(z0=1.12, z1=1.0, cy0=.42, zease=E.ease_out)),
           (1.95, "grn_c07", dict(z0=1.15, z1=1.0, cy0=.44, zease=E.ease_out)),
           (B["sarung"][0], "nav_c02", dict(off=.45, z0=1.0, z1=1.12, cy0=.46)),
           (B["kain"][0], "mau_c05", dict(z0=1.30, z1=1.45, cx0=.5, cy0=.66)),
           (A["w_ringan"] + .3, "gry_c03", dict(z0=1.25, z1=1.15, cy0=.6)),
           (B["selesa"][0], "blk_c04", dict(z0=1.2, z1=1.05, cy0=.42, zease=E.ease_out)),
           (B["awning"][0], "gry_c08", dict(name="aw", z0=1.7, z1=1.75, cx0=.45, cy0=.22)),
           (B["jahitan"][0], "chr_c09", dict(name="seam", z0=1.45, z1=1.5, cx0=.52, cy0=.56)),
           (B["stretch"][0], "grn_c03s", dict(z0=1.3, z1=1.12, cy0=.42, zease=E.ease_out)),
           (B["basuh"][0], "blk_c09", dict(z0=1.12, z1=1.0, cy0=.47, zease=E.ease_out)),
           (B["final"][0], "F4_blk_c08", dict(name="final", z0=1.1, z1=1.0, cy0=.47, zease=E.ease_out))]

    def cap(t, ctx, c, key, s, t0, t1, accent=False):  # bold compact pill, left, scale-in
        a = E.fade(t, t0, t1, .12, .1)
        if a <= 0: return
        sc = 1 + .06 * (1 - E.ease_out((t - t0) / .2))
        x, y = SAFE["l"], 1440
        c.save(); c.translate(x, y); c.scale(sc, sc)
        w = E.text_w(c, s, "xbold", 50)
        E.rrect(c, -18, -50, w + 36, 68, 14)
        c.set_source_rgba(*(YELLOW if accent else (.08, .08, .09)), (1 if accent else .72) * a); c.fill()
        E.draw_text(c, s, 0, 0, "xbold", 50, CHAR if accent else WHITE, a)
        c.restore()

    def ov(c, t, ctx):
        a = E.fade(t, .05, CAP_END("hook"), .12)
        if a > 0:
            sc = 1 + .05 * (1 - E.ease_out((t - .05) / .25))
            c.save(); c.translate(SAFE["l"], 1360); c.scale(sc, sc)
            w0 = E.text_w(c, "TUDUNG SARUNG", "xbold", 58)
            E.rrect(c, -18, -56, w0 + 36, 74, 14); c.set_source_rgba(.08, .08, .09, .72 * a); c.fill()
            E.draw_text(c, "TUDUNG SARUNG", 0, 0, "xbold", 58, WHITE, a)
            w = E.text_w(c, "WAJIB ADA!", "xbold", 70)
            k = E.ease_out((t - .5) / .35)
            E.rrect(c, -18, 36, w + 36, 74, 14); c.set_source_rgba(.08, .08, .09, .72 * a); c.fill()
            c.set_source_rgba(*YELLOW, a); c.rectangle(-18, 36, (w + 36) * k, 74); c.fill()
            E.draw_text(c, "WAJIB ADA!", 0, 92, "xbold", 70, WHITE if k < .5 else CHAR, a, shadow=1 if k < .5 else 0)
            c.restore()
        cap(t, ctx, c, "v4s", "Sarung Terus, Siap", B["sarung"][0] + .03, CAP_END("sarung"))
        cap(t, ctx, c, "v4k", "Lembut & Ringan", B["kain"][0] + .03, A["w_ringan"] + .3 - .05)
        cap(t, ctx, c, "v4r", "Breathable", A["w_ringan"] + .3, CAP_END("kain"))
        cap(t, ctx, c, "v4se", "Selesa Seharian", B["selesa"][0] + .03, CAP_END("selesa"))
        cap(t, ctx, c, "v4st", "Mudah Stretch", B["stretch"][0] + .03, CAP_END("stretch"))
        cap(t, ctx, c, "v4b", "Boleh Basuh Mesin", B["basuh"][0] + .03, CAP_END("basuh"), accent=True)
        # thin outline box around the detail
        for (shot, pt, lab, t0, t1, bw, bh) in (("aw", (550, 335), "Awning Lembut", *B["awning"], 360, 100),
                                               ("seam", (664, 1250), "Jahitan Kemas", *B["jahitan"], 110, 300)):
            p = E.tracked_point(ctx, t, shot, pt)
            a = E.fade(t, t0 + .06, t1 - .06, .12, .1)
            if p is None or a <= 0: continue
            k = E.ease_out((t - t0 - .06) / .25); s = .9 + .1 * k
            c.save(); E.rrect(c, p[0] - bw * s / 2, p[1] - bh * s / 2, bw * s, bh * s, 14)
            c.set_source_rgba(*WHITE, a); c.set_line_width(2.5); c.stroke(); c.restore()
            cap(t, ctx, c, "v4" + shot, lab, t0 + .06, t1 - .06)
        final_v04(c, t)
    return dict(shots=shots_from(seq), overlays=ov, grade="punchy")


def final_v04(c, t):
    t0 = B["final"][0]; a = E.fade(t, t0 + .08, 99, .2)
    if a <= 0: return
    x, y, w, h = SAFE["l"], 1190, 520, 176
    c.save(); E.rrect(c, x, y, w, h, 16); c.set_source_rgba(1, 1, 1, .92 * a); c.fill(); c.restore()
    E.draw_text(c, "PANDUAN SAIZ", x + 30, y + 52, "xbold", 30, CHAR, a, track=4)
    E.draw_text(c, "Semak ukuran & saiz", x + 30, y + 104, "bold", 36, CHAR, a)
    E.draw_text(c, "di halaman produk", x + 30, y + 148, "bold", 36, CHAR, a)
    tc = A["w_klik"] - .1; b = E.fade(t, tc, 99, .15)
    if b > 0:
        pulse = 1 + .025 * math.sin((t - tc) * 5) if t > tc + .3 else 1 + .08 * (1 - E.ease_out((t - tc) / .3))
        wc = E.text_w(c, "KLIK BEG KUNING", "xbold", 56)
        c.save(); c.translate(x, 1480); c.scale(pulse, pulse)
        c.set_source_rgba(*YELLOW, b); c.rectangle(-16, -52, wc + 32, 70); c.fill()
        E.draw_text(c, "KLIK BEG KUNING", 0, 0, "xbold", 56, CHAR, b)
        c.restore()
        bob = 6 * math.sin((t - tc) * 4) if t > tc + .4 else 0
        ax = x + 24
        E.line(c, (ax, 1520 + bob), (ax, 1570 + bob), CHAR, 3, b)
        E.chevron(c, (ax, 1572 + bob), math.pi / 2, CHAR, 3, b, 13)


VIDEOS = {1: ("01_premium_editorial", v01), 2: ("02_product_demo", v02),
          3: ("03_fashion_commercial", v03), 4: ("04_high_retention", v04)}

if __name__ == "__main__":
    which = list(VIDEOS) if sys.argv[1] == "all" else [int(sys.argv[1])]
    os.makedirs(OUT, exist_ok=True)
    print("timing:", "ESTIMATED (no VO yet)" if ESTIMATED else "from VO alignment", {k: v for k, v in A.items()})
    for n in which:
        name, fn = VIDEOS[n]
        E.render(fn(), f"{OUT}/{name}_PREVIEW.mp4", VO)
        print("done", name)
