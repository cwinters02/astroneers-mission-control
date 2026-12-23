// node tools/save_grades.cjs [REPO_DIR]
// Locks each finished night's grades into grades.json (from 10 AM Eastern the next day). The site shows the saved copy from then on.
// A saved night is only replaced when GRADE_METHOD in index.html changed, or when that night's list of games changed.
const fs = require('fs'), path = require('path'), http = require('http');
const dir = path.resolve(process.argv[2] || '.'), f = path.join(dir, 'grades.json');
let G = {method: '', nights: {}};
if (fs.existsSync(f)) { try { G = JSON.parse(fs.readFileSync(f)); if (!G.nights) throw 0; } catch (e) { console.error('grades.json is unreadable, leaving it alone'); process.exit(1); } }
const day = new Intl.DateTimeFormat('en-CA', {timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit'}).format(new Date(Date.now() - 10 * 3600e3));
const {chromium} = require('playwright');
const srv = http.createServer((q, r) => { let p = q.url.split('?')[0]; if (p === '/') p = '/index.html'; fs.readFile(path.join(dir, p), (e, d) => { r.writeHead(e ? 404 : 200, {'content-type': p.endsWith('.json') ? 'application/json' : 'text/html'}); r.end(d); }); });
srv.listen(0, async () => {
  const b = await chromium.launch({executablePath: process.env.CHROMIUM_PATH || undefined, args: ['--proxy-server=direct://', '--host-resolver-rules=MAP script.google.com 127.0.0.1:9']});
  try {
    const pg = await b.newPage(); await pg.route(/script\.google/, r => r.abort());
    await pg.goto('http://127.0.0.1:' + srv.address().port + '/');
    await pg.waitForFunction(() => { try { return window.AST.computeGrades().length > 0; } catch (e) { return false; } }, null, {timeout: 30000});
    const N = JSON.parse(await pg.evaluate(() => JSON.stringify(window.AST.gradeDump()))), out = {method: N.method, nights: {}}, added = [];
    if (G.method === N.method) Object.assign(out.nights, G.nights);
    for (const [k, v] of Object.entries(N.nights)) {
      const was = out.nights[k];
      if (k >= day || (was && was.ids.join() === v.ids.join())) continue;
      out.nights[k] = v; added.push(k);
    }
    if (added.length) { out.nights = Object.fromEntries(Object.entries(out.nights).sort((x, y) => x[0] < y[0] ? -1 : 1)); fs.writeFileSync(f, JSON.stringify(out)); }
    console.log('grades: ' + (added.length ? 'locked ' + added.join(', ') : 'nothing new to lock') + ' (' + out.method + ')');
  } catch (e) { console.error('grades: ' + e.message); process.exitCode = 1; }
  await b.close(); srv.close();
});
