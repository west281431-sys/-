const { chromium } = require('playwright');
const fs = require('fs'); const path = require('path');
const out = process.argv[2];
const list = process.argv[3] ? process.argv[3].split(',').map(Number) : null;
const cfg = JSON.parse(fs.readFileSync(path.join(__dirname, 'cues.json')));
const FPS = 30, TOTAL = Math.round(cfg.dur * FPS);
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const env = JSON.parse(fs.readFileSync(path.join(__dirname, 'build/envelope.json')));
  const browser = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const jobs = list ? list.map(t => ({ t, name: `prev_${String(t).replace('.', '_')}.jpg` }))
                    : [...Array(TOTAL).keys()].map(f => ({ t: f / FPS, name: `f_${String(f).padStart(4, '0')}.jpg` }));
  let next = 0;
  await Promise.all(Array.from({ length: Math.min(4, jobs.length) }, async () => {
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
    page.on('pageerror', e => console.error('PAGE ERROR', e.message));
    await page.goto('file://' + path.join(__dirname, 'weather.html'));
    await page.evaluate(([e, c, s, d]) => window.setup(e, c, s, d), [env, cfg.cues, cfg.subs, cfg.dur]);
    while (next < jobs.length) { const j = jobs[next++]; const url = await page.evaluate(t => window.renderFrame(t), j.t); fs.writeFileSync(path.join(out, j.name), Buffer.from(url.split(',')[1], 'base64')); }
  }));
  await browser.close(); console.log('done', jobs.length);
})();
