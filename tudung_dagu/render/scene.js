// Deterministic frame renderer: renderFrame(t) draws the frame at time t (seconds).
// All cue times come from the ElevenLabs word timestamps (words.json).
'use strict';
const W = 1080, H = 1920;
const SAFE = { x0: 100, x1: 880, y0: 180, y1: 1580 };
const CX = (SAFE.x0 + SAFE.x1) / 2; // 490 — visual centre of the safe area
const DUR = 86.0;

const cv = document.getElementById('c');
const ctx = cv.getContext('2d');
const layer = document.createElement('canvas'); layer.width = W; layer.height = H;
const lctx = layer.getContext('2d');

const COL = {
  bg0: '#07090e', bg1: '#141a26', text: '#F6F2EC', dim: 'rgba(246,242,236,0.62)',
  gold: '#EBC47C', teal: '#7FE3D4', rose: '#F2909F',
  hijab: [166, 127, 138], skinL: '#EDC6A9', skinD: '#C68E76',
};
window.__violations = [];

// ---------- maths ----------
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const lerp = (a, b, k) => a + (b - a) * k;
const easeOut = k => 1 - Math.pow(1 - k, 3);
const easeInOut = k => k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
const easeOutBack = k => { const c1 = 1.5, c3 = c1 + 1; return 1 + c3 * Math.pow(k - 1, 3) + c1 * Math.pow(k - 1, 2); };
const P = (t, a, b, f = easeInOut) => f(clamp((t - a) / (b - a)));
const win = (t, a, b, fi = 0.3, fo = 0.3) => Math.min(P(t, a, a + fi, easeOut), 1 - P(t, b - fo, b, easeInOut));
function rnd(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }

// monotone-ish cubic Hermite interpolation of h(y) through [[y,h],...]
function makeCurve(pts) {
  const n = pts.length, m = new Array(n);
  for (let i = 0; i < n; i++) {
    if (i === 0) m[i] = (pts[1][1] - pts[0][1]) / (pts[1][0] - pts[0][0]);
    else if (i === n - 1) m[i] = (pts[n - 1][1] - pts[n - 2][1]) / (pts[n - 1][0] - pts[n - 2][0]);
    else m[i] = (pts[i + 1][1] - pts[i - 1][1]) / (pts[i + 1][0] - pts[i - 1][0]);
  }
  const f = y => {
    if (y <= pts[0][0]) return pts[0][1];
    if (y >= pts[n - 1][0]) return pts[n - 1][1];
    let i = 0; while (y > pts[i + 1][0]) i++;
    const y0 = pts[i][0], y1 = pts[i + 1][0], h = y1 - y0, s = (y - y0) / h;
    const h00 = 2 * s ** 3 - 3 * s ** 2 + 1, h10 = s ** 3 - 2 * s ** 2 + s, h01 = -2 * s ** 3 + 3 * s ** 2, h11 = s ** 3 - s ** 2;
    return Math.max(0, h00 * pts[i][1] + h10 * h * m[i] + h01 * pts[i + 1][1] + h11 * h * m[i + 1]);
  };
  f.y0 = pts[0][0]; f.y1 = pts[n - 1][0];
  return f;
}
const lerpPts = (A, B, k) => A.map((p, i) => [lerp(p[0], B[i][0], k), lerp(p[1], B[i][1], k)]);

// ---------- head geometry (local units, origin at cheek line centre) ----------
const FACE = makeCurve([[-270, 0], [-266, 45], [-250, 90], [-215, 125], [-160, 148], [-80, 156], [0, 153], [60, 146], [105, 130], [140, 104], [166, 72], [184, 42], [194, 16], [197, 0]]);
const OPEN_NOCHIN = [[-182, 0], [-178, 40], [-165, 82], [-135, 118], [-80, 140], [-35, 148], [0, 152], [60, 151], [105, 143], [140, 130], [170, 110], [196, 84], [210, 44], [215, 0]];
const OPEN_CHIN = [[-182, 0], [-178, 38], [-165, 78], [-135, 108], [-80, 124], [-35, 127], [0, 128], [60, 122], [105, 106], [140, 82], [158, 54], [164, 36], [168, 16], [170, 0]];
const OUTER = [[-282, 0], [-279, 55], [-264, 110], [-237, 155], [-192, 188], [-122, 206], [-40, 212], [60, 210], [140, 207], [200, 214], [260, 244], [330, 294], [420, 352], [520, 400], [640, 430], [760, 445], [1500, 455]];

function curvePath(c, f, y0, y1, step = 4, ox = 0, sx = 1) {
  c.beginPath();
  for (let y = y0; y <= y1; y += step) { const x = ox + f(y) * sx; y === y0 ? c.moveTo(x, y) : c.lineTo(x, y); }
  c.lineTo(ox + f(y1) * sx, y1);
  for (let y = y1; y >= y0; y -= step) c.lineTo(ox - f(y) * sx, y);
  c.closePath();
}
function outerCurve(bulk) {
  const pts = OUTER.map(([y, h]) => {
    const bump = Math.exp(-Math.pow((y - 30) / 170, 2));
    return [y, h + 78 * bulk * bump];
  });
  return makeCurve(pts);
}

