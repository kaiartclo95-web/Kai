"""Decode the ElevenLabs with-timestamps response, master the VO and write word timings.
usage: python3 master_vo.py <response.json> <out_dir>
outputs: vo_raw.mp3, vo_master_20s.wav (48k/24-bit, exactly 20.000 s, ~-14 LUFS, TP <= -1 dBTP),
         alignment.json (word timings on the master timeline)
"""
import base64, json, re, subprocess, sys, os

resp, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
d = json.load(open(resp))
raw = f"{out}/vo_raw.mp3"
open(raw, "wb").write(base64.b64decode(d["audio_base64"]))
al = d.get("normalized_alignment") or d["alignment"]
chars, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]

# characters -> spoken words (skip [audio tags])
words, cur, cs, ce, in_tag = [], "", None, None, False
for ch, s, e in zip(chars, st, en):
    if ch == "[": in_tag = True; continue
    if in_tag:
        if ch == "]": in_tag = False
        continue
    if ch.isspace():
        if cur.strip(): words.append({"w": cur.strip(), "s": cs, "e": ce})
        cur, cs = "", None; continue
    if cs is None: cs = s
    cur += ch; ce = e
if cur.strip(): words.append({"w": cur.strip(), "s": cs, "e": ce})
words = [w for w in words if re.search(r"[A-Za-z]", w["w"])]

# trim leading silence, keep 0.05 s of air
lead = max(0.0, words[0]["s"] - 0.05)
for w in words: w["s"] = round(w["s"] - lead, 3); w["e"] = round(w["e"] - lead, 3)
json.dump({"words": words, "lead_trim_s": lead}, open(f"{out}/alignment.json", "w"), indent=1)
spoken_end = words[-1]["e"]
print(f"{len(words)} words, spoken {spoken_end:.2f}s after trim")
if spoken_end > 19.5:
    print("WARNING: narration ends after 19.5 s; the CTA would not finish before the cut")

chain = ("highpass=f=80,"
         "equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3500:t=q:w=1.0:g=2.5,"
         "deesser=i=0.35:m=0.5:f=0.5,"
         "acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=3")
# pass 1: measure
m = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{lead:.3f}", "-i", raw, "-af",
                    chain + ",loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
ln = (f"loudnorm=I=-14:TP=-1.5:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
      f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{lead:.3f}", "-i", raw, "-af",
                chain + "," + ln + ",alimiter=limit=0.85:level=false,aresample=48000,apad=whole_dur=20,atrim=0:20",
                "-ar", "48000", "-c:a", "pcm_s24le", f"{out}/vo_master_20s.wav"], check=True)
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{out}/vo_master_20s.wav", "-af",
                    "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
I = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1]; TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)[-1]
dur = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                               f"{out}/vo_master_20s.wav"]).decode().strip()
print(f"master: {dur}s  integrated {I} LUFS  true peak {TP} dBTP")
