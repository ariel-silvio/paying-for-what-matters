// Usage: node video/graphics/render.js [scene ...]   (serves the repo on :8765; needs Playwright + ffmpeg)
// Overlays (alpha): title, res1..res5, carried  -> out/<id>.png (final frame) + out/<id>.webm (VP9 with alpha)
// Full frame:       coldopen, verdict_most, verdict_least, close -> out/<id>.mp4 (H.264 High 4.1, bt709)
const { chromium } = require('playwright');
const { execFileSync, spawn } = require('child_process');
const fs = require('fs'), path = require('path'), os = require('os');
const ROOT = path.resolve(__dirname, '../..'), OUT = path.join(__dirname, 'out');
const ALPHA = ['title', 'res1', 'res2', 'res3', 'res4', 'res5', 'carried', 'close_text', 'card_m1', 'card_m2', 'card_m3', 'card_l1', 'card_l2', 'card_l3'];
const FULL = ['coldopen', 'verdict_most', 'verdict_least', 'close'];
const want = process.argv.slice(2).length ? process.argv.slice(2) : [...ALPHA, ...FULL];
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const srv = spawn('python3', ['-m', 'http.server', '8765'], { cwd: ROOT, stdio: 'ignore' });
  await new Promise((r) => setTimeout(r, 800));
  const b = await chromium.launch();
  try {
    for (const id of want) {
      const alpha = ALPHA.includes(id);
      const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
      await p.goto(`http://localhost:8765/video/graphics/render.html?scene=${id}${alpha ? '&alpha=1' : ''}`, { waitUntil: 'networkidle' });
      await p.evaluate(() => window.ready);
      const dur = await p.evaluate(() => window.DUR), N = Math.round(dur * 30);
      const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'gfx-'));
      for (let f = 0; f < N; f++) {
        await p.evaluate((t) => window.render(t), f / 30);
        await p.screenshot({ path: path.join(tmp, `f${String(f).padStart(4, '0')}.png`), omitBackground: alpha });
      }
      const frames = path.join(tmp, 'f%04d.png');
      if (alpha) {
        fs.copyFileSync(path.join(tmp, `f${String(N - 1).padStart(4, '0')}.png`), path.join(OUT, `${id}.png`));
        execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', '30', '-i', frames, '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuva420p', '-b:v', '0', '-crf', '30', '-row-mt', '1', '-auto-alt-ref', '0', path.join(OUT, `${id}.webm`)]);
      } else {
        execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', '30', '-i', frames, '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-profile:v', 'high', '-level:v', '4.1',
          '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', path.join(OUT, `${id}.mp4`)]);
      }
      fs.rmSync(tmp, { recursive: true, force: true });
      console.log('rendered', id, dur + 's');
      await p.close();
    }
  } finally { await b.close(); srv.kill(); }
})();
