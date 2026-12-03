// Renders one transparent 1920x1080 PNG per caption listed in build/captions.json (written by build.py).
// Usage: node video/master/captions.js   -> video/master/build/cap_NNN.png
// Style (brand "Measured"): Archivo 500, bone, no box, soft shadow, bottom centre, at most 2 lines.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const BUILD = path.join(__dirname, 'build');
const caps = JSON.parse(fs.readFileSync(path.join(BUILD, 'captions.json')));
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  for (const [i, c] of caps.entries()) {
    const html = `<!doctype html><html><head><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@500&display=swap">
<style>html,body{margin:0;background:transparent}#s{position:relative;width:1920px;height:1080px}
.c{position:absolute;left:50%;bottom:58px;transform:translateX(-50%);width:max-content;max-width:1180px;text-align:center;
font:500 42px/1.28 Archivo,Arial,sans-serif;color:#ECE7DF;letter-spacing:.005em;
text-shadow:0 0 3px rgba(10,10,12,.95),0 2px 6px rgba(10,10,12,.85),0 0 22px rgba(10,10,12,.6)}</style></head>
<body><div id="s"><div class="c">${esc(c.text)}</div></div></body></html>`;
    await p.setContent(html, { waitUntil: 'networkidle' }); await p.evaluate(() => document.fonts.ready);
    await p.screenshot({ path: path.join(BUILD, `cap_${String(i).padStart(3, '0')}.png`), omitBackground: true });
  }
  console.log('captions rendered:', caps.length);
  await b.close();
})();
