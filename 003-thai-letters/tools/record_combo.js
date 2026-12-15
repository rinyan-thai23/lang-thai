const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const root = '/home/user/lang-thai/docs';
const types = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'application/javascript', '.json': 'application/json', '.mp3': 'audio/mpeg', '.png': 'image/png', '.webmanifest': 'application/json' };
const srv = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); } }); }).listen(8766);
(async () => {
  const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  const mode = process.argv[2];
  if (mode === 'shot') {
    const pg = await b.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
    await pg.goto('http://127.0.0.1:8766/003-thai-letters/01.html#combo'); await pg.waitForTimeout(800);
    const el = await pg.$('#combo'); await el.screenshot({ path: '/tmp/combo_a.png' });
    await pg.evaluate(() => window.__combo.start()); await pg.waitForTimeout(1600);
    await el.screenshot({ path: '/tmp/combo_b.png' });
  } else {
    const ctx = await b.newContext({ viewport: { width: 540, height: 960 }, recordVideo: { dir: '/tmp/vid', size: { width: 540, height: 960 } } });
    const t0 = Date.now();
    const pg = await ctx.newPage();
    await pg.goto('http://127.0.0.1:8766/003-thai-letters/01.html?video=1');
    await pg.waitForTimeout(1200);
    await pg.evaluate(() => window.__combo.start());
    await pg.waitForFunction(() => !document.querySelector('.stage').classList.contains('run'), null, { timeout: 300000, polling: 500 });
    await pg.waitForTimeout(1000);
    const log = await pg.evaluate(() => window.__log);
    const vp = await pg.video().path();
    await ctx.close();
    fs.writeFileSync('/tmp/vid/log.json', JSON.stringify({ t0, log, vp }));
  }
  await b.close(); srv.close();
})();
