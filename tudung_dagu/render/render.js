// Usage: node render.js preview out_dir t1 t2 ...   |   node render.js full out.mp4 [start end]
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs'), path = require('path');

(async () => {
  const [mode, out, ...rest] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('console', m => console.log('[page]', m.text()));
  page.on('pageerror', e => { console.error('[pageerror]', e.message); process.exitCode = 1; });
  await page.goto('file://' + path.join(__dirname, 'scene.html'));
  await page.evaluate(() => window.ready);
  const fonts = await page.evaluate(() => document.fonts.check('900 50px IX'));
  if (!fonts) throw new Error('Inter font failed to load');
  const grab = async (t, q) => {
    const d = await page.evaluate(([t, q]) => { renderFrame(t); return document.getElementById('c').toDataURL(q ? 'image/jpeg' : 'image/png', q || undefined); }, [t, q]);
    return Buffer.from(d.split(',')[1], 'base64');
  };
  if (mode === 'preview') {
    fs.mkdirSync(out, { recursive: true });
    for (const s of rest) fs.writeFileSync(path.join(out, `f_${(+s).toFixed(2)}.png`), await grab(+s));
  } else {
    const dur = await page.evaluate(() => window.DUR);
    const fps = 30, a = rest[0] ? +rest[0] : 0, b = rest[1] ? +rest[1] : dur;
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(fps), '-i', '-',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-r', String(fps), out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const n0 = Math.round(a * fps), n1 = Math.round(b * fps);
    const t0 = Date.now();
    for (let f = n0; f < n1; f++) {
      const buf = await grab(f / fps, 0.95);
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (f % 300 === 0) console.log(`frame ${f}/${n1} ${((Date.now() - t0) / 1000).toFixed(0)}s`);
    }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
  }
  const v = await page.evaluate(() => window.__violations);
  const uniq = {}; for (const x of v) uniq[x.label] = uniq[x.label] || x;
  fs.writeFileSync(path.join(path.dirname(path.resolve(out)), (mode === 'preview' ? 'violations_preview' : 'violations_' + path.basename(out)) + '.json'), JSON.stringify(v));
  console.log('safe-zone violations:', v.length, JSON.stringify(Object.values(uniq)));
  await browser.close();
})();
