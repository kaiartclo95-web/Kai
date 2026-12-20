import sys
from engine import *

SIZES = [('M', '17', 12.81), ('L', '19', 13.22), ('XL', '21', 13.81)]

def val(c, num, x, y, size, a, align='r', col=None, wt=800):
    """number bold + small 'inci' unit"""
    col = col or CHAR
    us = round(size * 0.62)
    wn = text_w(c, num, size, wt); wu = text_w(c, ' inci', us, 500)
    tw = wn + wu
    x0 = x - tw if align == 'r' else (x - tw / 2 if align == 'c' else x)
    text(c, num, x0, y, size, wt, col, a)
    text(c, ' inci', x0 + wn, y + (size - us) * 0.727, us, 500, GREY, a)
    return tw
CHIN, HEM = (277, 307), (319, 933)   # product photo coords
GREY = (0.42, 0.42, 0.44)
T_CHART, T_DIM, T_CTA, T_KLIK = 11.90, 15.0, 16.68, 17.40
END = 20.5

def soft_bob(t, t0):  # gentle downward emphasis for CTA arrow
    if t < t0: return 0
    return 6 * (0.5 - 0.5 * math.cos((t - t0) * 2 * math.pi / 1.1))

def dim_line(c, seg, t, x_off, col=CHAR, w=2.5):
    """vertical dimension line chin->hem with flat end ticks (no circles)"""
    if t < T_DIM: return
    p = eo((t - T_DIM) / 0.6)
    x0, y0 = seg.pt(t, CHIN); _, y1 = seg.pt(t, HEM)
    x = x0 + x_off
    line(c, x - 12, y0, x + 12, y0, w, col, p)
    line(c, x, y0, x, y1, w, col, 1, p)
    if p > 0.95: line(c, x - 12, y1, x + 12, y1, w, col, eo((t - T_DIM - 0.55) / 0.2))