// Draw a stylised mannequin head. o: {style:'bare'|'hijab', k (0 no chin piece -> 1 chin piece), bulk, ribShift, ribStretch, shade (makeup contour 0..1), hijabAlpha}
function drawHead(c, o) {
  const k = o.k ?? 1, bulk = o.bulk ?? 0, hijabA = o.style === 'bare' ? 0 : (o.hijabAlpha ?? 1);
  // neck + shoulders (behind)
  c.save();
  const ng = c.createLinearGradient(-80, 0, 80, 0); ng.addColorStop(0, '#b77f68'); ng.addColorStop(1, '#93604e');
  c.fillStyle = ng; c.beginPath(); c.moveTo(-74, 120); c.lineTo(74, 120); c.lineTo(82, 380); c.lineTo(-82, 380); c.closePath(); c.fill();
  // torso (dark top) for bare mannequin
  const tg = c.createLinearGradient(0, 330, 0, 1400); tg.addColorStop(0, '#2a2f3d'); tg.addColorStop(1, '#141822');
  c.fillStyle = tg; c.beginPath(); c.moveTo(-90, 350); c.bezierCurveTo(-260, 370, -420, 430, -440, 1500); c.lineTo(440, 1500); c.bezierCurveTo(420, 430, 260, 370, 90, 350); c.closePath(); c.fill();
  // neck shadow under chin
  c.fillStyle = 'rgba(60,30,20,0.45)'; c.beginPath(); c.ellipse(0, 200, 78, 34, 0, 0, Math.PI * 2); c.fill();
  // face
  curvePath(c, FACE, FACE.y0, FACE.y1, 3);
  const sg = c.createLinearGradient(-160, -100, 170, 120); sg.addColorStop(0, COL.skinL); sg.addColorStop(1, COL.skinD);
  c.fillStyle = sg; c.fill();
  c.save(); c.clip();
  const hg = c.createRadialGradient(-50, -90, 10, -30, -40, 260); hg.addColorStop(0, 'rgba(255,240,225,0.45)'); hg.addColorStop(1, 'rgba(255,240,225,0)');
  c.fillStyle = hg; c.fillRect(-200, -300, 400, 520);
  // makeup contour shading on the sides
  if (o.shade > 0) {
    c.save(); c.filter = 'blur(22px)'; c.fillStyle = `rgba(95,48,32,${0.8 * o.shade})`;
    for (const sg of [-1, 1]) { c.beginPath(); c.ellipse(sg * 165, 40, 55, 150, sg * -0.15, 0, 7); c.fill(); }
    c.beginPath(); c.ellipse(0, 215, 120, 40, 0, 0, 7); c.fill(); c.restore();
  }
  // features
  c.lineCap = 'round';
  c.strokeStyle = 'rgba(70,40,30,0.75)'; c.lineWidth = 6;
  for (const s of [-1, 1]) { c.beginPath(); c.moveTo(s * 28, -66); c.quadraticCurveTo(s * 62, -84, s * 96, -64); c.stroke(); }
  c.strokeStyle = 'rgba(60,32,24,0.85)'; c.lineWidth = 5;
  for (const s of [-1, 1]) { c.beginPath(); c.moveTo(s * 34, -30); c.quadraticCurveTo(s * 62, -14, s * 90, -30); c.stroke(); }
  c.strokeStyle = 'rgba(120,70,52,0.45)'; c.lineWidth = 5;
  c.beginPath(); c.moveTo(6, -20); c.quadraticCurveTo(12, 25, 18, 44); c.stroke();
  c.fillStyle = 'rgba(110,62,46,0.35)'; c.beginPath(); c.ellipse(0, 50, 26, 9, 0, 0, Math.PI * 2); c.fill();
  c.fillStyle = '#B2645F'; c.beginPath(); c.moveTo(-40, 100); c.quadraticCurveTo(-18, 86, 0, 94); c.quadraticCurveTo(18, 86, 40, 100); c.quadraticCurveTo(0, 106, -40, 100); c.fill();
  c.fillStyle = '#C47872'; c.beginPath(); c.moveTo(-38, 101); c.quadraticCurveTo(0, 130, 38, 101); c.quadraticCurveTo(0, 108, -38, 101); c.fill();
  c.fillStyle = 'rgba(230,120,110,0.16)'; for (const s of [-1, 1]) { c.beginPath(); c.ellipse(s * 88, 30, 40, 26, 0, 0, Math.PI * 2); c.fill(); }
  c.restore();
  c.restore();
  if (hijabA <= 0) return;

  // hijab
  const outer = outerCurve(bulk);
  const open = makeCurve(lerpPts(OPEN_NOCHIN, OPEN_CHIN, k));
  c.save(); c.globalAlpha = hijabA;
  const region = () => { c.beginPath(); addCurve(c, outer, outer.y0, 1500); addCurve(c, open, open.y0, open.y1); };
  region();
  const [r, g, b] = COL.hijab;
  const hg2 = c.createLinearGradient(-450, 0, 450, 0);
  hg2.addColorStop(0, `rgb(${r * 0.55},${g * 0.55},${b * 0.55})`); hg2.addColorStop(0.35, `rgb(${r},${g},${b})`);
  hg2.addColorStop(0.6, `rgb(${r * 0.92},${g * 0.92},${b * 0.92})`); hg2.addColorStop(1, `rgb(${r * 0.5},${g * 0.5},${b * 0.5})`);
  c.fillStyle = hg2; c.fill('evenodd');
  c.save(); region(); c.clip('evenodd');
  // ribbed texture following the drape
  const sp = 12 * (o.ribStretch ?? 1), ref = 222;
  c.lineWidth = 4.2;
  for (let x0 = -470; x0 <= 470; x0 += sp) {
    const xs = x0 + (o.ribShift ?? 0);
    c.strokeStyle = 'rgba(45,22,32,0.26)'; c.beginPath();
    for (let y = -282; y <= 1500; y += 10) { const x = xs * Math.max(outer(y), 120) / ref; y === -282 ? c.moveTo(x, y) : c.lineTo(x, y); }
    c.stroke();
    c.strokeStyle = 'rgba(255,235,240,0.07)'; c.beginPath();
    for (let y = -282; y <= 1500; y += 10) { const x = (xs + sp * 0.45) * Math.max(outer(y), 120) / ref; y === -282 ? c.moveTo(x, y) : c.lineTo(x, y); }
    c.stroke();
  }
  // bulky folds
  if (bulk > 0.01) {
    c.strokeStyle = `rgba(40,20,28,${0.35 * bulk})`; c.lineWidth = 10;
    for (const s of [-1, 1]) for (let i = 0; i < 3; i++) {
      c.beginPath(); c.moveTo(s * (170 + i * 26), -120 + i * 30); c.quadraticCurveTo(s * (240 + i * 30 + 40 * bulk), 60, s * (200 + i * 34), 260 + i * 20); c.stroke();
    }
  }
  const lg = c.createRadialGradient(-120, -200, 20, -60, -80, 520); lg.addColorStop(0, 'rgba(255,240,235,0.22)'); lg.addColorStop(1, 'rgba(0,0,0,0.18)');
  c.fillStyle = lg; c.fillRect(-600, -400, 1200, 1900);
  // inner shadow cast onto the face edge
  c.restore();
  c.save(); curvePath(c, open, open.y0, open.y1, 3); c.clip();
  c.shadowColor = 'rgba(20,8,10,0.55)'; c.shadowBlur = 26; c.lineWidth = 30; c.strokeStyle = 'rgba(20,8,10,0.5)';
  curvePath(c, open, open.y0 - 4, open.y1 + 4, 3, 0, 1.06); c.stroke();
  c.restore();
  // rolled fabric edge
  c.lineWidth = 9; c.strokeStyle = `rgba(${r * 1.12},${g * 1.12},${b * 1.12},1)`;
  curvePath(c, open, open.y0, open.y1, 3, 0, 1.0); c.stroke();
  c.lineWidth = 2.5; c.strokeStyle = 'rgba(40,18,26,0.55)'; curvePath(c, open, open.y0, open.y1, 3, 0, 1.06); c.stroke();
  c.restore();
}
function addCurve(c, f, y0, y1, step = 4) {
  for (let y = y0; y <= y1; y += step) { const x = f(y); y === y0 ? c.moveTo(x, y) : c.lineTo(x, y); }
  c.lineTo(f(y1), y1);
  for (let y = y1; y >= y0; y -= step) c.lineTo(-f(y), y);
  c.closePath();
}

// ---------- camera ----------
function cam(cx, cy, s) { return { cx, cy, s, pt: (x, y) => [cx + x * s, cy + y * s] }; }
function withCam(c, cm, fn) { c.save(); c.translate(cm.cx, cm.cy); c.scale(cm.s, cm.s); fn(); c.restore(); }

