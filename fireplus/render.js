const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const out = process.argv[2]; const list = process.argv[3] ? process.argv[3].split(',').map(Number) : null;
const N = 15 * 30;
(async () => { fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const jobs = list ? list.map(t => ({ t, name: 'prev_' + String(t).replace('.', '_') + '.jpg' })) : [...Array(N).keys()].map(f => ({ t: f / 30, name: 'f_' + String(f).padStart(4, '0') + '.jpg' }));
  let next = 0;
  await Promise.all([0, 1, 2, 3].slice(0, Math.min(4, jobs.length)).map(async () => {
    const p = await b.newPage({ viewport: { width: 1080, height: 1920 } }); p.on('pageerror', e => console.error('ERR', e.message));
    await p.goto('file://' + path.join(__dirname, 'promo.html')); await p.evaluate(() => window.setup());
    while (next < jobs.length) { const j = jobs[next++]; const u = await p.evaluate(t => window.renderFrame(t), j.t); fs.writeFileSync(path.join(out, j.name), Buffer.from(u.split(',')[1], 'base64')); }
  })); await b.close(); console.log('done', jobs.length); })();