# =====================================================================
# VIDEO 01 — PREMIUM EDITORIAL
# =====================================================================
def v1():
    segs = [
        Seg(0, 2.95, i=0, s0=0, s1=1.92, keys=[(0, 1.0, 360, 600), (2.95, 1.08, 380, 600)]),
        Seg(2.95, 5.9, i=1, s0=0, s1=1.92, keys=[(2.95, 1.10, 360, 620), (5.9, 1.16, 350, 640)]),
        Seg(5.9, 8.85, i=2, s0=0, s1=1.92, keys=[(5.9, 1.04, 360, 640), (8.85, 1.12, 380, 620)]),
        Seg(8.85, 11.85, i=3, s0=0, s1=1.92, keys=[(8.85, 1.12, 400, 700), (11.85, 1.20, 420, 720)]),
        Seg(11.85, END, kind='canvas', place=(1.25, -50, 290), keys=[(11.85, 1.0), (20, 1.035)], anchor=(320, 900)),
    ]
    def eyebrow(c, s, t, t0, t1, y=230):
        a = fade(t, t0, t1)
        text(c, s, 80, y, 28, 500, WARM, a * 0.9, track=0.14)
    def ov(e):
        t, c = e.t, e.cs
        # hook
        a = fade(e.t, 0.2, 2.8)
        dy = (1 - eo((t - 0.2) / 0.5)) * 14
        eyebrow(c, 'TUDUNG SARUNG', t, 0.2, 2.8)
        text(c, 'Sekali sarung,', 80, 290 + dy, 66, 800, WHITE, a)
        text(c, 'terus siap.', 80, 372 + dy, 66, 800, WHITE, a)
        # product name
        a = fade(t, 2.98, 5.85)
        eyebrow(c, 'TUDUNG SARUNG', t, 2.98, 5.85)
        text(c, 'Berdagu Samir Ribbed', 80, 285, 50, 700, WHITE, a, reveal=(t - 2.98) / 0.6)
        # pointer: berdagu (editorial annotation, label + underline + leader)
        if 4.1 <= t <= 5.85 and e.seg.i == 1:
            a = fade(t, 4.1, 5.85, 0.2, 0.2); p = eo((t - 4.1) / 0.45)
            tx, ty = e.seg.pt(t, 'rose_chin', (-8, 26))
            lx, ly = 80, 1270
            w = text(c, 'Berdagu', lx, ly, 36, 700, WHITE, a)
            line(c, lx, ly + 44, lx + w, ly + 44, 2.5, WHITE, a, p)
            ex, ey = lx + w + 4, ly + 44
            dx, dy_ = tx - ex, ty - ey; L = math.hypot(dx, dy_)
            line(c, ex, ey, ex + dx * (1 - 16 / L), ey + dy_ * (1 - 16 / L), 2.5, WHITE, a, eo((t - 4.25) / 0.45))
        # fabric
        eyebrow(c, '01 — FABRIK', t, 6.1, 8.8)
        text(c, 'Kain Lembut', 80, 285, 50, 700, WHITE, fade(t, 6.12, 6.95, 0.25, 0.12))
        text(c, 'Sejuk, Tak Panas', 80, 285, 50, 700, WHITE, fade(t, 6.97, 8.8, 0.2, 0.2))
        # texture pointer
        if 8.87 <= t <= 10.68 and e.seg.i == 3:
            a = fade(t, 8.87, 10.68, 0.2, 0.2)
            tx, ty = e.seg.pt(t, 'navy_tex')
            lx, ly = 80, 1150
            w = text(c, 'Tekstur Ribbed', lx, ly, 36, 700, WHITE, a)
            line(c, lx, ly + 44, lx + w, ly + 44, 2.5, WHITE, a, eo((t - 8.87) / 0.45))
            ex, ey = lx + w + 4, ly + 44
            dx, dy_ = tx - ex, ty - ey; L = math.hypot(dx, dy_)
            line(c, ex, ey, ex + dx * (1 - 16 / L), ey + dy_ * (1 - 16 / L), 2.5, WHITE, a, eo((t - 9.0) / 0.45))
        eyebrow(c, '02 — KEMASAN', t, 10.72, 11.82)
        text(c, 'Jahitan Kemas', 80, 285, 50, 700, WHITE, fade(t, 10.72, 11.82, 0.2, 0.12), reveal=(t - 10.72) / 0.5)
        # final scene (no shadow on white canvas)
        if t >= 11.85:
            cp = e.cp
            x0, x1 = 680, 905
            a = eo((t - T_CHART) / 0.4)
            text(cp, 'PANJANG', x0, 640, 28, 600, GREY, a, track=0.12)
            text(cp, 'DEPAN', x0, 678, 28, 600, GREY, a, track=0.12)
            line(cp, x0, 730, x1, 730, 2, CHAR, a, a)
            for k, (s, v, ts) in enumerate(SIZES):
                ra = eo((t - ts) / 0.3); y = 762 + k * 96
                text(cp, s, x0, y + (1 - ra) * 10, 42, 700, CHAR, ra)
                val(cp, v, x1, y + (1 - ra) * 10, 42, ra)
                line(cp, x0, y + 70, x1, y + 70, 1.5, (0.8, 0.8, 0.8), ra, ra)
            fa = eo((t - 14.56) / 0.4)
            text(cp, 'Dari dagu', x0, 1060, 28, 500, GREY, fa)
            text(cp, 'ke bawah', x0, 1096, 28, 500, GREY, fa)
            text(cp, '±1–2 cm', x0, 1140, 28, 500, GREY, fa * 0.85)
            dim_line(cp, e.seg, t, x_off=350)
            # CTA
            if t >= T_CTA:
                ca = eo((t - T_CTA) / 0.35); dy = (1 - ca) * 16
                w = text(cp, 'KLIK BEG KUNING', 80, 1492 + dy, 54, 800, CHAR, ca)
                rrect(cp, 80, 1560 + dy, w * eo((t - T_CTA - 0.1) / 0.5), 7, 3.5, YEL, ca)
                if t >= T_KLIK:
                    aa = eo((t - T_KLIK) / 0.3); b = soft_bob(t, T_KLIK + 0.4)
                    ax = 80 + w + 34
                    arrow(cp, ax, 1488 + b, ax, 1552 + b, 3, CHAR, aa, eo((t - T_KLIK) / 0.35), head=14)
    grade = make_grade(contrast=1.03, sat=0.94, warm=0.0)
    return segs, [ov], grade, 0.0