// ---------- typography ----------
function font(w, s) { return `${w} ${s}px IX`; }
function checkBox(x0, y0, x1, y1, label, t) {
  const pad = 4;
  if (x0 - pad < SAFE.x0 || x1 + pad > SAFE.x1 || y0 - pad < SAFE.y0 || y1 + pad > SAFE.y1)
    window.__violations.push({ t: +t.toFixed(2), label, box: [x0 | 0, y0 | 0, x1 | 0, y1 | 0] });
}
// Lines of words revealed at their spoken times. lines: [[{w, t, hi}]], returns nothing.
function words(c, t, lines, o) {
  const weight = o.weight ?? 900; let size = o.size ?? 84; const lh = o.lh ?? 1.08; const maxW = o.maxW ?? 690;
  const gap = () => size * 0.26;
  const lineW = ln => { c.font = font(weight, size); return ln.reduce((a, wd) => a + c.measureText(wd.w).width, 0) + gap() * (ln.length - 1); };
  while (Math.max(...lines.map(lineW)) > maxW && size > 30) size -= 2;
  const alpha = o.alpha ?? 1; if (alpha <= 0.001) return;
  const totalH = size * lh * lines.length;
  let y = (o.y ?? 400) - (o.anchor === 'middle' ? totalH / 2 : 0) + size * 0.82;
  c.save(); c.font = font(weight, size); c.textBaseline = 'alphabetic';
  for (const ln of lines) {
    const lw = lineW(ln); let x = (o.x ?? CX) - (o.align === 'left' ? 0 : lw / 2);
    if (o.align === 'left') x = o.x;
    let anyShown = false;
    for (const wd of ln) {
      const ww = c.measureText(wd.w).width;
      const k = clamp((t - (wd.t ?? -1)) / 0.22);
      if (k > 0) {
        anyShown = true;
        const e = easeOut(k), pop = wd.hi ? 1 + 0.12 * Math.sin(Math.PI * k) : 1;
        c.save(); c.globalAlpha = alpha * e;
        c.translate(x + ww / 2, y - size * 0.3 + (1 - e) * 26); c.scale(pop, pop);
        c.shadowColor = 'rgba(0,0,0,0.55)'; c.shadowBlur = 18; c.shadowOffsetY = 4;
        c.fillStyle = wd.hi ? (wd.col ?? COL.gold) : (o.color ?? COL.text);
        c.textAlign = 'center'; c.fillText(wd.w, 0, size * 0.3);
        if (wd.strike) { const sk = clamp((t - wd.strike) / 0.25); if (sk > 0) { c.shadowBlur = 0; c.fillStyle = COL.rose; c.fillRect(-ww / 2 - 6, -size * 0.06, (ww + 12) * easeOut(sk), Math.max(5, size * 0.08)); } }
        c.restore();
      }
      x += ww + gap();
    }
    if (anyShown) {
      const bx = (o.align === 'left' ? o.x : (o.x ?? CX) - lw / 2);
      checkBox(bx - size * 0.12, y - size * 0.92, bx + lw * 1.12 - lw * 0.12 + size * 0.12, y + size * 0.26, ln.map(w => w.w).join(' '), t);
    }
    y += size * lh;
  }
  c.restore();
}
function label(c, t, txt, x, y, o = {}) {
  const a = o.alpha ?? 1; if (a <= 0.001) return;
  const size = o.size ?? 40, weight = o.weight ?? 800;
  c.save(); c.font = font(weight, size); c.textBaseline = 'middle';
  const w = c.measureText(txt).width, px = o.pad ?? 18;
  let x0 = o.align === 'right' ? x - w - 2 * px : o.align === 'center' ? x - w / 2 - px : x;
  const y0 = y - size * 0.62 - 6, hh = size * 1.24 + 12;
  c.globalAlpha = a;
  if (o.plate !== false) {
    c.fillStyle = o.plateCol ?? 'rgba(8,10,16,0.72)'; roundRect(c, x0, y0, w + 2 * px, hh, 14); c.fill();
    c.strokeStyle = o.col ?? COL.teal; c.globalAlpha = a * 0.7; c.lineWidth = 2; roundRect(c, x0, y0, w + 2 * px, hh, 14); c.stroke(); c.globalAlpha = a;
  }
  c.fillStyle = o.col ?? COL.teal; c.fillText(txt, x0 + px, y + 2);
  c.restore();
  checkBox(x0, y0, x0 + w + 2 * px, y0 + hh, txt, t);
}
function roundRect(c, x, y, w, h, r) { c.beginPath(); c.moveTo(x + r, y); c.arcTo(x + w, y, x + w, y + h, r); c.arcTo(x + w, y + h, x, y + h, r); c.arcTo(x, y + h, x, y, r); c.arcTo(x, y, x + w, y, r); c.closePath(); }
function arrowH(c, x0, x1, y, col, lw = 5, a = 1) {
  c.save(); c.globalAlpha = a; c.strokeStyle = col; c.fillStyle = col; c.lineWidth = lw; c.lineCap = 'round';
  c.beginPath(); c.moveTo(x0 + 14, y); c.lineTo(x1 - 14, y); c.stroke();
  for (const [x, d] of [[x0, 1], [x1, -1]]) { c.beginPath(); c.moveTo(x, y); c.lineTo(x + d * 22, y - 13); c.lineTo(x + d * 22, y + 13); c.closePath(); c.fill(); }
  c.restore();
}

// ---------- background ----------
const noise = document.createElement('canvas'); noise.width = noise.height = 256;
{ const n = noise.getContext('2d'), id = n.createImageData(256, 256), r = rnd(7); for (let i = 0; i < id.data.length; i += 4) { const v = r() * 255; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; } n.putImageData(id, 0, 0); }
const bokeh = (() => { const r = rnd(11); return Array.from({ length: 26 }, () => ({ x: r() * W, y: r() * H, rad: 20 + r() * 90, sp: 6 + r() * 18, a: 0.03 + r() * 0.07, ph: r() * 6.28 })); })();
function background(c, t, tint) {
  const g = c.createLinearGradient(0, 0, 0, H); g.addColorStop(0, COL.bg1); g.addColorStop(1, COL.bg0);
  c.fillStyle = g; c.fillRect(0, 0, W, H);
  const rg = c.createRadialGradient(CX, 820, 50, CX, 820, 900); rg.addColorStop(0, tint ?? 'rgba(160,110,125,0.22)'); rg.addColorStop(1, 'rgba(0,0,0,0)');
  c.fillStyle = rg; c.fillRect(0, 0, W, H);
  for (const b of bokeh) {
    const y = (b.y - t * b.sp + H * 10) % (H + 200) - 100, x = b.x + 30 * Math.sin(t * 0.3 + b.ph);
    const bg = c.createRadialGradient(x, y, 0, x, y, b.rad); bg.addColorStop(0, `rgba(235,196,124,${b.a})`); bg.addColorStop(1, 'rgba(235,196,124,0)');
    c.fillStyle = bg; c.fillRect(x - b.rad, y - b.rad, b.rad * 2, b.rad * 2);
  }
}
function grade(c, t) {
  const v = c.createRadialGradient(CX, 900, 500, CX, 900, 1300); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,0.55)');
  c.fillStyle = v; c.fillRect(0, 0, W, H);
  c.save(); c.globalAlpha = 0.045; c.globalCompositeOperation = 'overlay';
  const f = Math.floor(t * 30); c.translate(-(f * 37) % 256, -(f * 91) % 256);
  c.fillStyle = c.createPattern(noise, 'repeat'); c.fillRect(0, 0, W + 256, H + 256); c.restore();
}

// ---------- scenes ----------
// Each scene: [start, end, draw(c, t, lt)] — overlapping windows are cross-faded.
const SCENES = [];
const S = (a, b, fn) => SCENES.push({ a, b, fn });

