"""Timing anchors for the shared voice-over master.

If vo/alignment.json exists (word timings from the ElevenLabs with-timestamps
response or from Whisper), anchors are taken from it. Otherwise an ESTIMATED
placeholder timing is used so the visual edit can be previewed before the VO exists.
"""
import json, os, re

SENTENCES = [
    ("hook",   "Korang! Tudung sarung mosscrepe ni memang wajib ada!"),
    ("sarung", "Sarung terus, siap."),
    ("kain",   "Kain mosscrepe lembut, ringan dan breathable, selesa pakai seharian."),
    ("awning", "Awning lembut, jahitan kemas, mudah stretch dan bentuk."),
    ("basuh",  "Boleh basuh mesin lagi!"),
    ("saiz",   "Semak saiz kat halaman produk."),
    ("cta",    "Cepat, klik beg kuning sekarang!"),
]
# placeholder sentence windows (s) for an energetic ~2.5 words/s read
EST = {"hook": (0.00, 2.70), "sarung": (2.95, 4.20), "kain": (4.45, 8.30),
       "awning": (8.60, 12.10), "basuh": (12.35, 13.65), "saiz": (13.90, 15.55),
       "cta": (15.85, 18.05)}


def _norm(w):
    return re.sub(r"[^a-z]", "", w.lower())


def words_estimated():
    out = []
    for key, s in SENTENCES:
        a, b = EST[key]
        ws = s.split()
        weights = [max(2, len(_norm(w))) for w in ws]
        tot = sum(weights); t = a
        for w, wt in zip(ws, weights):
            d = (b - a) * wt / tot
            out.append({"w": w, "s": round(t, 3), "e": round(t + d * 0.92, 3), "sent": key})
            t += d
    return out


def load(path):
    if path and os.path.exists(path):
        words = json.load(open(path))["words"]
        # attach sentence keys in order
        i = 0
        for key, s in SENTENCES:
            for _ in s.split():
                words[i]["sent"] = key; i += 1
        return words, False
    return words_estimated(), True


def anchors(words):
    A = {}
    for key, _ in SENTENCES:
        ws = [w for w in words if w["sent"] == key]
        A[key] = (ws[0]["s"], ws[-1]["e"])

    def find(sent, token, n=0):
        hits = [w for w in words if w["sent"] == sent and _norm(w["w"]) == token]
        return hits[n]["s"]
    A["w_ringan"] = find("kain", "ringan")
    A["w_selesa"] = find("kain", "selesa")
    A["w_jahitan"] = find("awning", "jahitan")
    A["w_mudah"] = find("awning", "mudah")
    A["w_klik"] = find("cta", "klik")
    # final scene starts just after "Boleh basuh mesin lagi!" so the size block gets ~6 s on screen
    A["final"] = round(A["basuh"][1] + 0.12, 3)
    return A