# =====================================================================
# VIDEO 02 — MODERN PRODUCT DEMONSTRATION
# =====================================================================
def v2():
    segs = [
        Seg(0, 1.15, i=3, s0=0.85, s1=1.92, keys=[(0, 1.55, 470, 900), (1.15, 1.2, 420, 780)], ease=eo),
        Seg(1.15, 2.95, i=4, s0=0.15, s1=1.92, keys=[(1.15, 1.0, 360, 640), (2.95, 1.1, 380, 640)]),
        Seg(2.95, 5.9, i=1, s0=0, s1=1.92, keys=[(2.95, 1.0, 360, 640), (4.0, 1.05, 350, 660), (4.6, 1.3, 330, 700), (5.9, 1.33, 330, 700)]),
        Seg(5.9, 7.0, i=0, s0=0.55, s1=1.7, keys=[(5.9, 1.12, 380, 640), (7.0, 1.18, 380, 640)]),
        Seg(7.0, 8.85, i=2, s0=0.1, s1=1.92, keys=[(7.0, 1.18, 360, 640), (8.85, 1.05, 360, 640)]),
        Seg(8.85, 11.85, i=3, s0=0, s1=1.92, keys=[(8.85, 1.0, 360, 640), (9.3, 1.45, 470, 930), (10.7, 1.45, 470, 930), (11.1, 1.15, 420, 760), (11.85, 1.15, 420, 760)]),
        Seg(11.85, END, kind='canvas', place=(1.12, 230, 470), keys=[(11.85, 1.04), (13.5, 1.0), (20, 1.0)], anchor=(600, 1000), ease=eo),
    ]
    def kw(c, s, t, t0, t1, y=1400, size=52):
        a = fade(t, t0, t1, 0.2, 0.15)
        dx = (1 - eo((t - t0) / 0.35)) * -24
        return text(c, s, 80 + dx, y, size, 700, WHITE, a)
    def ov(e):
        t, c = e.t, e.cs
        # hook word-by-word, lower-left
        a = fade(t, 0.2, 2.85, 0.15, 0.2)
        for wd, tw, x, y in [('Sekali', 0.72, 80, 1320), ('Sarung,', 1.12, None, 1320), ('Terus', 1.58, 80, 1404), ('Siap.', 1.99, None, 1404)]:
            if x is None: x = px
            wa = a * eo((t - tw) / 0.18); dy = (1 - eo((t - tw) / 0.25)) * 18
            px = x + text(c, wd, x, y + dy, 64, 800, YEL if wd == 'Siap.' else WHITE, wa) + 20
        # product name top-left
        a = fade(t, 2.98, 5.85)
        text(c, 'TUDUNG SARUNG', 80, 230, 28, 600, WARM, a, track=0.12)
        text(c, 'Berdagu Samir Ribbed', 80, 272, 48, 700, WHITE, a, reveal=(t - 2.98) / 0.55)
        # arrow: berdagu
        if 4.1 <= t <= 5.85 and e.seg.i == 1:
            a = fade(t, 4.1, 5.85, 0.15, 0.2)
            tx, ty = e.seg.pt(t, 'rose_chin', (-8, 26))
            kw(c, 'Berdagu', t, 4.1, 5.85, y=1400, size=44)
            sx, sy = 150, 1370
            dx, dy_ = tx - sx, ty - sy; L = math.hypot(dx, dy_)
            arrow(c, sx, sy, sx + dx * (1 - 22 / L), sy + dy_ * (1 - 22 / L), 3, WHITE, a, eo((t - 4.2) / 0.4))
        kw(c, 'Kain Lembut', t, 6.12, 6.94)
        kw(c, 'Sejuk', t, 6.97, 7.62)
        kw(c, 'Tak Panas', t, 7.65, 8.8)
        if 9.0 <= t <= 10.68 and e.seg.i == 3:
            a = fade(t, 9.0, 10.68, 0.15, 0.2)
            tx, ty = e.seg.pt(t, 'navy_tex')
            kw(c, 'Tekstur Ribbed', t, 9.0, 10.68, y=1400, size=44)
            sx, sy = 260, 1370
            dx, dy_ = tx - sx, ty - sy; L = math.hypot(dx, dy_)
            arrow(c, sx, sy, sx + dx * (1 - 22 / L), sy + dy_ * (1 - 22 / L), 3, WHITE, a, eo((t - 9.1) / 0.4))
        kw(c, 'Jahitan Kemas', t, 10.72, 11.82)
        if t >= 11.85:
            cp = e.cp
            a = eo((t - T_CHART) / 0.4)
            text(cp, 'PANJANG DEPAN  ·  DARI DAGU', 540, 236, 28, 600, GREY, a, align='c', track=0.08)
            line(cp, 120, 290, 960 - 0, 290, 2, CHAR, a, a)
            for k, (s, v, ts) in enumerate(SIZES):
                ra = eo((t - ts) / 0.3); cx = 230 + k * 310 - 20
                text(cp, s, cx, 322 + (1 - ra) * 10, 34, 600, GREY, ra, align='c')
                val(cp, v, cx, 368 + (1 - ra) * 10, 44, ra, align='c')
                if k: line(cp, cx - 155, 320, cx - 155, 420, 1.5, (0.8, 0.8, 0.8), ra, ra)
            text(cp, '±1–2 cm', 540, 450, 28, 500, GREY, eo((t - 14.56) / 0.4) * 0.85, align='c')
            dim_line(cp, e.seg, t, x_off=-175)
            if t >= T_CTA:
                ca = eo((t - T_CTA) / 0.35); dx = (1 - ca) * -20
                text(cp, 'KLIK BEG KUNING', 140 + dx, 1530, 50, 800, CHAR, ca)
                b = soft_bob(t, T_KLIK + 0.3)
                arrow(cp, 100, 1505 + b, 100, 1575 + b, 3, (0.85, 0.62, 0.0), ca, eo((t - T_CTA - 0.05) / 0.35), head=14)
    grade = make_grade(contrast=1.06, sat=1.0)
    return segs, [ov], grade, 0.0

