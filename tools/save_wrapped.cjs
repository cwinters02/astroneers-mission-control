// node tools/save_wrapped.cjs [REPO_DIR]
// Once a Wrapped year is over (10 AM Eastern on Jan 1 or later), saves every deck into wrapped.json exactly as it looked.
// The site then shows the saved copy, so later rating or scoring changes can't rewrite it. Never overwrites a saved year. FORCE_WRAP=1 is for testing.
const fs = require('fs'), path = require('path'), http = require('http');
const dir = path.resolve(process.argv[2] || '.'), f = path.join(dir, 'wrapped.json');
let W = {}; try { W = JSON.parse(fs.readFileSync(f)); } catch (e) { if (fs.existsSync(f)) { console.error('wrapped.json is unreadable, leaving it alone'); process.exit(1); } }
const src = fs.readFileSync(path.join(dir, 'index.html'), 'utf8').match(/const WRAP=\{y:(\d+),end:'([\d-]+)'/), y = src[1], end = src[2];
const day = new Intl.DateTimeFormat('en-CA', {timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit'}).format(new Date(Date.now() - 10 * 3600e3));
if (W[y]) { console.log('wrapped: ' + y + ' already saved'); process.exit(0); }
if (day <= end && !process.env.FORCE_WRAP) { console.log('wrapped: ' + y + ' is still running'); process.exit(0); }
const {chromium} = require('playwright');
const srv = http.createServer((q, r) => { let p = q.url.split('?')[0]; if (p === '/') p = '/index.html'; fs.readFile(path.join(dir, p), (e, d) => { r.writeHead(e ? 404 : 200, {'content-type': p.endsWith('.json') ? 'application/json' : 'text/html'}); r.end(d); }); });
srv.listen(0, async () => {
  const b = await chromium.launch({executablePath: process.env.CHROMIUM_PATH || undefined, args: ['--proxy-server=direct://', '--host-resolver-rules=MAP script.google.com 127.0.0.1:9']}), pg = await b.newPage();
  await pg.route(/script\.google/, r => r.abort());
  await pg.goto('http://127.0.0.1:' + srv.address().port + '/'); await pg.waitForTimeout(1500);
  const d = await pg.evaluate(() => JSON.stringify(window.AST.wrapDump())), o = JSON.parse(d);
  if (Object.keys(o.decks).length !== 6) { console.error('wrapped: only got ' + Object.keys(o.decks) + ', not saving'); process.exitCode = 1; }
  else { W[y] = o; fs.writeFileSync(f, JSON.stringify(W)); console.log('wrapped: saved ' + y + ', ' + Math.round(d.length / 1024) + ' KB'); }
  await b.close(); srv.close();
});
