"""Frame compositor: one full-screen plate at a time + cairo vector overlays.
No picture-in-picture: every shot fills the 1080x1920 frame.
"""
import math, os, subprocess, numpy as np, cairo

W, H, FPS, DUR = 1080, 1920, 30, 20.0
NF = int(DUR * FPS)
PW, PH = 1296, 2304            # plate size (1.2x the frame, gives reframing headroom)
SAFE = dict(l=80, r=W - 180, t=180, b=H - 320)

CHAR = (0.11, 0.11, 0.12)
WHITE = (1, 1, 1)
CREAM = (0.98, 0.96, 0.92)
YELLOW = (0.98, 0.78, 0.12)


def ease(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(1.0, max(0.0, x)); return 1 - (1 - x) ** 3


# ------------------------------------------------------------------ plates
class Plate:
    """Sequential reader of a plate starting at an offset (seconds)."""
    def __init__(self, path, offset):
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{offset:.3f}", "-i", path,
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = None; self.idx = -1

    def get(self, i):
        while self.idx < i:
            buf = self.p.stdout.read(PW * PH * 3)
            if len(buf) < PW * PH * 3:
                break                                   # plate ended: hold last frame
            self.last = np.frombuffer(buf, np.uint8).reshape(PH, PW, 3); self.idx += 1
        return self.last

    def close(self):
        self.p.stdout.close(); self.p.kill(); self.p.wait()


def crop(img, z, cx, cy):
    """z=1 shows the whole plate; cx,cy = normalised centre in plate."""
    from PIL import Image
    cw, ch = PW / z, PH / z
    x0 = min(max(cx * PW - cw / 2, 0), PW - cw); y0 = min(max(cy * PH - ch / 2, 0), PH - ch)
    im = Image.fromarray(img).resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
    return np.asarray(im), (x0, y0, cw, ch)


def plate_to_frame(pt, box):
    x0, y0, cw, ch = box
    return ((pt[0] - x0) * W / cw, (pt[1] - y0) * H / ch)


# ------------------------------------------------------------------ point tracking
_track_cache = {}


def track(plate, offset, n, p0):
    """Lucas-Kanade track of one plate point over n frames from offset. Returns list of (x,y) in plate px."""
    import cv2
    key = (plate, offset, n, p0)
    if key in _track_cache: return _track_cache[key]
    rd = Plate(plate, offset); pts = []; prev = None; p = np.array([[p0]], np.float32) / 2
    for i in range(n):
        f = rd.get(i)
        g = cv2.cvtColor(cv2.resize(f, (PW // 2, PH // 2)), cv2.COLOR_RGB2GRAY)
        if prev is not None:
            q, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, p, None, winSize=(41, 41), maxLevel=3)
            if st[0][0]: p = q
        pts.append((float(p[0][0][0] * 2), float(p[0][0][1] * 2))); prev = g
    rd.close()
    # light smoothing to avoid jitter
    sm = []
    for i in range(len(pts)):
        a = pts[max(0, i - 3):i + 4]
        sm.append((sum(x for x, _ in a) / len(a), sum(y for _, y in a) / len(a)))
    _track_cache[key] = sm
    return sm


# ------------------------------------------------------------------ grading
def grade(img, style):
    f = img.astype(np.float32) / 255
    if style == "neutral":   # V01: slightly desaturated, clean
        l = f.mean(2, keepdims=True); f = l + (f - l) * 0.9; f = (f - 0.5) * 1.03 + 0.5
    elif style == "crisp":   # V02
        f = (f - 0.5) * 1.07 + 0.5
    elif style == "warm":    # V03: soft, warm, lifted blacks
        f = f * 0.96 + 0.035; f[..., 0] *= 1.02; f[..., 2] *= 0.97
    elif style == "punchy":  # V04
        l = f.mean(2, keepdims=True); f = l + (f - l) * 1.06; f = (f - 0.5) * 1.09 + 0.5
    return (np.clip(f, 0, 1) * 255).astype(np.uint8)


# ------------------------------------------------------------------ cairo drawing helpers
FONT = {"display": "Inter Display ExtraBold", "xbold": "Inter ExtraBold", "bold": "Inter",
        "semi": "Inter SemiBold", "medium": "Inter Medium"}


def set_font(c, kind, size):
    if kind == "bold":
        c.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    else:
        c.select_font_face(FONT[kind], cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)


def text_w(c, s, kind, size, track=0):
    set_font(c, kind, size)
    return c.text_extents(s).x_advance + track * max(0, len(s) - 1)


def draw_text(c, s, x, y, kind, size, rgb, alpha=1.0, align="left", track=0, shadow=0.0):
    """y = baseline. track = extra letter spacing (px)."""
    set_font(c, kind, size)
    w = text_w(c, s, kind, size, track)
    if align == "center": x -= w / 2
    elif align == "right": x -= w

    def run(dx, dy, col, a):
        c.set_source_rgba(*col, a)
        if track == 0:
            c.move_to(x + dx, y + dy); c.show_text(s)
        else:
            xx = x + dx
            for ch in s:
                c.move_to(xx, y + dy); c.show_text(ch); xx += c.text_extents(ch).x_advance + track
    if shadow > 0:      # soft halo (fake blur) so white type stays legible on light patches
        for r, a0 in ((4, 0.05), (2.5, 0.08)):
            for k in range(12):
                ang = k * math.pi / 6
                run(r * math.cos(ang), r * math.sin(ang) + 1, (0, 0, 0), a0 * shadow * alpha)
        run(0, 2, (0, 0, 0), 0.25 * shadow * alpha)
    run(0, 0, rgb, alpha)
    return w


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def line(c, p0, p1, rgb, width, alpha=1.0, k=1.0):
    """partially revealed line from p0 towards p1 (k = 0..1)."""
    if k <= 0: return
    c.set_source_rgba(*rgb, alpha); c.set_line_width(width); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(*p0); c.line_to(p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k); c.stroke()


def chevron(c, tip, ang, rgb, width, alpha=1.0, size=16):
    """thin open arrowhead at tip pointing along ang (radians)."""
    c.set_source_rgba(*rgb, alpha); c.set_line_width(width)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for s in (+1, -1):
        a = ang + math.pi + s * 0.5
        c.move_to(*tip); c.line_to(tip[0] + size * math.cos(a), tip[1] + size * math.sin(a))
    c.stroke()


def composite(base, surf):
    buf = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    a = buf[..., 3:4].astype(np.float32) / 255
    rgb = buf[..., 2::-1].astype(np.float32)          # BGRA premultiplied -> RGB
    return np.clip(base.astype(np.float32) * (1 - a) + rgb, 0, 255).astype(np.uint8)


def fade(t, t0, t1, fin=0.25, fout=0.2):
    """0..1 visibility envelope for an element shown on [t0,t1)."""
    if t < t0 or t >= t1 + fout: return 0.0
    a = ease((t - t0) / fin) if fin > 0 else 1.0
    if t > t1: a *= 1 - ease((t - t1) / fout)
    return a


# ------------------------------------------------------------------ render loop
def render(spec, out_path, audio=None):
    """spec: dict(shots=[...], overlays=callable(c, t, ctx), grade=str)."""
    shots = spec["shots"]
    for i, s in enumerate(shots):
        s.setdefault("xfade", 0.0); s.setdefault("rate", 1.0); s.setdefault("off", 0.0)
        s["end"] = shots[i + 1]["t0"] + shots[i + 1].get("xfade", 0.0) if i + 1 < len(shots) else DUR + 0.1
        s["reader"] = None
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-"]
    if audio: cmd += ["-i", audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "320k" if os.environ.get("FINAL") == "1" else "256k", "-ar", "48000"]
    FINAL = os.environ.get("FINAL") == "1"
    cmd += ["-c:v", "libx264", "-crf", "12" if FINAL else "16", "-preset", "slow" if FINAL else "medium", "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-movflags", "+faststart", "-frames:v", str(NF), "-t", f"{DUR}", out_path]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(NF):
        t = fi / FPS
        layers = []
        for s in shots:
            if s["t0"] <= t < s["end"]:
                if s["reader"] is None:
                    s["reader"] = Plate(s["plate"], s["off"])
                k = (t - s["t0"]) / max(1e-6, s["end"] - s["t0"])
                z = s.get("z0", 1.0) + (s.get("z1", s.get("z0", 1.0)) - s.get("z0", 1.0)) * s.get("zease", ease)(k)
                cx = s.get("cx0", 0.5) + (s.get("cx1", s.get("cx0", 0.5)) - s.get("cx0", 0.5)) * ease(k)
                cy = s.get("cy0", 0.5) + (s.get("cy1", s.get("cy0", 0.5)) - s.get("cy0", 0.5)) * ease(k)
                pf = int((t - s["t0"]) * FPS * s["rate"] + 1e-6)
                img, box = crop(s["reader"].get(pf), z, cx, cy)
                s["box"] = box; s["pf"] = pf
                alpha = 1.0
                if s["xfade"] > 0 and t < s["t0"] + s["xfade"]:
                    alpha = ease((t - s["t0"]) / s["xfade"])
                layers.append((img, alpha))
            elif t >= s["end"] and s["reader"] is not None:
                s["reader"].close(); s["reader"] = None
        frame = layers[0][0].astype(np.float32)
        for img, a in layers[1:]:
            frame = frame * (1 - a) + img.astype(np.float32) * a
        frame = grade(frame.astype(np.uint8), spec["grade"])
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        c = cairo.Context(surf); c.set_antialias(cairo.ANTIALIAS_BEST)
        spec["overlays"](c, t, {"shots": shots, "fi": fi, "frame": frame})
        surf.flush()
        frame = composite(frame, surf)
        enc.stdin.write(frame.tobytes())
    enc.stdin.close(); enc.wait()
    for s in shots:
        if s["reader"] is not None: s["reader"].close()


def active_shot(ctx, t, name):
    for s in ctx["shots"]:
        if s.get("name") == name and s["t0"] <= t < s["end"] and "box" in s:
            return s
    return None


def tracked_point(ctx, t, shot_name, plate_pt, n=400):
    """Frame-space position of a plate point tracked through the named shot."""
    s = active_shot(ctx, t, shot_name)
    if s is None: return None
    pts = track(s["plate"], s["off"], n, plate_pt)
    p = pts[min(s["pf"], len(pts) - 1)]
    return plate_to_frame(p, s["box"])
