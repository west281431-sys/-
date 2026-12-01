const { chromium } = require('playwright'); const path = require('path');
const cfg = JSON.parse(process.argv[2]); const out = process.argv[3];
(async () => {
  const b = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  p.on('pageerror', e => console.error('ERR', e.message));
  await p.goto('file://' + path.join(__dirname, 'cover.html'));
  await p.evaluate(c => window.draw(c), cfg);
  await p.locator('canvas').screenshot({ path: out });
  await b.close(); console.log('ok', out);
})();
