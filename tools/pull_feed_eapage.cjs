// node tools/pull_feed_eapage.cjs OUT.json [REPO_DIR]
// LAST-RESORT backup feed: reads the match history page on ea.com in a headless browser (the page is built from web components,
// so the text is read out of its shadow DOM). It only has basic box-score numbers (no puck time, passing, shot locations or DTW),
// no match ids and only "hours ago" times, so it ONLY returns games that are not already in matches.json, with an estimated time.
// Exits 1 on any problem so the workflow can fail loudly.
const fs = require('fs'), path = require('path');
const out = process.argv[2] || 'feed.json', dir = process.argv[3] || process.cwd();
const ME = '69789';
const URL_ = `https://www.ea.com/games/nhl/nhl-27/pro-clubs/match-history?clubId=${ME}&platform=common-gen5`;
const MAP = {WINTRXS: 'astroneer_moose', TheCicc_WP: 'astroneer_flappy', TheHoax_WP: 'astroneer_gordy', Toastedlemur669: 'astroneer_gumbo'};
const POS = {'Center': 'center', 'Left Wing': 'leftWing', 'Right Wing': 'rightWing', 'Defenseman': 'defenseMen', 'Goalie': 'goalie'};
const KEYS = 'position,skgoals,skassists,skplusmin,skpim,skshots,skhits,skfow,skgiveaways,sktakeaways,glsaves,glshots,glga,glsavepct'.split(',');
const LAB = {'Assists': 'skassists', 'Plus Minus': 'skplusmin', 'Penalty Minutes': 'skpim', 'Shots': 'skshots', 'Hits': 'skhits', 'Faceoff Wins': 'skfow', 'Giveaways': 'skgiveaways', 'Takeaways': 'sktakeaways', 'Saves': 'glsaves', 'Goalie Shots': 'glshots', 'Goals Against': 'glga', 'Save Percentage': 'glsavepct'};
const UNIT = {minute: 60, minutes: 60, hour: 3600, hours: 3600, day: 86400, days: 86400};

// tokens -> games. Exported so it can be tested on saved text.
function parse(tok, nowSec) {
  const starts = tok.map((t, i) => /^(Minutes?|Hours?|Days?) Ago:?$/i.test(t) ? i : -1).filter(i => i >= 0);
  const games = [];
  starts.forEach((s, k) => {
    const t = tok.slice(s, (starts[k + 1] != null ? starts[k + 1] : tok.length));
    const unit = (t[0].match(/^(\w+?)s? Ago/i) || [])[1].toLowerCase(), amt = Number(t[1]);
    const usName = t[2], us = Number(t[3]), oppName = t[4], th = Number(t[5]);
    if (!usName || !oppName || !Number.isFinite(us) || !Number.isFinite(th)) return;
    const si = t.indexOf('Skater Shots');
    const usShots = si > 0 ? Number(t[si - 1]) : null, thShots = si > 0 ? Number(t[si + 1]) : null;
    const rows = [], seen = new Set();
    for (let i = 6; i < t.length - 2; i++) {
      if (!(t[i] in MAP) || !(t[i + 1] in POS) || seen.has(t[i])) continue;
      const r = {position: POS[t[i + 1]]};
      let j = i + 2; if (t[j] === 'Goals') j++;
      r.skgoals = Number(t[j]); j++;
      for (; j < t.length; j++) {
        if (t[j] in MAP && t[j + 1] in POS) break;
        if (LAB[t[j]] && /^-?\d+(\.\d+)?$/.test(t[j + 1] || '')) { r[LAB[t[j]]] = Number(t[j + 1]); j++; }
        if (t[j] === 'Save Percentage') { j += 2; break; }
      }
      seen.add(t[i]); rows.push([MAP[t[i]], ...KEYS.map(k => r[k] == null ? null : r[k])]);
    }
    let og = null;
    for (let i = 6; i < t.length - 1; i++) if (t[i + 1] === 'Goalie' && !(t[i] in MAP)) {
      const sv = t.indexOf('Saves', i), gs = t.indexOf('Goalie Shots', i);
      if (sv > 0 && gs > 0) { og = {shots: Number(t[gs + 1]), saves: Number(t[sv + 1]), toi: 3600}; break; }
    }
    games.push({og, unit, amt, ts: Math.round(nowSec - amt * UNIT[unit] - UNIT[unit] / 2), opp: oppName, us, th, usShots, thShots, rows});
  });
  return games;
}
module.exports = {parse};
if (require.main === module) (async () => {
  const {chromium} = require('playwright');
  const b = await chromium.launch({executablePath: process.env.CHROMIUM_PATH || undefined, args: ['--disable-http2', '--disable-blink-features=AutomationControlled']});
  let tok;
  try {
    const p = await b.newPage({userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'});
    await p.goto(URL_, {waitUntil: 'domcontentloaded', timeout: 45000});
    await p.waitForFunction(() => { const e = document.querySelector('ea-proclub-match-history'); return e && e.shadowRoot && /Ago/.test(e.shadowRoot.textContent); }, null, {timeout: 45000});
    await p.waitForTimeout(2500);
    tok = await p.evaluate(() => {
      const acc = [], walk = n => { if (n.tagName === 'STYLE' || n.tagName === 'SCRIPT') return; if (n.shadowRoot) walk(n.shadowRoot);
        [...(n.childNodes || [])].forEach(c => { if (c.nodeType === 3) { const t = c.textContent.trim(); if (t) acc.push(t); } else walk(c); }); };
      walk(document.querySelector('ea-proclub-match-history')); return acc;
    });
  } finally { await b.close(); }
  const now = Math.floor(Date.now() / 1000), all = parse(tok, now);
  console.log('EA page: read ' + all.length + ' games');
  const M = JSON.parse(fs.readFileSync(path.join(dir, 'matches.json')));
  const latest = M.matches.find(m => m.us && m.us.division != null);
  const div = latest ? 11 - latest.us.division : 5;
  // skip anything already stored: same opponent and score within 6 hours of the estimated time (the page only gives "N hours ago")
  const fresh = all.filter(g => g.rows.length <= 4 && !M.matches.some(m => m.opp && m.opp.name === g.opp && Number(m.us.score) === g.us && Number(m.opp.score) === g.th && Math.abs((m.ts || 0) - g.ts) < 6 * 3600));
  const games = fresh.map(g => ({id: 'eapage-' + g.ts + '-' + g.opp.replace(/\W+/g, '').slice(0, 12), ts: g.ts, type: 'public', opp: g.opp, oppClubId: null, us: g.us, th: g.th,
    usShots: g.usShots, thShots: g.thShots, usDivision: div, oppDivision: div, usDnfWin: 0, oppDnfWin: 0, dtw: null, oppGoalie: g.og, oppPlayers: 3, rows: g.rows}));
  console.log('EA page: ' + games.length + ' new games not already stored');
  fs.writeFileSync(out, JSON.stringify({pulledAt: new Date().toISOString(), source: 'EA match history page (backup, basic stats only)', keys: ['name', ...KEYS], games, club: null}));
})().catch(e => { console.error('EA PAGE FAILED: ' + e.message); process.exit(1); });
