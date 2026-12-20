"""Minimal premium vertical promo renderer (1080x1920 @30fps, PIL -> ffmpeg).

Single full-screen source per frame (no PIP). Camera = rect (cx, cy, h) in
source pixels, interpolated per shot. Overlays: captions, tracked pointers,
size chart, CTA. Overlay vectors are drawn at 2x then downsampled for AA.
"""
import math, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

W, H, FPS, N = 1080, 1920, 30, 600
SS = 2  # supersample for vector overlays
FONT_DIR = "/usr/share/fonts/opentype/inter/"
CREAM = (243, 239, 233)
CHAR = (28, 28, 28)
WHITE = (250, 248, 244)
YELLOW = (242, 194, 48)

_fc = {}
def font(weight, size):
    k = (weight, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONT_DIR + f"Inter-{weight}.otf", size)
    return _fc[k]

# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_io(t): t = clamp(t); return t * t * (3 - 2 * t)
def ease_out(t): t = clamp(t); return 1 - (1 - t) ** 3
def lerp(a, b, t): return a + (b - a) * t

# ---------------------------------------------------------------- sources
def load_source(path, crop=None, pad=0, feather=0, bg=CREAM, up=2, grade=None):
    im = Image.open(path).convert("RGB")
    if crop: im = im.crop(crop)
    if grade: im = grade(im)
    w, h = im.size
    if pad:
        canvas = Image.new("RGB", (w + 2 * pad, h + 2 * pad), bg)
        mask = Image.new("L", (w, h), 255)
        if feather:
            md = ImageDraw.Draw(mask)
            for i in range(feather):
                v = int(255 * (i / feather) ** 1.5)
                md.rectangle([i, i, w - 1 - i, h - 1 - i], outline=v)
        canvas.paste(im, (pad, pad), mask)
        im = canvas
    im = im.resize((im.width * up, im.height * up), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=40, threshold=2))
    return {"im": im, "off": pad, "up": up}

def grade_fn(contrast=1.0, color=1.0, bright=1.0, warm=0):
    def g(im):
        im = ImageEnhance.Contrast(im).enhance(contrast)
        im = ImageEnhance.Color(im).enhance(color)
        im = ImageEnhance.Brightness(im).enhance(bright)
        if warm:
            r, gg, b = im.split()
            r = r.point(lambda v: min(255, v + warm))
            b = b.point(lambda v: max(0, v - warm))
            im = Image.merge("RGB", (r, gg, b))
        return im
    return g

# ---------------------------------------------------------------- camera
class Shot:
    def __init__(self, t0, t1, src, a, b, ease=ease_io, trans=None, punch=None):
        self.t0, self.t1, self.src, self.a, self.b = t0, t1, src, a, b
        self.ease, self.trans, self.punch = ease, trans, punch

    def rect(self, t):
        k = self.ease((t - self.t0) / max(1e-6, self.t1 - self.t0))
        cx, cy, h = (lerp(self.a[i], self.b[i], k) for i in range(3))
        if self.punch:  # list of (time, scale) instant-ish punch-ins
            s = 1.0
            for pt, ps in self.punch:
                if t >= pt: s = lerp(s, ps, ease_out((t - pt) / 0.18))
            h /= s
        return cx, cy, h

    def to_screen(self, t, x, y):
        cx, cy, h = self.rect(t)
        w = h * W / H
        return ((x - (cx - w / 2)) / w * W, (y - (cy - h / 2)) / h * H)

    def render(self, t):
        cx, cy, h = self.rect(t)
        w = h * W / H
        s = self.src; u = s["up"]; o = s["off"]
        x0, y0 = (cx - w / 2 + o) * u, (cy - h / 2 + o) * u
        return s["im"].transform((W, H), Image.EXTENT,
                                 (x0, y0, x0 + w * u, y0 + h * u), Image.BICUBIC)

# ---------------------------------------------------------------- overlay helpers
def text_size(txt, f, track=0):
    if not track:
        b = f.getbbox(txt); return b[2] - b[0], b[3]
    return sum(f.getlength(c) + track for c in txt) - track, f.getbbox(txt)[3]

def draw_text(d, xy, txt, f, fill, track=0, anchor="la", shadow=None):
    x, y = xy
    tw, _ = text_size(txt, f, track)
    if anchor[0] == "m": x -= tw / 2
    elif anchor[0] == "r": x -= tw
    def put(dx, dy, col):
        if not track:
            d.text((x + dx, y + dy), txt, font=f, fill=col); return
        cx = x
        for c in txt:
            d.text((cx + dx, y + dy), c, font=f, fill=col); cx += f.getlength(c) + track
    if shadow: put(0, 3, shadow)
    put(0, 0, fill)
    return tw

