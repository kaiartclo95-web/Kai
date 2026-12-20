"""Build the render timeline from the VO word timings.

Usage: python3 build_timeline.py <words.json> <script.txt> <audio_duration> <out.json> [--hook-only]
words.json: [[word, start, end], ...] from Whisper (mastered audio time base)
script.txt: the spoken script (audio tags in [] are ignored)
"""
import json, re, sys

words_path, script_path, dur, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
hook_only = '--hook-only' in sys.argv

norm = lambda w: re.sub(r'[^a-z0-9]', '', w.lower())
raw = open(script_path).read()
body = raw.split('------------------------------------------------------------')
body = body[1] if len(body) > 2 else raw
body = re.sub(r'\[[^\]]*\]', ' ', body)
script = body.split()
heard = json.load(open(words_path))

# --- align heard words (timings) onto script words (spelling + punctuation) ---
aligned, j = [], 0
for i, sw in enumerate(script):
    k = None
    for jj in range(j, min(j + 4, len(heard))):
        hw = norm(heard[jj][0])
        if hw == norm(sw) or (hw and (hw.startswith(norm(sw)[:4]) or norm(sw).startswith(hw[:4]))):
            k = jj; break
    if k is None:   # number words / merged tokens: interpolate later
        aligned.append([sw, None, None]); continue
    aligned.append([sw, heard[k][1], heard[k][2]]); j = k + 1
for i, a in enumerate(aligned):   # fill gaps by interpolation
    if a[1] is None:
        prev = next((aligned[p][2] for p in range(i - 1, -1, -1) if aligned[p][1] is not None), 0)
        nxt = next((aligned[n][1] for n in range(i + 1, len(aligned)) if aligned[n][1] is not None), dur)
        gap = [n for n in range(i, len(aligned)) if aligned[n][1] is None]
        n_missing = 1
        for n in range(i + 1, len(aligned)):
            if aligned[n][1] is None: n_missing += 1
            else: break
        step = (nxt - prev) / n_missing
        a[1], a[2] = prev, prev + step
missing = sum(1 for a in aligned if a[1] is None)
words = [{'w': a[0], 's': round(a[1], 3), 'e': round(a[2], 3)} for a in aligned]

def find(phrase, after=0):
    p = [norm(x) for x in phrase.split()]
    for i in range(after, len(words) - len(p) + 1):
        if all(norm(words[i + k]['w']) == p[k] for k in range(len(p))): return i
    raise SystemExit(f'phrase not found: {phrase}')
def at(phrase): return words[find(phrase)]['s']

# --- scenes: (type, first spoken words of that beat) ---
SPEC = [
    ('hook_question', 'Pernah tak'),
    ('hook_body', 'Ada sesuatu'),
    ('hook_ecg', 'yang bekerja'),
    ('hook_womb', 'sejak sebelum'),
    ('reveal', 'Dialah jantung'),
    ('sleep', 'Ketika kita tidur'),
    ('emotions', 'Ketika kita ketawa'),
    ('counter', 'Sehari ia'),
    ('automatic', 'Tanpa kita perlu'),
    ('rest', 'Kita boleh berehat'),
    ('divine', 'Begitu hebatnya'),
    ('forget', 'Nikmat yang sering'),
    ('last_beat', 'Namun akan'),
    ('left_behind', 'Harta pangkat'),
    ('chance', 'Selagi jantung'),
    ('gratitude', 'Jangan tunggu'),
]
if hook_only: SPEC = SPEC[:4]
starts = [0.0 if n == 0 else round(at(ph) - 0.06, 3) for n, (_, ph) in enumerate(SPEC)]
scenes = [{'type': t, 'start': s} for (t, _), s in zip(SPEC, starts)]
speech_end = words[-1]['e']
END_CARD = 3.6
total = dur if hook_only else round(max(dur, speech_end + 0.5) + END_CARD, 2)
for n, sc in enumerate(scenes):
    sc['end'] = scenes[n + 1]['start'] if n + 1 < len(scenes) else (total if hook_only else round(speech_end + 0.5, 3))
if not hook_only:
    scenes.append({'type': 'endcard', 'start': scenes[-1]['end'], 'end': total, 'noCaptions': True})

# --- captions: break at punctuation, max 5 words; hook bigger ---
KEYS = {'jantung', 'berdegup', 'seratus', 'ribu', 'allah', 'subhanahu', 'wa', 'taala', 'terakhir', 'nikmat',
        'bersyukur', 'bertaubat', 'henti', 'dilahirkan', 'hidup', 'peluang', 'kali'}
GOLD = {'allah', 'subhanahu', 'wa', 'taala', 'nikmat', 'bersyukur', 'bertaubat'}
chunks, cur = [], []
for i, w in enumerate(words):
    cur.append(w)
    end_punct = re.search(r'[.,?!]$', w['w'])
    if (end_punct and len(cur) >= 2) or len(cur) >= 5 or re.search(r'[.?!]$', w['w']):
        chunks.append(cur); cur = []
if cur: chunks.append(cur)
hook_end = at('Dialah jantung') if not hook_only else dur
out_chunks = []
for n, c in enumerate(chunks):
    st = c[0]['s'] - 0.05
    en = chunks[n + 1][0]['s'] - 0.05 if n + 1 < len(chunks) else min(c[-1]['e'] + 0.6, total)
    ks = [norm(w['w']) for w in c if norm(w['w']) in KEYS]
    out_chunks.append({'start': round(st, 3), 'end': round(en, 3), 'words': c, 'keys': ks,
                       'keyCol': 'gold' if any(k in GOLD for k in ks) else 'red',
                       'size': 76 if st < hook_end else 62})
out_chunks[0]['start'] = 0.0

tl = {'duration': total, 'words': words, 'scenes': scenes, 'chunks': out_chunks, 'captionY': 1360}
# heart rhythm across the story
if hook_only:
    tl['heart'] = [{'t': 0, 'bpm': 70, 'amp': 1}]
else:
    flat = at('terakhir') + 0.25
    tl['flatAt'] = flat
    tl['heart'] = [{'t': 0, 'bpm': 70, 'amp': 1}, {'t': at('Namun akan'), 'bpm': 56, 'amp': 0.8},
                   {'t': flat, 'bpm': 50, 'amp': 0.0}, {'t': at('Selagi jantung'), 'bpm': 50, 'amp': 0.0},
                   {'t': at('Selagi jantung') + 1.2, 'bpm': 66, 'amp': 1}]
    tl['emoTimes'] = [at('ketawa'), at('menangis'), at('bersedih')]
    tl['leftTimes'] = [at('Harta'), at('pangkat'), at('segala'), at('kejar')]
    tl['dissolveAt'] = at('ditinggalkan')
    tl['deedTimes'] = [at('bertaubat'), at('berbuat baik'), at('memperbaiki')]
json.dump(tl, open(out, 'w'), indent=1)
print(f'{len(words)} words, {len(scenes)} scenes, {len(out_chunks)} caption chunks, duration {total}s, unmatched {missing}')
for sc in scenes: print(f"  {sc['start']:6.2f}-{sc['end']:6.2f}  {sc['type']}")