# =====================================================================
# VIDEO 03 — CLEAN FASHION COMMERCIAL
# =====================================================================
def v3():
    segs = [
        Seg(0, 2.95, i=4, s0=0, s1=1.92, keys=[(0, 1.10, 360, 620), (2.95, 1.0, 360, 640)]),
        Seg(2.95, 5.9, i=2, s0=0, s1=1.92, keys=[(2.95, 1.0, 360, 640), (5.9, 1.08, 360, 600)]),
        Seg(5.9, 8.85, i=0, s0=0, s1=1.92, keys=[(5.9, 1.06, 360, 620), (8.85, 1.0, 360, 640)]),
        Seg(8.85, 11.85, i=3, s0=0, s1=1.92, keys=[(8.85, 1.12, 400, 720), (11.85, 1.22, 430, 760)]),
        Seg(11.85, END, i=1, s0=0, s1=1.92 * (END - 11.85) / (20 - 11.85), keys=[(11.85, 1.0, 360, 620), (20, 1.06, 340, 600)]),
    ]
    def cap(c, s, t, t0, t1, y=1470, size=50, col=WHITE):
        a = fade(t, t0, t1, 0.3, 0.2)
        tr = 0.06 * (1 - eo((t - t0) / 0.7))
        w = text_w(c, s, size, 700, tr)
        text(c, s, 540, y, size, 700, col, a, align='c', track=tr)
        p = eo((t - t0 - 0.15) / 0.5)
        line(c, 540 - w / 2 * p, y + size + 12, 540 + w / 2 * p, y + size + 12, 2.5, YEL, a, 1)
    def ov(e):
        t, c = e.t, e.cs
        a = fade(t, 0.25, 2.8, 0.4, 0.2)
        tr = 0.05 * (1 - eo((t - 0.25) / 0.9))
        text(c, 'Sekali Sarung,', 540, 1400, 62, 800, WHITE, a, align='c', track=tr)
        text(c, 'Terus Siap', 540, 1480, 62, 800, WHITE, a * eo((t - 1.55) / 0.35), align='c', track=tr)
        a = fade(t, 3.0, 5.85, 0.4, 0.2)
        text(c, 'TUDUNG SARUNG', 540, 1400, 28, 600, WARM, a, align='c', track=0.18)
        cap(c, 'Berdagu Samir Ribbed', t, 3.05, 5.85, y=1450, size=48)
        cap(c, 'Kain Lembut', t, 6.12, 6.94)
        cap(c, 'Sejuk & Tak Panas', t, 6.97, 8.8)
        if 8.87 <= t <= 10.68 and e.seg.i == 3:
            a = fade(t, 8.87, 10.68, 0.25, 0.2)
            tx, ty = e.seg.pt(t, 'navy_tex')
            lx, ly = 80, 1130
            w = text(c, 'Tekstur Ribbed', lx, ly, 36, 700, WHITE, a)
            p = eo((t - 8.95) / 0.5)
            line(c, lx, ly + 46, lx + w * p, ly + 46, 2.5, YEL, a)
            # short elbow leader from underline end to the fabric detail
            if p > 0.9:
                q = eo((t - 9.35) / 0.45)
                ex, ey = lx + w, ly + 46
                line(c, ex, ey, tx - 14, ty - 14, 2, WHITE, a, q)
        cap(c, 'Jahitan Kemas', t, 10.72, 11.82)
        if t >= 11.85:
            cp = e.cp
            pa = eo((t - 11.85) / 0.5)
            x0, y0, pw, ph = 80, 1160, 500, 430
            rrect(cp, x0, y0 + (1 - pa) * 20, pw, ph, 18, CREAM, 0.92 * pa)
            oy = (1 - pa) * 20
            text(cp, 'PANJANG DEPAN', x0 + 34, y0 + 36 + oy, 28, 600, GREY, pa, track=0.12)
            for k, (s, v, ts) in enumerate(SIZES):
                ra = eo((t - ts) / 0.3); cx = x0 + 34 + k * 140
                text(cp, s, cx, y0 + 92 + oy, 30, 600, GREY, ra)
                val(cp, v, cx, y0 + 134 + oy + (1 - ra) * 8, 40, ra, align='l')
            fa = eo((t - 14.56) / 0.4)
            text(cp, 'Dari dagu ke bawah', x0 + 34, y0 + 210 + oy, 28, 500, GREY, fa)
            text(cp, '±1–2 cm', x0 + 34, y0 + 248 + oy, 28, 500, GREY, fa * 0.85)
            line(cp, x0 + 34, y0 + 302 + oy, x0 + pw - 34, y0 + 302 + oy, 1.5, (0.78, 0.76, 0.72), pa, pa)
            if t >= T_CTA:
                ca = eo((t - T_CTA) / 0.35)
                w = text(cp, 'KLIK BEG KUNING', x0 + 34, y0 + 330 + oy, 44, 800, CHAR, ca)
                b = soft_bob(t, T_KLIK + 0.3)
                arrow(cp, x0 + pw - 40, y0 + 326 + b, x0 + pw - 40, y0 + 384 + b, 3, (0.85, 0.62, 0.0), ca, eo((t - T_KLIK) / 0.35), head=13)
                rrect(cp, x0 + 34, y0 + 386 + oy, w * eo((t - T_CTA - 0.1) / 0.5), 6, 3, YEL, ca)
    grade = make_grade(contrast=1.0, sat=0.97, warm=0.018, lift=0.02, sharpen=0.3)
    return segs, [ov], grade, 0.27