def alpha(col, a): return (*col[:3], int(255 * clamp(a)))

def polyline_partial(pts, frac):
    segs = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    L = sum(segs) * clamp(frac); out = [pts[0]]
    for i, s in enumerate(segs):
        if L >= s: out.append(pts[i + 1]); L -= s
        else:
            if s > 0:
                k = L / s
                out.append((lerp(pts[i][0], pts[i + 1][0], k), lerp(pts[i][1], pts[i + 1][1], k)))
            break
    return out

# ---------------------------------------------------------------- overlay elements
class Caption:
    """Compact keyword caption. anim: fade | slide | reveal | scale. underline: bool"""
    def __init__(self, t0, t1, lines, x, y, size=48, weight="Bold", color=WHITE,
                 accent=None, align="la", anim="fade", underline=False, ucol=YELLOW,
                 shadow=None, lh=1.12, track=0):
        self.__dict__.update(locals()); del self.__dict__["self"]

    def draw(self, d, t):
        if not (self.t0 <= t < self.t1): return
        a_in = ease_out((t - self.t0) / 0.28); a_out = clamp((self.t1 - t) / 0.2)
        a = min(a_in, a_out)
        dy = (1 - a_in) * 24 if self.anim == "slide" else 0
        f = font(self.weight, self.size * SS)
        y = self.y * SS + dy * SS
        maxw = 0
        for i, ln in enumerate(self.lines):
            col = self.accent if (self.accent and i == len(self.lines) - 1 and len(self.lines) > 1) else self.color
            if self.anim == "reveal":  # left-to-right word reveal
                words = ln.split(" "); n = len(words)
                k = clamp((t - self.t0 - i * 0.12) / 0.35)
                ln = " ".join(words[:max(1, math.ceil(k * n))]) if k > 0 else ""
            sh = alpha(self.shadow, a * 0.45) if self.shadow else None
            tw = draw_text(d, (self.x * SS, y), ln, f, alpha(col, a), self.track * SS, self.align, sh)
            maxw = max(maxw, tw)
            y += self.size * self.lh * SS
        if self.underline:
            k = ease_out((t - self.t0 - 0.15) / 0.45) * a_out
            uy = y + 8 * SS
            ux = self.x * SS
            if self.align[0] == "m": ux -= maxw / 2
            elif self.align[0] == "r": ux -= maxw
            uw = min(maxw, 140 * SS) * k
            d.rectangle([ux, uy, ux + uw, uy + 4 * SS], fill=alpha(self.ucol, a_out))

class Pointer:
    """Editorial annotation: label + hairline that tracks a source point.
    style: line | arrow | box"""
    def __init__(self, t0, t1, shot, target, label, lx, ly, color=WHITE, style="line",
                 box=None, size=36, shadow=None, side="left"):
        self.__dict__.update(locals()); del self.__dict__["self"]

    def draw(self, d, t):
        if not (self.t0 <= t < self.t1): return
        a_out = clamp((self.t1 - t) / 0.2)
        k = ease_out((t - self.t0) / 0.45)
        tx, ty = self.shot.to_screen(t, *self.target) if self.target else (0, 0)
        f = font("Bold", self.size * SS)
        tw, _ = text_size(self.label, f)
        lw = tw / SS
        la = clamp((t - self.t0) / 0.3) * a_out
        sh = alpha(self.shadow, la * 0.45) if self.shadow else None
        draw_text(d, (self.lx * SS, self.ly * SS), self.label, f, alpha(self.color, la), shadow=sh)
        col = alpha(self.color, a_out)
        lw_px = 3 * SS
        if self.style == "box" and self.box:
            (x0, y0), (x1, y1) = (self.shot.to_screen(t, *self.box[0]), self.shot.to_screen(t, *self.box[1]))
            # draw box progressively (perimeter reveal)
            pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
            pp = polyline_partial([(x * SS, y * SS) for x, y in pts], k)
            if len(pp) > 1: d.line(pp, fill=col, width=lw_px, joint="curve")
            # short connector from label underline to box edge
            ux = self.lx + (lw if self.side == "left" else 0)
            uy = self.ly + self.size * 1.25
            pts2 = [(self.lx * SS, uy * SS), (ux * SS, uy * SS)]
            d.line(polyline_partial(pts2, k), fill=col, width=lw_px)
            return
        uy = self.ly + self.size * 1.25
        if self.side == "left":
            p0, p1 = (self.lx, uy), (self.lx + lw, uy)
        else:
            p0, p1 = (self.lx + lw, uy), (self.lx, uy)
        pts = [(p0[0] * SS, p0[1] * SS), (p1[0] * SS, p1[1] * SS), (tx * SS, ty * SS)]
        # stop the line a touch before the target so it never hides the detail
        ex, ey = pts[2]; bx, by = pts[1]
        dist = math.dist(pts[1], pts[2])
        if dist > 30 * SS:
            g = 14 * SS / dist
            pts[2] = (lerp(ex, bx, g), lerp(ey, by, g))
        pp = polyline_partial(pts, k)
        if len(pp) > 1: d.line(pp, fill=col, width=lw_px, joint="curve")
        if self.style == "arrow" and k >= 0.98:
            ex, ey = pts[2]; bx, by = pts[1]
            ang = math.atan2(ey - by, ex - bx); hl = 18 * SS
            for s in (-1, 1):
                a2 = ang + math.pi - s * 0.45
                d.line([(ex, ey), (ex + hl * math.cos(a2), ey + hl * math.sin(a2))], fill=col, width=lw_px)

