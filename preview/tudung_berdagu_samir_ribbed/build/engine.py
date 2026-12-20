import cv2, numpy as np, cairo, json, math, subprocess, sys

W, H, FPS, N = 1080, 1920, 30, 600
SCR = '/tmp/claude-0/s/629195953684/scratchpad/'
SRC = SCR + 'src/'
SFPS = 96
TRACKS = json.load(open(SCR + 'build/tracks.json'))
STILL_PATH = '/root/.claude/uploads/3d37a653-34d4-5480-820c-792afb070666/f73d3b61-image.jpg'

WHITE = (1, 1, 1)
WARM = (1.0, 0.976, 0.94)
YEL = (1.0, 0.82, 0.18)
CHAR = (0.13, 0.13, 0.14)
CREAM = (0.985, 0.965, 0.93)

# ---------------- easing / helpers ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eio(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def lerp(a, b, p): return a + (b - a) * p
def fade(t, t0, t1, fi=0.25, fo=0.2):
    if t < t0 or t > t1: return 0.0
    return min(eo((t - t0) / fi), eo((t1 - t) / fo) if fo > 0 else 1.0)

# ---------------- sources ----------------
_shots = {}
def shot(i):
    if i not in _shots:
        cap = cv2.VideoCapture(SRC + f'shot{i}.mp4'); fr = []
        while True:
            ok, f = cap.read()
            if not ok: break
            fr.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
        _shots[i] = fr
    return _shots[i]

_still = None
def still():
    """original product photo cropped to 9:16 (650x1155), RGBA with soft side/bottom feather"""
    global _still
    if _still is None:
        im = cv2.cvtColor(cv2.imread(STILL_PATH), cv2.COLOR_BGR2RGB)[:, :650].astype(np.float32)
        h, w = im.shape[:2]
        a = np.ones((h, w), np.float32)
        fb = 150; a[h - fb:] *= np.linspace(1, 0, fb)[:, None] ** 1.5
        fl = 70; a[:, :fl] *= np.linspace(0, 1, fl)[None, :] ** 1.2
        fr = 50; a[:, w - fr:] *= np.linspace(1, 0, fr)[None, :] ** 1.2
        _still = (im, a)
    return _still

SHOT_NAME = {0: 'nude', 1: 'rose', 2: 'maroon', 3: 'navy', 4: 'peach'}

# ---------------- segments ----------------
class Seg:
    """kind 'shot': plays shot i from s0..s1 (seconds) over t0..t1; keys = [(t, z, cx, cy)]
       kind 'canvas': product photo on white canvas; place=(k, ox, oy); keys=[(t, z)] zoom about (ax, ay)"""
    def __init__(self, t0, t1, kind='shot', i=0, s0=0.0, s1=1.92, keys=None, place=None, anchor=(540, 960), ease=eio):
        self.t0, self.t1, self.kind, self.i, self.s0, self.s1 = t0, t1, kind, i, s0, s1
        self.keys = keys or [(t0, 1.0, 360, 640)]
        self.place, self.anchor, self.ease = place, anchor, ease

    def _key(self, t):
        ks = self.keys
        if t <= ks[0][0]: return ks[0][1:]
        for a, b in zip(ks, ks[1:]):
            if t <= b[0]:
                p = self.ease((t - a[0]) / max(1e-6, b[0] - a[0]))
                return tuple(lerp(x, y, p) for x, y in zip(a[1:], b[1:]))
        return ks[-1][1:]

    def n_at(self, t):
        p = (t - self.t0) / (self.t1 - self.t0)
        s = lerp(self.s0, self.s1, clamp(p))
        return int(clamp(round(s * SFPS), 0, 184))

    def M(self, t):
        if self.kind == 'shot':
            z, cx, cy = self._key(t)
            sc = 1.5 * z
            hw, hh = 540 / sc, 960 / sc
            cx = clamp(cx, hw, 720 - hw); cy = clamp(cy, hh, 1280 - hh)
            return np.array([[sc, 0, 540 - cx * sc], [0, sc, 960 - cy * sc]], np.float32)
        k, ox, oy = self.place
        z = self._key(t)[0]
        ax, ay = self.anchor
        # photo->canvas then zoom about anchor
        return np.array([[k * z, 0, (ox - ax) * z + ax], [0, k * z, (oy - ay) * z + ay]], np.float32)

    def render(self, t):
        M = self.M(t)
        if self.kind == 'shot':
            f = shot(self.i)[self.n_at(t)]
            return cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        im, a = still()
        rgb = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LANCZOS4, borderValue=(254, 254, 254))
        al = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)[..., None]
        out = rgb * al + 254 * (1 - al)
        return np.clip(out, 0, 255).astype(np.uint8)

    def pt(self, t, name, off=(0, 0)):
        """tracked source point -> output coords"""
        if self.kind == 'shot':
            x, y = TRACKS[name][self.n_at(t)]
        else:
            x, y = name  # photo coords given directly
        x += off[0]; y += off[1]
        M = self.M(t)
        return (M[0, 0] * x + M[0, 2], M[1, 1] * y + M[1, 2])