// S1 HOOK 0 – 4.6
S(0, 4.6, (c, t) => {
  const k = P(t, 0, 1.3, easeOut);
  const cm = cam(CX, lerp(760, 1000, k), lerp(2.3, 1.08, k));
  withCam(c, cm, () => drawHead(c, { style: 'hijab', k: 1 }));
  // glowing contour pulse around the face opening
  const g = P(t, 1.3, 2.0) * (1 - P(t, 4.2, 4.6));
  if (g > 0) withCam(c, cm, () => {
    c.save(); c.globalAlpha = g * (0.6 + 0.4 * Math.sin(t * 6)); c.shadowColor = COL.gold; c.shadowBlur = 30; c.strokeStyle = COL.gold; c.lineWidth = 5;
    curvePath(c, makeCurve(OPEN_CHIN), -182, 170, 3, 0, 1.08); c.stroke(); c.restore();
  });
  words(c, t, [[{ w: 'KENAPA', t: 0.05 }, { w: 'MUKA', t: 0.44 }], [{ w: 'NAMPAK', t: 0.76 }, { w: 'LEBIH', t: 1.08 }], [{ w: 'KECIL?', t: 1.36, hi: 1 }]], { y: 205, size: 100 });
  words(c, t, [[{ w: 'tudung', t: 2.36 }, { w: 'sarung', t: 2.7 }, { w: 'berdagu', t: 3.0, hi: 1, col: COL.teal }]], { y: 1468, size: 48, weight: 700, color: COL.dim });
});

// S2 SAME FACE 4.6 – 12.4 : split comparison + calipers
S(4.4, 12.4, (c, t) => {
  const s = 0.58, cyH = 980;
  const L = cam(300, cyH, s), R = cam(690, cyH, s);
  c.save(); c.beginPath(); c.rect(0, 0, 495, H); c.clip(); withCam(c, L, () => drawHead(c, { style: 'hijab', k: 0 })); c.restore();
  c.save(); c.beginPath(); c.rect(495, 0, W, H); c.clip(); withCam(c, R, () => drawHead(c, { style: 'hijab', k: 1 })); c.restore();
  c.fillStyle = 'rgba(246,242,236,0.25)'; c.fillRect(493, 640, 3, 760);
  // ghost face outline under the chin piece
  const gh = P(t, 6.0, 6.8);
  if (gh > 0) withCam(c, R, () => { c.save(); c.globalAlpha = gh * 0.9; c.setLineDash([14, 12]); c.lineDashOffset = -t * 40; c.strokeStyle = COL.teal; c.lineWidth = 4 / s; curvePath(c, FACE, -150, 197, 3); c.stroke(); c.restore(); });
  // calipers measuring the true face width at cheek line
  const ck = P(t, 6.6, 7.6, easeOut);
  for (const cm of [L, R]) {
    const [xa, y] = cm.pt(-153, 0), [xb] = cm.pt(153, 0);
    const mid = (xa + xb) / 2, half = (xb - xa) / 2 * ck;
    if (ck > 0) {
      c.save(); c.strokeStyle = COL.teal; c.lineWidth = 3; c.globalAlpha = ck;
      for (const x of [mid - half, mid + half]) { c.beginPath(); c.moveTo(x, y - 70); c.lineTo(x, y + 70); c.stroke(); }
      c.restore(); arrowH(c, mid - half, mid + half, y + 52, COL.teal, 4, ck);
    }
  }
  const mm = P(t, 7.5, 8.5);
  label(c, t, 'LEBAR SAMA', 300, cyH + 250, { alpha: mm, align: 'center', size: 36 });
  label(c, t, 'LEBAR SAMA', 690, cyH + 250, { alpha: mm, align: 'center', size: 36 });
  label(c, t, 'TANPA DAGU', 300, 610, { alpha: P(t, 4.6, 5.1), align: 'center', size: 34, col: COL.dim });
  label(c, t, 'BERDAGU', 690, 610, { alpha: P(t, 4.6, 5.1), align: 'center', size: 34, col: COL.gold });
  // headline swaps
  const a1 = 1 - P(t, 8.8, 9.1);
  words(c, t, [[{ w: 'TAK', t: 5.96 }, { w: 'MENGECIL', t: 6.12, hi: 1 }], [{ w: '0 MM', t: 7.5, hi: 1, col: COL.teal }]], { y: 225, size: 92, alpha: a1 });
  words(c, t, [[{ w: 'YANG', t: 8.94 }, { w: 'BERUBAH:', t: 9.02 }], [{ w: 'CARA', t: 10.16 }, { w: 'OTAK', t: 10.59, hi: 1 }], [{ w: 'MEMBACANYA', t: 11.17 }]], { y: 205, size: 80 });
  // scanning sweep
  const sw = P(t, 9.9, 12.0, easeInOut);
  if (sw > 0 && sw < 1) {
    const y = lerp(560, 1400, sw);
    const g = c.createLinearGradient(0, y - 60, 0, y + 6); g.addColorStop(0, 'rgba(127,227,212,0)'); g.addColorStop(1, 'rgba(127,227,212,0.35)');
    c.fillStyle = g; c.fillRect(110, y - 60, 760, 66); c.fillStyle = COL.teal; c.fillRect(110, y, 760, 3);
  }
});

