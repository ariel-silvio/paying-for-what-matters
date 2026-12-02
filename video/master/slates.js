// Renders a transparent 1920x1080 PNG label for every scene in edl.json that has "clip": null.
// Usage: node video/master/slates.js   -> video/master/build/slate_<id>.png
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const edl = JSON.parse(fs.readFileSync(path.join(__dirname, 'edl.json')));
const OUT = path.join(__dirname, 'build'); fs.mkdirSync(OUT, { recursive: true });
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  for (const s of edl.scenes.filter((x) => x.clip === null)) {
    const html = `<!doctype html><html><head><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;1,6..72,400&family=Archivo:wght@400;500&display=swap">
<style>html,body{margin:0;background:transparent}#s{position:relative;width:1920px;height:1080px}
.box{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);text-align:center;color:#ECE7DF;text-shadow:0 2px 18px rgba(0,0,0,.6)}
.l{font:500 22px/1 Archivo,Arial;letter-spacing:.24em;text-transform:uppercase;color:#C2814F}
.n{font:400 72px/1.1 Newsreader,Georgia,serif;margin:22px 0 14px}.d{font:400 30px/1.4 Archivo,Arial;color:#CFC9C0}
.hr{width:120px;height:1px;background:#C2814F;margin:26px auto 0}</style></head><body><div id="s"><div class="box">
<div class="l">Awaiting clip · ${s.id}</div><div class="n">${s.speaker}</div>
<div class="d">Seat ${s.seat} · target ${s.dur.toFixed(0)} s</div><div class="hr"></div></div></div></body></html>`;
    await p.setContent(html, { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: path.join(OUT, `slate_${s.id}.png`), omitBackground: true });
    console.log('slate', s.id);
  }
  await b.close();
})();