# ---------------- grading ----------------
def make_grade(contrast=1.0, sat=1.0, warm=0.0, lift=0.0, sharpen=0.35):
    x = np.arange(256, dtype=np.float32) / 255
    y = 0.5 + (x - 0.5) * contrast
    y = lift + y * (1 - lift)
    lr = np.clip((y * (1 + warm)) * 255, 0, 255).astype(np.uint8)
    lg = np.clip(y * 255, 0, 255).astype(np.uint8)
    lb = np.clip((y * (1 - warm)) * 255, 0, 255).astype(np.uint8)
    lut = np.stack([lr, lg, lb], 1)[:, None, :].reshape(256, 1, 3)
    def g(img, footage=True):
        if not footage:
            return img
        if sharpen > 0:
            bl = cv2.GaussianBlur(img, (0, 0), 1.4)
            img = cv2.addWeighted(img, 1 + sharpen, bl, -sharpen, 0)
        img = cv2.LUT(img, lut)
        if sat != 1.0:
            gr = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)[..., None].astype(np.float32)
            img = np.clip(gr + (img.astype(np.float32) - gr) * sat, 0, 255).astype(np.uint8)
        return img
    return g

# ---------------- cairo drawing ----------------
FONTS = {800: "Inter ExtraBold", 700: "Inter", 600: "Inter SemiBold", 500: "Inter Medium"}
def font(c, size, wt=700):
    fam = FONTS[wt]
    c.select_font_face(fam, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if wt == 700 else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)

def text_w(c, s, size, wt=700, track=0.0):
    font(c, size, wt)
    if track == 0: return c.text_extents(s).x_advance
    return sum(c.text_extents(ch).x_advance for ch in s) + track * size * (len(s) - 1)

def text(c, s, x, y, size, wt=700, col=WHITE, a=1.0, align='l', track=0.0, reveal=1.0):
    """y = cap-top of the text line. reveal: left-to-right wipe 0..1"""
    if a <= 0.001: return 0
    font(c, size, wt)
    w = text_w(c, s, size, wt, track)
    if align == 'c': x -= w / 2
    elif align == 'r': x -= w
    cap = size * 0.727  # Inter cap height
    c.save()
    if reveal < 1:
        c.rectangle(x - 4, y - size, (w + 8) * eo(reveal), size * 2.2); c.clip()
    c.set_source_rgba(*col, a)
    if track == 0:
        c.move_to(x, y + cap); c.show_text(s)
    else:
        cx = x
        for ch in s:
            c.move_to(cx, y + cap); c.show_text(ch)
            cx += c.text_extents(ch).x_advance + track * size
    c.restore()
    return w

def line(c, x0, y0, x1, y1, w=3, col=WHITE, a=1.0, p=1.0):
    if a <= 0.001 or p <= 0.001: return
    c.set_source_rgba(*col, a); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(x0, y0); c.line_to(lerp(x0, x1, p), lerp(y0, y1, p)); c.stroke()