// S3 CONTOUR READING 12.3 – 21.0
S(12.2, 21.2, (c, t) => {
  const cm = cam(CX, 1010, lerp(1.0, 1.06, P(t, 12.2, 21)));
  withCam(c, cm, () => drawHead(c, { style: 'hijab', k: 0 }));
  // ruler (crossed out)
  const ra = win(t, 12.9, 15.5, 0.35, 0.4);
  if (ra > 0) {
    const [xa, y] = cm.pt(-190, -5), [xb] = cm.pt(190, -5);
    c.save(); c.globalAlpha = ra; c.fillStyle = 'rgba(235,196,124,0.92)'; roundRect(c, xa, y - 30, xb - xa, 60, 8); c.fill();
    c.fillStyle = '#3b2b12'; for (let i = 0; i <= 38; i++) { const x = xa + 12 + i * (xb - xa - 24) / 38; c.fillRect(x - 1.5, y - 30, 3, i % 5 ? 16 : 30); }
    const xk = P(t, 14.25, 14.6, easeOut);
    if (xk > 0) { c.strokeStyle = COL.rose; c.lineWidth = 12; c.lineCap = 'round'; c.beginPath(); c.moveTo(xa - 10, y - 60); c.lineTo(lerp(xa - 10, xb + 10, xk), lerp(y - 60, y + 60, xk)); c.stroke(); }
    c.restore();
  }
  words(c, t, [[{ w: 'BUKAN', t: 12.93 }, { w: 'PEMBARIS', t: 14.2, strike: 14.3 }]], { y: 250, size: 86, alpha: 1 - P(t, 15.0, 15.25) });
  words(c, t, [[{ w: 'OTAK', t: 15.24 }, { w: 'BACA', t: 15.48 }], [{ w: 'GARIS', t: 15.82, hi: 1 }, { w: 'LUAR', t: 16.12, hi: 1 }]], { y: 225, size: 92, alpha: 1 - P(t, 18.75, 19.0) });
  words(c, t, [[{ w: 'PENANDA', t: 18.92, hi: 1, col: COL.teal }], [{ w: 'LEBAR', t: 19.33 }, { w: 'MUKA', t: 19.64 }]], { y: 225, size: 92 });
  // traced visible contour (cheek -> jaw -> chin)
  const tr = P(t, 15.6, 17.0, easeInOut);
  if (tr > 0) withCam(c, cm, () => {
    c.save(); c.strokeStyle = COL.teal; c.lineWidth = 6; c.shadowColor = COL.teal; c.shadowBlur = 22; c.lineCap = 'round';
    const pts = []; for (let y = -40; y <= 197; y += 3) pts.push([FACE(y), y]);
    const full = [...pts.map(p => [-p[0], p[1]]).reverse(), ...pts];
    const half = Math.floor(full.length / 2), n = Math.floor(half * tr);
    c.beginPath(); for (let i = half - n; i <= half + n && i < full.length; i++) { const [x, y] = full[i]; i === half - n ? c.moveTo(x, y) : c.lineTo(x, y); }
    c.stroke(); c.restore();
  });
  // markers
  const pipi = cm.pt(152, -10), rahang = cm.pt(-128, 112), dagu = cm.pt(0, 197);
  const dot = (p, a) => { if (a <= 0) return; c.save(); c.globalAlpha = a; c.fillStyle = COL.teal; c.shadowColor = COL.teal; c.shadowBlur = 16; c.beginPath(); c.arc(p[0], p[1], 10, 0, 7); c.fill(); c.restore(); };
  const lead = (p, q, a) => { if (a <= 0) return; c.save(); c.globalAlpha = a; c.strokeStyle = COL.teal; c.lineWidth = 3; c.beginPath(); c.moveTo(p[0], p[1]); c.lineTo(q[0], q[1]); c.stroke(); c.restore(); };
  const aP = P(t, 17.0, 17.3), aR = P(t, 17.6, 17.9), aD = P(t, 18.22, 18.5);
  dot(pipi, aP); lead(pipi, [pipi[0] + 40, pipi[1] - 110], aP); label(c, t, 'PIPI', pipi[0] - 60, pipi[1] - 150, { alpha: aP });
  dot(rahang, aR); lead(rahang, [rahang[0] - 20, rahang[1] + 150], aR); label(c, t, 'RAHANG', rahang[0] - 70, rahang[1] + 190, { alpha: aR });
  dot(dagu, aD); lead(dagu, [dagu[0] + 150, dagu[1] + 110], aD); label(c, t, 'DAGU', dagu[0] + 110, dagu[1] + 150, { alpha: aD });
  // width cues
  const wa = P(t, 19.0, 19.6, easeOut);
  if (wa > 0) for (const yy of [0, 112]) { const [xa, y] = cm.pt(-FACE(yy) - 8, yy), [xb] = cm.pt(FACE(yy) + 8, yy); const m = (xa + xb) / 2, h = (xb - xa) / 2 * wa; arrowH(c, m - h, m + h, y, COL.gold, 5, wa); }
});

// S4 CHIN PIECE COVERS 20.9 – 30.4
S(20.9, 30.4, (c, t) => {
  const cm = cam(CX, 1010, lerp(1.06, 1.16, P(t, 20.9, 30.3)));
  const k = P(t, 21.2, 23.8, easeInOut);
  withCam(c, cm, () => drawHead(c, { style: 'hijab', k }));
  // persisting cues that dissolve on "hilang"
  const fade = 1 - P(t, 24.7, 25.4);
  const ap = fade * (1 - P(t, 21.6, 22.6) * 0.0);
  if (ap > 0) {
    for (const yy of [0, 112]) {
      const [xa, y] = cm.pt(-FACE(yy) - 8, yy), [xb] = cm.pt(FACE(yy) + 8, yy);
      const spread = P(t, 24.7, 25.4) * 60;
      arrowH(c, xa - spread, xb + spread, y, COL.gold, 5, ap);
    }
    const r = rnd(3); const dk = P(t, 24.75, 25.6);
    if (dk > 0 && dk < 1) for (let i = 0; i < 40; i++) {
      const yy = i % 2 ? 0 : 112, [x0, y0] = cm.pt((r() * 2 - 1) * 160, yy);
      c.fillStyle = `rgba(235,196,124,${(1 - dk) * 0.9})`; c.beginPath(); c.arc(x0 + (r() - 0.5) * 220 * dk, y0 + (r() - 0.5) * 220 * dk, 3 + r() * 4, 0, 7); c.fill();
    }
  }
  words(c, t, [[{ w: 'DAGU', t: 21.44, hi: 1 }, { w: 'TUTUP', t: 21.8 }], [{ w: 'RAHANG', t: 22.2 }, { w: '&', t: 22.6 }, { w: 'PIPI', t: 23.21 }]], { y: 225, size: 90, alpha: 1 - P(t, 24.6, 24.85) });
  words(c, t, [[{ w: 'PENANDA', t: 24.78 }], [{ w: 'HILANG', t: 24.85, strike: 25.0 }]], { y: 225, size: 92, alpha: 1 - P(t, 26.0, 26.3) });
  words(c, t, [[{ w: 'BENTUK', t: 26.95 }, { w: 'BUJUR', t: 27.47, hi: 1 }]], { y: 250, size: 96 });
  words(c, t, [[{ w: 'dilakar', t: 28.06 }, { w: 'oleh', t: 28.67 }, { w: 'kain', t: 28.88, hi: 1 }]], { y: 1468, size: 50, weight: 700, color: COL.dim });
  // oval contour trace
  const ov = P(t, 26.9, 29.0, easeInOut);
  if (ov > 0) withCam(c, cm, () => {
    const f = makeCurve(OPEN_CHIN); const pts = []; for (let y = -182; y <= 170; y += 3) pts.push([f(y), y]);
    const full = [...pts, ...pts.map(p => [-p[0], p[1]]).reverse()]; const n = Math.floor(full.length * ov);
    c.save(); c.strokeStyle = COL.gold; c.lineWidth = 6; c.shadowColor = COL.gold; c.shadowBlur = 26; c.translate(0, 0); c.scale(1.07, 1.03);
    c.beginPath(); for (let i = 0; i < n; i++) { const [x, y] = full[i]; i ? c.lineTo(x, y) : c.moveTo(x, y); } c.stroke(); c.restore();
  });
});

