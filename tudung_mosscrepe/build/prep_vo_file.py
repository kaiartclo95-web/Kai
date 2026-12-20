"""Use a user-supplied VO file (no ElevenLabs call).
1. shorten long pauses (>0.26 s) to ~0.2 s, cutting only inside detected silence
2. master: EQ, de-ess, compress, 2-pass loudnorm -14 LUFS, limiter, exactly 20.000 s
3. retime Whisper word timestamps onto the edited timeline, tag words with sentence keys
usage: python3 prep_vo_file.py <vo.mp3> <whisper_words.json> <out_dir>
"""
import json, re, subprocess, sys, os

src, wj, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
words = json.load(open(wj))

# sentence index ranges in the spoken script (43 Whisper words)
SENT = [("hook", 0, 8), ("sarung", 8, 11), ("pin", 11, 18), ("kain", 18, 27),
        ("awning", 27, 31), ("saiz", 31, 38), ("cta", 38, 43)]
assert len(words) == 43, f"expected 43 words, got {len(words)}"
for k, a, b in SENT:
    for w in words[a:b]: w["sent"] = k

log = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", "silencedetect=n=-42dB:d=0.26", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src]))
KEEP = 0.20
cuts = []                                   # (cut_from, cut_to) removed from the middle of each long silence
for s, e in zip(starts, ends):
    if e >= dur - 0.05: continue            # trailing silence: leave
    rm = (e - s) - KEEP
    if rm > 0.04:
        mid = (s + e) / 2; cuts.append((mid - rm / 2, mid + rm / 2))

def remap(t):
    return t - sum(min(max(t - a, 0), b - a) for a, b in cuts)

keep, t = [], 0.0
for a, b in cuts: keep.append((t, a)); t = b
keep.append((t, dur))
parts = "".join(f"[0:a]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.008,afade=t=out:st={b-a-0.008:.4f}:d=0.008[p{i}];"
                for i, (a, b) in enumerate(keep))
fc = parts + "".join(f"[p{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=0:a=1[o]"
edited = f"{out}/vo_edited.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", fc, "-map", "[o]", "-ar", "48000", edited], check=True)

for w in words: w["s"] = round(remap(w["s"]), 3); w["e"] = round(remap(w["e"]), 3)
json.dump({"words": words, "pause_cuts": cuts, "source": os.path.basename(src)}, open(f"{out}/alignment.json", "w"), indent=1)
print("pauses shortened:", [(round(a, 2), round(b - a, 2)) for a, b in cuts])

chain = ("highpass=f=80,equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3500:t=q:w=1.0:g=2.5,"
         "deesser=i=0.35:m=0.5:f=0.5,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=3")
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", edited, "-af", chain + ",loudnorm=I=-13.3:TP=-1.5:LRA=7:print_format=json",
                    "-f", "null", "-"], capture_output=True, text=True).stderr
j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
ln = (f"loudnorm=I=-13.3:TP=-1.5:LRA=7:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
      f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", edited, "-af",
                chain + "," + ln + ",alimiter=limit=0.85:level=false,aresample=48000",
                "-ar", "48000", "-c:a", "pcm_s24le", f"{out}/vo_tmp.wav"], check=True)
# pad/trim to exactly 20 s (960000 samples @ 48 kHz)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{out}/vo_tmp.wav", "-af", "apad,atrim=end_sample=960000",
                "-c:a", "pcm_s24le", f"{out}/vo_master_20s.wav"], check=True)
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f"{out}/vo_master_20s.wav", "-af", "ebur128=peak=true", "-f", "null", "-"],
                   capture_output=True, text=True).stderr
I = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1]; TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)[-1]
d2 = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                              f"{out}/vo_master_20s.wav"]).decode().strip()
print(f"master {d2}s | {I} LUFS | true peak {TP} dBTP | last word ends {words[-1]['e']}s")
