// node tools/pull_dtw.cjs [REPO_DIR]
// ChelHead's feed has no DTW, but its club page shows "Deserve to Win" for the latest games. Load that page in a headless browser,
// read each "A 6 at B 7 ... Deserve to Win: 28%" line, and fill dtw on the matching game in matches.json (only where it is empty).
// Never fails the update: any problem just prints a line and exits 0.
const fs = require('fs'), path = require('path');
const dir = process.argv[2] || process.cwd(), mp = path.join(dir, 'matches.json');
const ME = 'Astroneers';
(async () => {
  let chromium;
  try { ({chromium} = require('playwright')); } catch (e) { return console.log('DTW: playwright not available'); }
  const b = await chromium.launch(process.env.CHROMIUM_PATH ? {executablePath: process.env.CHROMIUM_PATH} : {});
  try {
    const p = await b.newPage({userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'});
    await p.goto('https://chelhead.com/view-club/common-gen5/69789', {waitUntil: 'domcontentloaded', timeout: 45000});
    await p.waitForSelector('ion-segment-button', {timeout: 30000}).catch(() => console.log('DTW: tabs never appeared'));
    await p.waitForTimeout(1500);
    try { await p.locator('ion-segment-button').filter({hasText: 'Matches'}).first().click({timeout: 10000}); console.log('DTW: opened the Matches tab'); } catch (e) { console.log('DTW: could not click Matches: ' + e.message.split('\n')[0]); }
    console.log('DTW tabs: ' + JSON.stringify(await p.evaluate(() => [...document.querySelectorAll('*')].filter(e => e.children.length === 0 && /^Matches$/.test(e.textContent.trim())).map(e => { const r = e.getBoundingClientRect(); const chain = []; let x = e; for (let i = 0; i < 4 && x; i++, x = x.parentElement) chain.push(x.tagName.toLowerCase() + (x.getAttribute('role') ? '[' + x.getAttribute('role') + ']' : '') + (x.className && typeof x.className === 'string' ? '.' + x.className.split(' ')[0] : '')); return chain.join('<') + ' @' + Math.round(r.x) + ',' + Math.round(r.y) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height); }))));
    await p.waitForFunction(() => /Deserve to Win: \d+%/.test(document.body.innerText + [...document.querySelectorAll('[aria-label]')].map(e => e.getAttribute('aria-label')).join(' ')), null, {timeout: 40000}).catch(() => {});
    const txt = await p.evaluate(() => document.body.innerText + '\n' + [...document.querySelectorAll('[aria-label]')].map(e => e.getAttribute('aria-label')).join('\n'));
    const seen = new Set(), found = [];
    for (const m of txt.matchAll(/\. ([^.\n]+?) (\d+) at ([^.\n]+?) (\d+)\. Shots on goal[^\n]*?Deserve to Win: (\d+)%/g)) {
      const k = m[0]; if (seen.has(k)) continue; seen.add(k);
      const [, a, sa, bn, sb, d] = m;
      if (a.trim() === ME) found.push({opp: bn.trim(), us: +sa, th: +sb, dtw: +d});
      else if (bn.trim() === ME) found.push({opp: a.trim(), us: +sb, th: +sa, dtw: +d});
    }
    console.log('DTW: read ' + found.length + ' games from ChelHead');
    if (!found.length) { console.log('DTW debug: title=' + (await p.title()) + ' len=' + txt.length + ' hasDeserve=' + /Deserve/.test(txt) + ' sample=' + JSON.stringify(txt.slice(0, 300)) + ' dtwline=' + JSON.stringify((txt.match(/.{0,80}Deserve to Win.{0,40}/) || [''])[0])); return; }
    const M = JSON.parse(fs.readFileSync(mp)); let set = 0;
    found.forEach(f => {
      const g = M.matches.find(x => x.opp && x.opp.name === f.opp && Number(x.us.score) === f.us && Number(x.opp.score) === f.th && x.dtw == null);
      if (g) { g.dtw = f.dtw; set++; }
    });
    if (set) fs.writeFileSync(mp, JSON.stringify(M));
    console.log('DTW: filled ' + set + ' games');
  } catch (e) { console.log('DTW: skipped (' + e.message.split('\n')[0] + ')'); }
  finally { await b.close(); }
})();