// S5 CONTOURING ANALOGY 30.2 – 39.8
S(30.2, 39.8, (c, t) => {
  const cm = cam(CX, 1030, lerp(0.98, 1.06, P(t, 30.2, 39.6)));
  const sh = P(t, 33.6, 35.2, easeInOut);
  const hj = P(t, 37.4, 38.6, easeInOut);
  withCam(c, cm, () => {
    drawHead(c, { style: 'bare', shade: sh * (1 - hj) });
    if (hj > 0) drawHead(c, { style: 'hijab', k: 1, hijabAlpha: hj, shade: 0 });
  });
  // brush strokes hint
  const br = win(t, 33.6, 35.6, 0.2, 0.4);
  if (br > 0) for (const s of [-1, 1]) {
    const yb = lerp(-60, 160, P(t, 33.6, 35.1)); const [x, y] = cm.pt(s * 138, yb);
    c.save(); c.globalAlpha = br; c.fillStyle = 'rgba(246,242,236,0.9)'; c.beginPath(); c.ellipse(x + s * 26, y, 12, 30, s * 0.5, 0, 7); c.fill();
    c.fillStyle = '#6b4a35'; c.fillRect(x + s * 26 - 4, y + 26, 8, 80); c.restore();
  }
  // slimming arrows
  const sa = win(t, 34.4, 37.2, 0.3, 0.3);
  if (sa > 0) for (const s of [-1, 1]) { const [x, y] = cm.pt(s * 230, 40); c.save(); c.globalAlpha = sa; c.strokeStyle = COL.gold; c.fillStyle = COL.gold; c.lineWidth = 6; c.beginPath(); c.moveTo(x + s * 50, y); c.lineTo(x - s * 4, y); c.stroke(); c.beginPath(); c.moveTo(x - s * 20, y); c.lineTo(x + s * 4, y - 16); c.lineTo(x + s * 4, y + 16); c.closePath(); c.fill(); c.restore(); }
  words(c, t, [[{ w: 'SAMA', t: 31.18 }, { w: 'MACAM', t: 31.41 }], [{ w: 'CONTOURING', t: 31.67, hi: 1 }]], { y: 225, size: 90, alpha: 1 - P(t, 33.4, 33.6) });
  words(c, t, [[{ w: 'TEPI', t: 34.23 }, { w: 'GELAP', t: 33.58 }], [{ w: '=', t: 35.21 }, { w: 'RAMPING', t: 36.15, hi: 1 }]], { y: 225, size: 92, alpha: 1 - P(t, 36.7, 36.95) });
  words(c, t, [[{ w: 'BEZANYA?', t: 36.85, col: COL.teal, hi: 1 }], [{ w: 'KAIN', t: 38.13 }, { w: 'TUTUP', t: 38.55 }, { w: 'TERUS', t: 38.87, hi: 1 }]], { y: 225, size: 90 });
  label(c, t, 'SOLEKAN', CX, 1500, { alpha: win(t, 31.7, 37.2), align: 'center', size: 36, col: COL.dim });
});

// S6 RIBBED MACRO 39.6 – 45.3
S(39.6, 45.3, (c, t) => {
  const lt = t - 39.6, zoom = lerp(1.0, 1.18, P(t, 39.6, 45.3));
  c.save(); c.translate(CX, 960); c.scale(zoom, zoom); c.rotate(-0.06); c.translate(-CX, -960);
  const [r, g, b] = COL.hijab, sp = 64;
  for (let x = -200; x < W + 200; x += sp) {
    c.beginPath();
    for (let y = -200; y <= H + 200; y += 20) { const xx = x + 8 * Math.sin(y / 210 + lt * 0.8) + lt * 14; y === -200 ? c.moveTo(xx, y) : c.lineTo(xx, y); }
    for (let y = H + 200; y >= -200; y -= 20) { const xx = x + sp + 8 * Math.sin(y / 210 + lt * 0.8) + lt * 14; c.lineTo(xx, y); }
    const gg = c.createLinearGradient(x + lt * 14, 0, x + sp + lt * 14, 0);
    gg.addColorStop(0, `rgb(${r * .45},${g * .45},${b * .45})`); gg.addColorStop(0.45, `rgb(${r * 1.05},${g * 1.05},${b * 1.05})`); gg.addColorStop(1, `rgb(${r * .5},${g * .5},${b * .5})`);
    c.fillStyle = gg; c.fill();
  }
  const sx = lerp(-600, 1700, P(t, 40.0, 44.8));
  const lg = c.createLinearGradient(sx - 300, 0, sx + 300, 400); lg.addColorStop(0, 'rgba(255,240,230,0)'); lg.addColorStop(0.5, 'rgba(255,240,230,0.22)'); lg.addColorStop(1, 'rgba(255,240,230,0)');
  c.fillStyle = lg; c.fillRect(-300, -300, W + 600, H + 600);
  c.restore();
  const pl = c.createLinearGradient(0, 120, 0, 760); pl.addColorStop(0, 'rgba(6,8,12,0.85)'); pl.addColorStop(1, 'rgba(6,8,12,0)');
  c.fillStyle = pl; c.fillRect(0, 0, W, 760);
  const fl = P(t, 43.6, 43.75) * (1 - P(t, 43.75, 44.4));
  if (fl > 0) { c.fillStyle = `rgba(255,245,235,${0.35 * fl})`; c.fillRect(0, 0, W, H); }
  words(c, t, [[{ w: 'RAMAI', t: 40.37 }, { w: 'SANGKA…', t: 40.63 }]], { y: 225, size: 56, weight: 700, color: COL.dim });
  words(c, t, [[{ w: 'RAHSIANYA', t: 41.41 }], [{ w: 'GARISAN', t: 42.31 }, { w: 'RIBBED?', t: 42.77, hi: 1 }]], { y: 330, size: 92 });
  label(c, t, 'INI YANG MENARIK', CX, 1460, { alpha: P(t, 43.63, 43.95), align: 'center', size: 46, col: COL.gold });
});

// stripes helpers
function stripes(c, x, y, w, h, dir, n, colA, colB) {
  c.save(); c.beginPath(); c.rect(x, y, w, h); c.clip(); c.fillStyle = colA; c.fillRect(x, y, w, h); c.fillStyle = colB;
  for (let i = 0; i < n; i++) dir === 'h' ? c.fillRect(x, y + (i + 0.5) * h / n - h / n / 4, w, h / n / 2) : c.fillRect(x + (i + 0.5) * w / n - w / n / 4, y, w / n / 2, h);
  c.restore();
}

// S7a HELMHOLTZ 45.2 – 50.7
S(45.2, 50.8, (c, t) => {
  const a = P(t, 45.3, 45.9, easeOut), sz = 300, y = 800;
  const xs = [140, 540];
  c.save(); c.globalAlpha = a;
  stripes(c, xs[0], y + (1 - a) * 40, sz, sz, 'h', 7, '#EDE6DC', '#1c2130');
  stripes(c, xs[1], y + (1 - a) * 40, sz, sz, 'v', 7, '#EDE6DC', '#1c2130');
  c.restore();
  const hl = P(t, 47.05, 47.5);
  if (hl > 0) {
    c.save(); c.globalAlpha = hl; c.strokeStyle = COL.gold; c.lineWidth = 6; c.shadowColor = COL.gold; c.shadowBlur = 20; c.strokeRect(xs[0] - 12, y - 12, sz + 24, sz + 24); c.restore();
    const up = P(t, 48.4, 49.2, easeOut);
    c.save(); c.globalAlpha = up; c.strokeStyle = COL.gold; c.fillStyle = COL.gold; c.lineWidth = 5;
    const ax = xs[0] + sz / 2; c.beginPath(); c.moveTo(ax, y - 30); c.lineTo(ax, y - 90); c.stroke(); c.beginPath(); c.moveTo(ax, y - 110); c.lineTo(ax - 14, y - 86); c.lineTo(ax + 14, y - 86); c.fill();
    c.beginPath(); c.moveTo(ax, y + sz + 30); c.lineTo(ax, y + sz + 90); c.stroke(); c.beginPath(); c.moveTo(ax, y + sz + 110); c.lineTo(ax - 14, y + sz + 86); c.lineTo(ax + 14, y + sz + 86); c.fill();
    c.restore();
  }
  // proof: same size
  const pr = P(t, 49.4, 50.0);
  if (pr > 0) { c.save(); c.globalAlpha = pr; c.setLineDash([12, 10]); c.strokeStyle = COL.teal; c.lineWidth = 3; c.beginPath(); c.moveTo(110, y); c.lineTo(870, y); c.moveTo(110, y + sz); c.lineTo(870, y + sz); c.stroke(); c.restore(); }
  label(c, t, 'SAIZ SAMA', CX, y + sz + 170, { alpha: pr, align: 'center', size: 36 });
  label(c, t, 'MELINTANG', xs[0] + sz / 2, y - 160, { alpha: a, align: 'center', size: 32, col: COL.dim });
  label(c, t, 'MENEGAK', xs[1] + sz / 2, y - 160, { alpha: a, align: 'center', size: 32, col: COL.dim });
  words(c, t, [[{ w: 'ILUSI', t: 45.66 }, { w: 'HELMHOLTZ', t: 46.07, hi: 1 }]], { y: 225, size: 84 });
  words(c, t, [[{ w: 'LEBIH', t: 48.77 }, { w: 'TINGGI', t: 49.03, hi: 1 }], [{ w: '&', t: 49.41 }, { w: 'SEMPIT', t: 49.59, hi: 1 }]], { y: 1260, size: 64 });
});