# =====================================================================
# VIDEO 04 — HIGH-RETENTION MINIMAL COMMERCIAL
# =====================================================================
def v4():
    P = lambda t0, z0, z1, c0, c1, d=0.22: [(t0, z0, *c0), (t0 + d, z1, *c1)]
    segs = [
        Seg(0, 0.9, i=2, s0=1.0, s1=1.92, keys=[(0, 1.6, 380, 560), (0.9, 1.2, 380, 600)], ease=eo),
        Seg(0.9, 2.0, i=4, s0=0.5, s1=1.6, keys=[(0.9, 1.15, 380, 620), (1.58, 1.15, 380, 620), (1.8, 1.3, 400, 600), (2.0, 1.3, 400, 600)], ease=eo),
        Seg(2.0, 2.95, i=0, s0=0.3, s1=1.25, keys=[(2.0, 1.1, 360, 640), (2.95, 1.16, 360, 640)]),
        Seg(2.95, 5.9, i=1, s0=0, s1=1.92, keys=[(2.95, 1.05, 360, 640), (4.05, 1.05, 340, 660), (4.3, 1.32, 300, 700), (5.9, 1.36, 300, 700)], ease=eo),
        Seg(5.9, 7.45, i=2, s0=0, s1=0.95, keys=[(5.9, 1.25, 380, 620), (7.45, 1.12, 380, 620)]),
        Seg(7.45, 8.85, i=0, s0=1.25, s1=1.92, keys=[(7.45, 1.15, 380, 640), (7.62, 1.28, 390, 620), (8.85, 1.3, 390, 620)], ease=eo),
        Seg(8.85, 11.85, i=3, s0=0, s1=1.92, keys=[(8.85, 1.1, 400, 760), (9.1, 1.5, 430, 960), (10.7, 1.5, 450, 960), (10.95, 1.12, 420, 760), (11.85, 1.15, 420, 760)], ease=eo),
        Seg(11.85, END, kind='canvas', place=(1.2, 330, 280), keys=[(11.85, 1.0), (16.68, 1.0), (16.98, 1.06), (20, 1.07)], anchor=(720, 900), ease=eo),
    ]
    def kw(c, a_txt, b_txt, t, t0, t1, y=250, size=56):
        a = fade(t, t0, t1, 0.12, 0.12)
        s = 0.94 + 0.06 * eo((t - t0) / 0.2)
        c.save(); c.translate(80, y); c.scale(s, s)
        w = text(c, a_txt, 0, 0, size, 800, WHITE, a)
        if b_txt: text(c, b_txt, w + 16, 0, size, 800, YEL, a)
        c.restore()
    def box(c, e, t, name, t0, t1, label, bw, bh, off=(0, 0)):
        if not (t0 <= t <= t1): return
        a = fade(t, t0, t1, 0.15, 0.15)
        tx, ty = e.seg.pt(t, name, off)
        brackets(c, tx, ty, bw, bh, 28, 3, WHITE, a, (t - t0) / 0.3)
        text(c, label, tx - bw / 2, ty + bh / 2 + 22, 36, 800, YEL, a)
    def ov(e):
        t, c = e.t, e.cs
        a = fade(t, 0.15, 2.85, 0.12, 0.15)
        s = 0.92 + 0.08 * eo((t - 0.15) / 0.25)
        c.save(); c.translate(80, 250); c.scale(s, s)
        text(c, 'Sekali Sarung,', 0, 0, 72, 800, WHITE, a)
        text(c, 'Terus Siap.', 0, 88, 72, 800, YEL, a * eo((t - 1.55) / 0.15))
        c.restore()
        kw(c, 'Berdagu', 'Samir Ribbed', t, 2.97, 4.05, size=50)
        if e.seg.i == 1: box(c, e, t, 'rose_chin', 4.15, 5.85, 'BERDAGU', 190, 150, (-6, 20))
        kw(c, 'Kain', 'Lembut', t, 6.12, 6.94)
        kw(c, 'Sejuk,', 'Tak Panas', t, 6.97, 8.8)
        if e.seg.i == 3: box(c, e, t, 'navy_tex', 9.0, 10.68, 'TEKSTUR RIBBED', 230, 210)
        kw(c, 'Jahitan', 'Kemas', t, 10.72, 11.82)
        if t >= 11.85:
            cp = e.cp
            x0, x1 = 80, 380
            a = eo((t - T_CHART) / 0.3)
            text(cp, 'PANJANG DEPAN', x0, 560, 28, 600, GREY, a, track=0.1)
            line(cp, x0, 612, x1, 612, 2.5, CHAR, a, a)
            for k, (s_, v, ts) in enumerate(SIZES):
                ra = eo((t - ts) / 0.22); y = 642 + k * 96
                sc = 1 + 0.08 * (1 - ra)
                text(cp, s_, x0, y, 44, 800, CHAR, ra)
                val(cp, v, x1, y, 44, ra)
                line(cp, x0, y + 72, x1, y + 72, 1.5, (0.8, 0.8, 0.8), ra, ra)
            fa = eo((t - 14.56) / 0.3)
            text(cp, 'Dari dagu ke bawah', x0, 950, 28, 500, GREY, fa)
            text(cp, '±1–2 cm', x0, 988, 28, 500, GREY, fa * 0.85)
            dim_line(cp, e.seg, t, x_off=-215)
            if t >= T_CTA:
                ca = eo((t - T_CTA) / 0.25)
                sc = 1 + 0.05 * math.sin(clamp((t - T_KLIK) / 0.5) * math.pi)
                cp.save(); cp.translate(80, 1478); cp.scale(sc, sc)
                w = text_w(cp, 'KLIK BEG KUNING', 56, 800)
                rrect(cp, -6, 28, (w + 12) * eo((t - T_CTA) / 0.4), 20, 4, YEL, ca)
                text(cp, 'KLIK BEG KUNING', 0, 0, 56, 800, CHAR, ca)
                cp.restore()
                b = soft_bob(t, T_KLIK + 0.3)
                ax = 80 + w + 34
                arrow(cp, ax, 1474 + b, ax, 1536 + b, 3.5, CHAR, ca, eo((t - T_KLIK) / 0.3), head=15)
    grade = make_grade(contrast=1.07, sat=1.04)
    return segs, [ov], grade, 0.0