SIZE_ROWS = [("Lilit dada", '57.5"'), ("Panjang baju", '26.5"'),
             ("Pinggang seluar", '26–43"'), ("Panjang seluar", '38.5"')]
SIZE_NOTE = "Pinggang getah stretch · rujukan sahaja, ralat 1–2 inci"

class SizeChart:
    """style: table | grid | centered | compact"""
    def __init__(self, t0, x, y, w, style="table", color=CHAR, sub=(90, 86, 80), rule=(200, 194, 186),
                 accent=YELLOW, panel=None):
        self.__dict__.update(locals()); del self.__dict__["self"]

    def draw(self, d, t):
        if t < self.t0: return
        S = SS; x, y, w = self.x * S, self.y * S, self.w * S
        fh, fl, fv, fn = font("ExtraBold", 42 * S), font("Medium", 34 * S), font("Bold", 40 * S), font("Medium", 26 * S)
        def A(i): return clamp((t - self.t0 - 0.08 * i) / 0.35)
        if self.panel:
            pa = A(0)
            ph = {"table": 450, "grid": 450, "centered": 470, "compact": 400}[self.style] * S
            d.rounded_rectangle([x - 36 * S, y - 32 * S, x + w + 36 * S, y + ph], 18 * S,
                                fill=alpha(self.panel, pa * 0.92))
        a = A(0)
        if self.style in ("table", "compact"):
            draw_text(d, (x, y), "FREE SIZE", fh, alpha(self.color, a), track=2 * S)
            draw_text(d, (x + w, y + 10 * S), "unit: inci", fn, alpha(self.sub, a), anchor="ra")
            yy = y + 74 * S
            rh = 68 * S if self.style == "table" else 60 * S
            for i, (lab, val) in enumerate(SIZE_ROWS):
                ai = A(i + 1)
                d.line([(x, yy), (x + w * ease_out(ai), yy)], fill=alpha(self.rule, ai), width=2 * S)
                draw_text(d, (x, yy + 14 * S), lab, fl, alpha(self.color, ai))
                draw_text(d, (x + w, yy + 12 * S), val, fv, alpha(self.color, ai), anchor="ra")
                yy += rh
            d.line([(x, yy), (x + w * ease_out(A(5)), yy)], fill=alpha(self.rule, A(5)), width=2 * S)
            draw_text(d, (x, yy + 16 * S), SIZE_NOTE, fn, alpha(self.sub, A(6)))
        elif self.style == "grid":
            draw_text(d, (x, y), "FREE SIZE", fh, alpha(self.color, a), track=2 * S)
            d.rectangle([x, y + 58 * S, x + 64 * S * ease_out(a), y + 62 * S], fill=alpha(self.accent, a))
            cw = w / 2; yy = y + 96 * S
            fbig = font("ExtraBold", 50 * S); flab = font("Medium", 30 * S)
            for i, (lab, val) in enumerate(SIZE_ROWS):
                ai = A(i + 1); cx = x + (i % 2) * cw; cy = yy + (i // 2) * 128 * S
                draw_text(d, (cx, cy), val, fbig, alpha(self.color, ai))
                draw_text(d, (cx, cy + 62 * S), lab, flab, alpha(self.sub, ai))
            draw_text(d, (x, yy + 262 * S), SIZE_NOTE, fn, alpha(self.sub, A(6)))
        elif self.style == "centered":
            mx = x + w / 2
            draw_text(d, (mx, y), "FREE SIZE", fh, alpha(self.color, a), track=3 * S, anchor="ma")
            yy = y + 80 * S
            for i, (lab, val) in enumerate(SIZE_ROWS):
                ai = A(i + 1)
                draw_text(d, (mx - 18 * S, yy), lab, fl, alpha(self.sub, ai), anchor="ra")
                draw_text(d, (mx + 18 * S, yy - 2 * S), val, fv, alpha(self.color, ai))
                yy += 62 * S
            d.line([(mx - 60 * S, yy + 8 * S), (mx + 60 * S, yy + 8 * S)], fill=alpha(self.rule, A(5)), width=2 * S)
            draw_text(d, (mx, yy + 26 * S), SIZE_NOTE, fn, alpha(self.sub, A(6)), anchor="ma")

class CTA:
    """KLIK BEG KUNING + one thin downward arrow. style: left | center | strong"""
    def __init__(self, t0, x, y, style="left", color=CHAR, accent=YELLOW, size=52, arrow_len=70):
        self.__dict__.update(locals()); del self.__dict__["self"]

    def draw(self, d, t):
        if t < self.t0: return
        S = SS; a = ease_out((t - self.t0) / 0.35)
        f = font("ExtraBold" if self.style == "strong" else "Bold", self.size * S)
        txt = "KLIK BEG KUNING"
        anchor = "ma" if self.style == "center" else "la"
        sc = 1.0
        if self.style == "strong":  # gentle one-off emphasis pulse
            p = clamp((t - self.t0 - 0.35) / 0.5); sc = 1 + 0.05 * math.sin(math.pi * p)
            f = font("ExtraBold", int(self.size * sc * S))
        dy = (1 - a) * 20 * S
        tw = draw_text(d, (self.x * S, self.y * S + dy), txt, f, alpha(self.color, a), track=1 * S, anchor=anchor)
        x0 = self.x * S - (tw / 2 if anchor == "ma" else 0)
        # yellow accent bar under text
        k = ease_out((t - self.t0 - 0.2) / 0.4)
        by = self.y * S + (self.size * 1.18) * S
        d.rectangle([x0, by, x0 + tw * k, by + 6 * S], fill=alpha(self.accent, a))
        # thin downward arrow (gentle bob)
        bob = 6 * S * math.sin((t - self.t0) * 2 * math.pi / 1.4) if t > self.t0 + 0.6 else 0
        ax = x0 + 24 * S if self.style != "center" else self.x * S
        ay0 = by + 26 * S + bob; ay1 = ay0 + self.arrow_len * S * ease_out((t - self.t0 - 0.3) / 0.4)
        col = alpha(self.color, a)
        if ay1 > ay0 + 4:
            d.line([(ax, ay0), (ax, ay1)], fill=col, width=3 * S)
            if ay1 - ay0 > self.arrow_len * S * 0.95:
                for s in (-1, 1):
                    d.line([(ax, ay1), (ax + s * 16 * S, ay1 - 18 * S)], fill=col, width=3 * S)

# ---------------------------------------------------------------- render
def render(shots, overlays, out_path, audio, crf=20):
    proc = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-i", audio, "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-frames:v", str(N), "-t", "20", out_path], stdin=subprocess.PIPE)
    thumbs = {}
    for fi in range(N):
        t = fi / FPS
        cur = [s for s in shots if s.t0 <= t < s.t1] or [shots[-1]]
        sh = cur[-1]
        frame = sh.render(t)
        if sh.trans and t < sh.t0 + sh.trans:  # crossfade from previous shot
            prev = [s for s in shots if s.t1 == sh.t0]
            if prev:
                k = ease_io((t - sh.t0) / sh.trans)
                frame = Image.blend(prev[0].render(t), frame, k)
        live = [o for o in overlays if getattr(o, "t0", 0) <= t < getattr(o, "t1", 99)]
        if live:
            ov = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            for o in live: o.draw(d, t)
            ov = ov.resize((W, H), Image.LANCZOS)
            frame = frame.convert("RGBA"); frame.alpha_composite(ov); frame = frame.convert("RGB")
        if fi in (15, 60, 150, 300, 340, 372, 400, 470, 560, 599):
            thumbs[fi] = frame.copy()
        proc.stdin.write(frame.tobytes())
    proc.stdin.close(); proc.wait()
    return thumbs
