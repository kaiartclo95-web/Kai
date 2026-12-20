"""Timing anchors from the VO master's word timestamps (alignment.json from prep_vo_file.py).

Spoken script (user-supplied Athira VO, eleven_v4):
  hook   Korang! Tudung sarung mosscrepe ni memang wajib ada!
  sarung Sarung terus, siap.
  pin    Tak perlu pin, tak perlu gosok lama.
  kain   Kain mosscrepe jatuh cantik, lembut dan selesa dipakai seharian.
  awning Tengok awning dia, kemas terletak!
  saiz   Pilih saiz ikut panduan dalam video ni.
  cta    Cepat, klik beg kuning sekarang!
"""
import json, re

KEYS = ["hook", "sarung", "pin", "kain", "awning", "saiz", "cta"]


def _norm(w):
    return re.sub(r"[^a-z]", "", w.lower())


def load(path):
    return json.load(open(path))["words"], False


def anchors(words):
    A = {}
    for k in KEYS:
        ws = [w for w in words if w["sent"] == k]
        A[k] = (ws[0]["s"], ws[-1]["e"])

    def find(sent, token):
        return next(w["s"] for w in words if w["sent"] == sent and _norm(w["w"]).startswith(token))
    A["w_lembut"] = find("kain", "lembut")
    A["w_cepat"] = find("cta", "cepat")
    A["w_klik"] = find("cta", "klik")
    # final scene (product + size guidance + CTA) starts just before "Pilih saiz..."
    A["final"] = round(A["saiz"][0] - 0.15, 3)
    return A