// hijab-wearing figure for the study
function figure(c, x, y, s, dir, widen) {
  c.save(); c.translate(x, y); c.scale(s, s);
  const wd = 1 + widen;
  c.beginPath(); c.moveTo(-70 * wd, 120); c.bezierCurveTo(-90 * wd, 300, -120 * wd, 520, -140 * wd, 700); c.lineTo(140 * wd, 700); c.bezierCurveTo(120 * wd, 520, 90 * wd, 300, 70 * wd, 120); c.closePath();
  c.save(); c.clip(); stripes(c, -160 * wd, 100, 320 * wd, 620, dir, dir === 'h' ? 12 : Math.round(9), '#EDE6DC', '#1c2130'); c.restore();
  const [r, g, b] = COL.hijab;
  c.fillStyle = `rgb(${r},${g},${b})`; c.beginPath(); c.moveTo(0, -120); c.bezierCurveTo(70, -120, 80, -40, 78, 20); c.bezierCurveTo(120, 60, 130, 120, 110, 200); c.lineTo(-110, 200); c.bezierCurveTo(-130, 120, -120, 60, -78, 20); c.bezierCurveTo(-80, -40, -70, -120, 0, -120); c.fill();
  c.fillStyle = COL.skinL; c.beginPath(); c.ellipse(0, -30, 42, 54, 0, 0, 7); c.fill();
  c.restore();
}
// S7b STUDY 50.5 – 61.2
S(50.5, 61.3, (c, t) => {
  const yr = Math.round(lerp(1990, 2011, P(t, 51.1, 52.4, easeOut)));
  words(c, t, [[{ w: String(yr), t: 50.6, hi: 1 }]], { y: 205, size: 100, alpha: 1 - P(t, 54.9, 55.15) });
  words(c, t, [[{ w: 'UNIVERSITI', t: 53.18 }, { w: 'YORK', t: 53.85, hi: 1, col: COL.teal }]], { y: 340, size: 56, weight: 800, alpha: 1 - P(t, 54.9, 55.15) });
  words(c, t, [[{ w: 'JALUR', t: 55.03 }, { w: 'MENEGAK', t: 55.35, hi: 1 }], [{ w: '≠', t: 55.97 }, { w: 'KURUS', t: 57.67, strike: 57.9 }]], { y: 225, size: 88, alpha: 1 - P(t, 58.8, 59.0) });
  words(c, t, [[{ w: 'MALAH,', t: 59.01 }], [{ w: 'LEBIH', t: 59.65 }, { w: 'LEBAR!', t: 59.93, hi: 1, col: COL.rose }]], { y: 225, size: 96 });
  const a = P(t, 50.8, 51.6, easeOut);
  const wv = P(t, 59.9, 60.6, easeOutBack) * 0.12;
  c.save(); c.globalAlpha = a;
  figure(c, 290, 820 + (1 - a) * 40, 0.78, 'h', 0);
  figure(c, 690, 820 + (1 - a) * 40, 0.78, 'v', wv);
  c.restore();
  const hv = P(t, 55.3, 55.8);
  if (hv > 0) { c.save(); c.globalAlpha = hv; c.strokeStyle = COL.gold; c.lineWidth = 5; c.shadowColor = COL.gold; c.shadowBlur = 18; roundRect(c, 560, 690, 260, 700, 24); c.stroke(); c.restore(); }
  if (wv > 0.01) { arrowH(c, 690 - 135 * (1 + wv), 690 + 135 * (1 + wv), 1420, COL.rose, 5, P(t, 59.9, 60.3)); }
  label(c, t, 'Thompson & Mikellidou (2011), i-Perception', CX, 1520, { alpha: P(t, 53.2, 53.8), align: 'center', size: 28, weight: 600, col: COL.dim, plate: false, pad: 0 });
});

// S8 STRETCH & SNUG 61.1 – 70.4
S(61.1, 70.4, (c, t) => {
  const cm = cam(CX, 1030, lerp(0.92, 1.02, P(t, 61.1, 70.3)));
  const bulk = 1 - P(t, 64.7, 66.4, easeInOut);
  const st = 1 + 0.45 * Math.sin(Math.PI * P(t, 63.4, 64.6));
  withCam(c, cm, () => drawHead(c, { style: 'hijab', k: 1, bulk, ribStretch: st }));
  // stretch arrows on "regangannya"
  const sa = win(t, 63.4, 64.9, 0.2, 0.3);
  if (sa > 0) for (const s of [-1, 1]) { const [x, y] = cm.pt(s * 300, -40); arrowH(c, s < 0 ? x - 60 : x, s < 0 ? x : x + 60, y, COL.teal, 5, sa); }
  // silhouette width bars
  const wa = P(t, 64.4, 64.9) * (1 - P(t, 69.6, 70.2));
  if (wa > 0) {
    const outer = outerCurve(bulk); const hw = outer(40);
    const [xa, y] = cm.pt(-hw, 40), [xb] = cm.pt(hw, 40);
    c.save(); c.globalAlpha = wa; c.strokeStyle = COL.gold; c.lineWidth = 3; c.setLineDash([10, 8]);
    for (const x of [xa, xb]) { c.beginPath(); c.moveTo(x, y - 260); c.lineTo(x, y + 260); c.stroke(); }
    c.restore();
  }
  words(c, t, [[{ w: 'KUASA', t: 61.46 }, { w: 'SEBENAR:', t: 61.92 }], [{ w: 'REGANGAN', t: 63.46, hi: 1, col: COL.teal }]], { y: 225, size: 90, alpha: 1 - P(t, 64.45, 64.7) });
  words(c, t, [[{ w: 'MELEKAP', t: 65.09 }, { w: 'KEMAS', t: 65.5, hi: 1 }]], { y: 225, size: 92, alpha: 1 - P(t, 67.9, 68.1) });
  words(c, t, [[{ w: 'tiada', t: 66.32 }, { w: 'kembang', t: 66.78 }, { w: 'di', t: 67.12 }, { w: 'tepi', t: 67.3, hi: 1 }]], { y: 1468, size: 50, weight: 700, color: COL.dim, alpha: 1 - P(t, 67.9, 68.1) });
  words(c, t, [[{ w: 'SILUET', t: 68.05 }, { w: 'KEKAL', t: 68.88 }], [{ w: 'SEMPIT', t: 69.27, hi: 1 }]], { y: 225, size: 92 });
});

