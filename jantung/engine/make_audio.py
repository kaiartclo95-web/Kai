"""Build the music/SFX bed (heartbeat synced to the visuals, soft pad, flatline) and mix it under the VO.
Usage: python3 make_audio.py <timeline.json> <vo_master.wav> <out_mix.wav>
"""
import json, subprocess, sys, numpy as np, wave

tl_path, vo, out = sys.argv[1:4]
tl = json.load(open(tl_path))
SR, D = 48000, tl['duration']
N = int(SR * D)
t = np.arange(N) / SR
bed = np.zeros(N)

def heart_state(x):
    s = tl['heart']
    a, b = s[0], s[-1]
    for i in range(len(s) - 1):
        if s[i]['t'] <= x < s[i + 1]['t']: a, b = s[i], s[i + 1]; break
    if x >= s[-1]['t']: return s[-1]['amp'], s[-1]['bpm']
    k = (x - a['t']) / (b['t'] - a['t']) if b['t'] > a['t'] else 1
    k = 4 * k ** 3 if k < .5 else 1 - (-2 * k + 2) ** 3 / 2
    return a['amp'] + (b['amp'] - a['amp']) * k, a['bpm']

# beat times, same phase integration as the renderer (1/120 s steps)
beats, phase, x, dt = [], 0.0, 0.0, 1 / 120
dub_off = 0.27 * 70 / 60
last_l, last_d = -1, -1
while x < D:
    amp, bpm = heart_state(x)
    phase += dt * bpm / 60; x += dt
    if int(phase) != last_l: last_l = int(phase); beats.append((x, amp, 1.0))
    if int(phase - dub_off) != last_d and phase > dub_off: last_d = int(phase - dub_off); beats.append((x, amp, 0.6))

def thump(f0, length, gain):
    n = int(SR * length); tt = np.arange(n) / SR
    f = f0 * (1 + 0.8 * np.exp(-tt * 40))                # quick pitch drop
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 22)
    s += 0.15 * np.random.default_rng(1).normal(size=n) * np.exp(-tt * 60)
    return s * gain
for bt, amp, kind in beats:
    if amp < 0.03: continue
    s = thump(52 if kind == 1 else 64, 0.35, amp * kind)
    i = int(bt * SR); j = min(N, i + len(s)); bed[i:j] += s[:j - i] * 0.55

# soft pad: low minor chord with slow swell, darker at the end section
pad = np.zeros(N)
for f, g in [(73.42, 1), (110.0, .7), (146.83, .5), (174.61, .35), (220.0, .25)]:
    pad += g * np.sin(2 * np.pi * f * t + np.sin(2 * np.pi * 0.11 * t) * 0.6) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * t + f))
pad /= np.max(np.abs(pad))
env = np.clip(t / 2.0, 0, 1) * np.clip((D - t) / 2.5, 0, 1)
if 'flatAt' in tl:   # pad drops away at the flatline, returns with "Selagi jantung"
    fa = tl['flatAt']; back = next(h['t'] for h in tl['heart'] if h['t'] > fa and h['amp'] == 0)
    env *= np.where(t < fa, 1, np.where(t < back, 0.25, 0.25 + 0.75 * np.clip((t - back) / 2, 0, 1)))
    # flatline tone
    n = int(SR * 2.2); tt = np.arange(n) / SR
    tone = 0.10 * np.sin(2 * np.pi * 1000 * tt) * np.clip(tt / 0.02, 0, 1) * np.clip((2.2 - tt) / 0.8, 0, 1)
    i = int(fa * SR); bed[i:i + n] += tone[:N - i]
bed += pad * env * 0.22

bed = bed / max(1e-9, np.max(np.abs(bed))) * 0.7
with wave.open('/tmp/claude-0/s/090884238009/scratchpad/bed.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((bed * 32767).astype(np.int16).tobytes())

# mix: bed about 18 dB under VO, ducked by VO, then master to -15 LUFS / -1.5 dBTP
fc = ('[1:a]volume=-17dB[bed];[0:a]apad=whole_dur=%.3f,asplit=2[v1][v2];' % D +
      '[bed][v2]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=300[bd];'
      '[v1][bd]amix=inputs=2:normalize=0:duration=longest,loudnorm=I=-15:TP=-1.5:LRA=9[m]')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vo, '-i', '/tmp/claude-0/s/090884238009/scratchpad/bed.wav',
                '-filter_complex', fc, '-map', '[m]', '-t', str(D), '-ar', '48000', '-ac', '2', out], check=True)
print('mix ->', out, f'{len(beats)} beat hits')