VIDS = {'v1': v1, 'v2': v2, 'v3': v3, 'v4': v4}
NAMES = {'v1': 'VIDEO01_Premium_Editorial', 'v2': 'VIDEO02_Modern_Demo', 'v3': 'VIDEO03_Clean_Fashion', 'v4': 'VIDEO04_High_Retention'}

if __name__ == '__main__':
    import os
    os.makedirs(SCR + 'out', exist_ok=True)
    key = sys.argv[1]
    segs, ovs, grade, xf = VIDS[key]()
    if len(sys.argv) > 2:  # stills check
        times = [float(x) for x in sys.argv[2].split(',')]
        res = run(key, segs, ovs, grade, xf, frames=[int(round(x * FPS)) for x in times])
        tiles = [cv2.resize(res[k], (360, 640)) for k in sorted(res)]
        while len(tiles) % 6: tiles.append(np.zeros_like(tiles[0]))
        rows = [np.hstack(tiles[i:i + 6]) for i in range(0, len(tiles), 6)]
        cv2.imwrite(SCR + f'out/{key}_check.jpg', cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 85])
        for k in sorted(res): cv2.imwrite(SCR + f'out/{key}_f{k}.png', cv2.cvtColor(res[k], cv2.COLOR_RGB2BGR))
    else:
        print(run(key, segs, ovs, grade, xf, out=SCR + f'out/{NAMES[key]}.mp4'))