// S9 RECAP 70.2 – 77.8
function icon(c, kind, x, y, s, col) {
  c.save(); c.translate(x, y); c.scale(s, s); c.strokeStyle = col; c.lineWidth = 6; c.lineCap = 'round'; c.lineJoin = 'round';
  if (kind === 0) { c.beginPath(); c.moveTo(-30, -20); c.quadraticCurveTo(-28, 25, 0, 32); c.quadraticCurveTo(28, 25, 30, -20); c.stroke(); c.fillStyle = col; c.globalAlpha = 0.5; c.fillRect(-34, 6, 68, 30); }
  if (kind === 1) { c.beginPath(); c.ellipse(0, 0, 24, 34, 0, 0, 7); c.stroke(); }
  if (kind === 2) { c.beginPath(); c.moveTo(0, -36); c.bezierCurveTo(26, -36, 28, -6, 26, 8); c.lineTo(34, 36); c.lineTo(-34, 36); c.lineTo(-26, 8); c.bezierCurveTo(-28, -6, -26, -36, 0, -36); c.stroke(); }
  c.restore();
}
S(70.2, 77.9, (c, t) => {
  const cm = cam(CX, 1120, 0.86);

  const items = [['RAHANG TERTUTUP', 70.71], ['KONTUR BUJUR', 71.9], ['SILUET KEMAS', 73.22]];
  items.forEach(([txt, tt], i) => {
    const a = P(t, tt, tt + 0.35, easeOut); if (a <= 0) return;
    const y = 560 + i * 200, x0 = 120, w = 740, h = 150;
    c.save(); c.globalAlpha = a; c.translate((1 - a) * -60, 0);
    c.fillStyle = 'rgba(10,12,18,0.82)'; roundRect(c, x0, y, w, h, 26); c.fill();
    c.strokeStyle = 'rgba(235,196,124,0.55)'; c.lineWidth = 2; roundRect(c, x0, y, w, h, 26); c.stroke();
    c.fillStyle = COL.gold; c.font = font(900, 46); c.textBaseline = 'middle'; c.fillText('0' + (i + 1), x0 + 36, y + h / 2 + 2);
    icon(c, i, x0 + 170, y + h / 2, 1, COL.teal);
    c.fillStyle = COL.text; c.font = font(900, 42); c.fillText(txt, x0 + 240, y + h / 2 + 2);
    c.restore();
    c.font = font(900, 42); checkBox(x0, y, x0 + Math.max(w, 240 + c.measureText(txt).width + 36), y + h, txt, t);
  });
  words(c, t, [[{ w: 'TIGA', t: 70.71 }, { w: 'RAHSIA', t: 70.75, hi: 1 }]], { y: 240, size: 84 });
  // eye
  const ea = P(t, 75.9, 76.4, easeOut);
  if (ea > 0) {
    const ex = CX, ey = 1300; c.save(); c.globalAlpha = ea; c.strokeStyle = COL.gold; c.lineWidth = 7;
    const open = 0.4 + 0.6 * ea;
    c.beginPath(); c.moveTo(ex - 110, ey); c.quadraticCurveTo(ex, ey - 90 * open, ex + 110, ey); c.quadraticCurveTo(ex, ey + 90 * open, ex - 110, ey); c.stroke();
    c.fillStyle = COL.gold; c.beginPath(); c.arc(ex + 10 * Math.sin(t * 4), ey, 30 * open, 0, 7); c.fill(); c.restore();
  }
  words(c, t, [[{ w: 'MENIPU', t: 75.92, hi: 1 }, { w: 'MATA', t: 76.39 }]], { y: 1430, size: 64 });
});

// S10 ENDING 77.6 – 86
S(77.6, DUR + 1, (c, t) => {
  const k = P(t, 77.6, 85.5, easeInOut);
  const cm = cam(CX, lerp(1080, 1040, k), lerp(1.2, 0.95, k));
  withCam(c, cm, () => drawHead(c, { style: 'hijab', k: 1 }));
  const gh = P(t, 78.1, 79.0) * (1 - P(t, 82.6, 83.8));
  if (gh > 0) withCam(c, cm, () => { c.save(); c.globalAlpha = gh * 0.85; c.setLineDash([14, 12]); c.lineDashOffset = -t * 30; c.strokeStyle = COL.teal; c.lineWidth = 4; curvePath(c, FACE, -150, 197, 3); c.stroke(); c.restore(); });
  // warm light sweep
  const sw = P(t, 80.4, 82.6);
  if (sw > 0 && sw < 1) { const x = lerp(-400, 1500, sw); const g = c.createLinearGradient(x - 250, 0, x + 250, 300); g.addColorStop(0, 'rgba(255,230,200,0)'); g.addColorStop(0.5, 'rgba(255,230,200,0.14)'); g.addColorStop(1, 'rgba(255,230,200,0)'); c.fillStyle = g; c.fillRect(0, 0, W, H); }
  words(c, t, [[{ w: 'MUKA', t: 78.06 }, { w: 'TAK', t: 78.14 }], [{ w: 'BERUBAH.', t: 78.3, hi: 1, col: COL.teal }]], { y: 225, size: 92 });
  words(c, t, [[{ w: 'Yang', t: 79.18 }, { w: 'berubah,', t: 79.5 }, { w: 'cara', t: 80.47 }], [{ w: 'otak', t: 80.93, hi: 1 }, { w: 'kita', t: 81.27 }, { w: 'mengukurnya.', t: 81.51 }]], { y: 1395, size: 52, weight: 700 });
});

function renderFrame(t) {
  background(ctx, t);
  for (const sc of SCENES) {
    if (t < sc.a || t > sc.b) continue;
    const fadeIn = sc.a === 0 ? 1 : P(t, sc.a, sc.a + 0.35, easeInOut);
    const fadeOut = sc.b >= DUR ? 1 : 1 - P(t, sc.b - 0.35, sc.b, easeInOut);
    const a = Math.min(fadeIn, fadeOut); if (a <= 0) continue;
    lctx.clearRect(0, 0, W, H);
    sc.fn(lctx, t);
    ctx.save(); ctx.globalAlpha = a; ctx.drawImage(layer, 0, 0); ctx.restore();
  }
  grade(ctx, t);
  const fo = P(t, 84.4, 85.9);
  if (fo > 0) { ctx.fillStyle = `rgba(0,0,0,${fo})`; ctx.fillRect(0, 0, W, H); }
}
window.renderFrame = renderFrame;
window.DUR = DUR;
window.ready = document.fonts.load('900 50px IX').then(() => Promise.all([500, 600, 700, 800].map(w => document.fonts.load(`${w} 50px IX`)))).then(() => true);
