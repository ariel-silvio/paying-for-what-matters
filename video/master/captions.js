// Renders one transparent 1920x1080 PNG per caption listed in build/captions.json (written by build.py).
// Usage: node video/master/captions.js   -> video/master/build/cap_NNN.png
// Style (brand "Measured", like minutes of the meeting): Newsreader in bone with a soft shadow, a short copper hairline above,
// and on a speaker's first line a copper label "Seat A · Name".
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const BUILD = path.join(__dirname, 'build');
const caps = JSON.parse(fs.readFileSync(path.join(BUILD, 'captions.json')));
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  for (const [i, c] of caps.entries()) {
    const html = `<!doctype html><html><head><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400&family=Archivo:wght@500&display=swap">
<style>html,body{margin:0;background:transparent}#s{position:relative;width:1920px;height:1080px}
.fade{position:absolute;left:0;right:0;bottom:0;height:300px;background:linear-gradient(0deg,rgba(20,20,23,.62) 0%,rgba(20,20,23,.32) 45%,rgba(20,20,23,0) 100%)}
.c{position:absolute;left:50%;bottom:56px;transform:translateX(-50%);width:max-content;max-width:1240px;text-align:center}
.lbl{font:500 17px/1 Archivo,Arial,sans-serif;letter-spacing:.24em;text-transform:uppercase;color:#C2814F;margin-bottom:14px}
.hr{width:44px;height:1px;background:#C2814F;margin:0 auto 16px}
.t{font:400 46px/1.22 Newsreader,Georgia,serif;color:#ECE7DF;text-shadow:0 0 2px rgba(10,10,12,.9),0 2px 10px rgba(10,10,12,.7)}</style></head>
<body><div id="s"><div class="c">${c.label ? `<div class="lbl">${esc(c.label)}</div>` : ''}<div class="hr"></div><div class="t">${esc(c.text)}</div></div></div></body></html>`;
    await p.setContent(html, { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: path.join(BUILD, `cap_${String(i).padStart(3, '0')}.png`), omitBackground: true });
  }
  console.log('captions rendered:', caps.length);
  await b.close();
})();