def arrow(c, x0, y0, x1, y1, w=3, col=WHITE, a=1.0, p=1.0, head=18):
    if a <= 0.001 or p <= 0.001: return
    ex, ey = lerp(x0, x1, p), lerp(y0, y1, p)
    line(c, x0, y0, ex, ey, w, col, a)
    ang = math.atan2(ey - y0, ex - x0)
    hp = eo((p - 0.6) / 0.4)
    if hp > 0:
        for s in (-1, 1):
            aa = ang + math.pi + s * math.radians(32)
            line(c, ex, ey, ex + math.cos(aa) * head * hp, ey + math.sin(aa) * head * hp, w, col, a)

def brackets(c, cx, cy, bw, bh, L=26, w=3, col=WHITE, a=1.0, p=1.0):
    if a <= 0.001: return
    x0, y0, x1, y1 = cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2
    l = L * eo(p)
    c.set_source_rgba(*col, a); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_SQUARE)
    for (x, y, dx, dy) in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
        c.move_to(x + dx * l, y); c.line_to(x, y); c.line_to(x, y + dy * l)
    c.stroke()

def rrect(c, x, y, w, h, r, col, a):
    if a <= 0.001: return
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path(); c.set_source_rgba(*col, a); c.fill()

# ---------------- compositing ----------------
def surf_to_np(s):
    buf = np.ndarray((H, W, 4), np.uint8, s.get_data())
    return buf  # BGRA premultiplied

def composite(base, shadow_s, plain_s, shadow_strength=0.5):
    out = base.astype(np.float32)
    sh = surf_to_np(shadow_s)
    if sh[..., 3].any():
        a = sh[..., 3].astype(np.float32) / 255
        blur = cv2.GaussianBlur(a, (0, 0), 5)
        blur = np.roll(blur, 3, axis=0)
        sa = (blur * shadow_strength)[..., None]
        out = out * (1 - sa)
        out = out * (1 - a[..., None]) + sh[..., [2, 1, 0]].astype(np.float32)
    pl = surf_to_np(plain_s)
    if pl[..., 3].any():
        a = pl[..., 3].astype(np.float32)[..., None] / 255
        out = out * (1 - a) + pl[..., [2, 1, 0]].astype(np.float32)
    return np.clip(out, 0, 255).astype(np.uint8)

# ---------------- video runner ----------------
class Env:
    def __init__(self, t, seg, cs, cp):
        self.t, self.seg, self.cs, self.cp = t, seg, cs, cp

def run(name, segs, overlays, grade, xfade=0.0, out=None, audio=SCR + 'vo/vo_final.wav', frames=None):
    out = out or SCR + f'out/{name}.mp4'
    cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p',
           '-profile:v', 'high', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-frames:v', str(N), '-t', '20', '-movflags', '+faststart', out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE) if frames is None else None
    stills = {}
    rng = range(N) if frames is None else frames
    for fi in rng:
        t = fi / FPS
        seg = next(s for s in segs if s.t0 <= t < s.t1) if t < segs[-1].t1 else segs[-1]
        img = grade(seg.render(t), seg.kind == 'shot')
        if xfade > 0:
            idx = segs.index(seg)
            if idx > 0 and t - seg.t0 < xfade:
                prev = segs[idx - 1]
                pimg = grade(prev.render(min(t, prev.t1 + xfade)), prev.kind == 'shot')
                p = eio((t - seg.t0) / xfade)
                img = cv2.addWeighted(pimg, 1 - p, img, p, 0)
        ss = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); sp = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        cs, cp = cairo.Context(ss), cairo.Context(sp)
        for c in (cs, cp): c.set_antialias(cairo.ANTIALIAS_BEST)
        env = Env(t, seg, cs, cp)
        for ov in overlays: ov(env)
        ss.flush(); sp.flush()
        img = composite(img, ss, sp)
        if proc: proc.stdin.write(img.tobytes())
        else: stills[fi] = img
    if proc:
        proc.stdin.close(); proc.wait()
        return out
    return stills
