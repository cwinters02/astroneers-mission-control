/*
  Astroneers Props sync (Google Apps Script for the "Astroneers Props" sheet).
  Setup, once: a standalone Apps Script project (script.google.com, New project) or Extensions > Apps Script; paste this whole file, Save,
  then Deploy > New deployment > Select type: Web app > Execute as: Me > Who has access: Anyone > Deploy.
  Copy the Web app URL (ends in /exec) and send it to Claude.

  Tab 1 (the first tab) is a readable log of every pick and bet.
  The "State" tab is created automatically and holds each player's full picks, bets and pinned stats for the site.

  The "State backup" tab holds the last 30 versions of each player's row, newest at the bottom.
  To undo a bad save: copy columns C onward of a backup row over columns B onward of that player's row in "State".

  What a post may hold: m (player), picks, bets, pins, log, cards (opened trading card packs; packs already saved are never changed or removed). Anything left out keeps what is already saved.
  Bad pins are dropped. A post with picks or bets in the wrong shape is refused and changes nothing.

  To update the live script: paste this file over the old one, Save,
  then Deploy > Manage deployments > edit (pencil) > Version: New version > Deploy, so the URL stays the same.
*/
const SHEET_ID = '1As-lxx79RBbIphYsh7zkcjubIyvxXOUqzIULp7iWNmU';
const PLAYERS = ['astroneer_moose', 'astroneer_flappy', 'astroneer_gordy', 'astroneer_gumbo'];
const CHUNK = 45000; // a sheet cell holds 50,000 characters, so long data is split across columns
const MAX_POST = 1500000; // characters in one post
const MAX_PINS = 200, BACKUPS = 30;
const POST_KEYS = ['m', 'picks', 'bets', 'pins', 'pinsT', 'log', 'cards'];
const PIN_KINDS = ['G', 'S', 'center', 'leftWing', 'rightWing', 'defenseMen', 'goalie'];

function stateSheet_() {
  const ss = SpreadsheetApp.openById(SHEET_ID);
  let sh = ss.getSheetByName('State');
  if (!sh) { sh = ss.insertSheet('State'); sh.appendRow(['Player', 'Updated', 'Data (JSON, may continue in the next columns)']); }
  return sh;
}
function json_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }

// ---- checks ----
const obj_ = x => !!x && typeof x === 'object' && !Array.isArray(x);
const key_ = k => k.length > 0 && k.length <= 80 && k !== '__proto__';
const num_ = x => typeof x === 'number' && isFinite(x);
const side_ = v => v === 'o' || v === 'u';
// { night: { id: value } }
const map_ = (x, ok) => obj_(x) && Object.keys(x).every(b => key_(b) && obj_(x[b]) && Object.keys(x[b]).every(id => key_(id) && ok(x[b][id])));
const bet_ = x => obj_(x) && side_(x.v) && num_(x.stake) && x.stake > 0 && x.stake <= 1e6 && num_(x.odds) && x.odds !== 0;
const leg_ = L => obj_(L) && typeof L.id === 'string' && key_(L.id) && side_(L.v) && num_(L.odds) && L.odds !== 0;
const par_ = x => obj_(x) && num_(x.stake) && x.stake > 0 && x.stake <= 1e6 && num_(x.odds) && x.odds !== 0 &&
  Array.isArray(x.legs) && x.legs.length > 0 && x.legs.length <= 20 && x.legs.every(leg_) && (x.i === undefined || (typeof x.i === 'string' && key_(x.i)));
const goodPicks_ = x => map_(x, side_);
function goodBets_(x) {
  return obj_(x) && (x.b === undefined || map_(x.b, bet_)) &&
    (x.par === undefined || (obj_(x.par) && Object.keys(x.par).every(b => key_(b) && Array.isArray(x.par[b]) && x.par[b].every(par_)))) &&
    (x.refills === undefined || (num_(x.refills) && x.refills >= 0)) &&
    (x.t === undefined || map_(x.t, num_)) && (x.rl === undefined || (Array.isArray(x.rl) && x.rl.every(num_)));
}
const pin_ = x => obj_(x) && PLAYERS.indexOf(x.k) >= 0 && typeof x.s === 'string' && x.s.length > 0 && x.s.length <= 60 && x.s.indexOf('|') < 0 && PIN_KINDS.indexOf(x.r) >= 0;
function cleanPins_(a) {
  const seen = {};
  return (Array.isArray(a) ? a : []).filter(x => { if (!pin_(x)) return false; const id = x.k + '|' + x.s + '|' + x.r; if (seen[id]) return false; return seen[id] = true; })
    .slice(0, MAX_PINS).map(x => ({ k: x.k, s: x.s, r: x.r }));
}
// when a row's pins were saved. 0 = don't trust it (a time in the future, or bad pins in the list), so phones add their own pins back
function pinsT_(d) {
  const a = Array.isArray(d.pins) ? d.pins : [];
  return num_(d.pinsT) && d.pinsT > 0 && d.pinsT <= Date.now() + 6e4 && cleanPins_(a).length === a.length ? d.pinsT : 0;
}
// cards: { pulls: [{ p: pack number, ids: [card ids], t: time }], show: skater card id or null, showG: goalie card id or null, deck / deckG: up to 5 skater / goalie card ids for the showcases, team: his card for the team banner, offers: trade offers he sent, acc: trade answers he gave ('from:id' or 'x:from:id') }
const cid_ = x => typeof x === 'string' && /^[A-Za-z0-9_-]{1,24}$/.test(x);
const pull_ = x => obj_(x) && num_(x.p) && x.p >= 1 && x.p <= 100000 && Array.isArray(x.ids) && x.ids.length >= 1 && x.ids.length <= 10 && x.ids.every(cid_) && num_(x.t);
function cleanCards_(c) {
  const pulls = (obj_(c) && Array.isArray(c.pulls) ? c.pulls : []).filter(pull_).map(x => ({ p: x.p, ids: x.ids.slice(), t: x.t }));
  return { pulls: pulls, show: obj_(c) && cid_(c.show) ? c.show : null, showG: obj_(c) && cid_(c.showG) ? c.showG : null, deck: obj_(c) && Array.isArray(c.deck) ? c.deck.filter(cid_).slice(0, 5) : [], deckG: obj_(c) && Array.isArray(c.deckG) ? c.deckG.filter(cid_).slice(0, 5) : [], team: obj_(c) && cid_(c.team) ? c.team : null, offers: obj_(c) && Array.isArray(c.offers) ? c.offers.filter(o => obj_(o) && typeof o.id === 'string' && o.id.length < 20 && PLAYERS.indexOf(o.to) >= 0 && cid_(o.give) && cid_(o.want)).map(o => ({ id: o.id, to: o.to, give: o.give, want: o.want, t: num_(o.t) ? o.t : 0 })).slice(-40) : [], acc: obj_(c) && Array.isArray(c.acc) ? c.acc.filter(a => typeof a === 'string' && a.length < 80).slice(-80) : [] };
}
// a pack already saved stays as it was; new pack numbers are added
function mergeCards_(old, add) {
  const o = cleanCards_(old), a = cleanCards_(add), have = {};
  o.pulls.forEach(x => { have[x.p] = true; });
  const pulls = o.pulls.concat(a.pulls.filter(x => !have[x.p])).sort((x, y) => x.p - y.p);
  return { pulls: pulls, show: add && add.show !== undefined ? a.show : o.show, showG: add && add.showG !== undefined ? a.showG : o.showG, deck: add && add.deck !== undefined ? a.deck : o.deck, deckG: add && add.deckG !== undefined ? a.deckG : o.deckG, team: add && add.team !== undefined ? a.team : o.team, offers: add && add.offers !== undefined ? a.offers : o.offers, acc: add && add.acc !== undefined ? a.acc : o.acc };
}
// a leading ' makes the sheet keep the cell as plain text, so nothing sent here can run as a formula
const text_ = s => /^[\s]*[=+\-@']/.test(s) ? "'" + s : s;
const cell_ = x => num_(x) ? x : typeof x === 'string' ? text_(x.slice(0, 200)) : '';

function doGet() {
  const rows = stateSheet_().getDataRange().getValues().slice(1), players = {};
  rows.forEach(r => {
    if (PLAYERS.indexOf(r[0]) < 0) return;
    try {
      const d = JSON.parse(r.slice(2).join(''));
      players[r[0]] = { t: r[1] instanceof Date ? r[1].getTime() : Number(r[1]) || 0, picks: obj_(d.picks) ? d.picks : {}, bets: obj_(d.bets) ? d.bets : {}, pins: cleanPins_(d.pins), pinsT: pinsT_(d), cards: cleanCards_(d.cards) };
    } catch (e) {}
  });
  return json_({ ok: true, v: 4, players: players }); // v: 2 or more tells the site this script keeps pins, 4 or more cards
}

// keep the row we are about to replace, and only the newest BACKUPS rows of that player
function backup_(old) {
  const ss = SpreadsheetApp.openById(SHEET_ID);
  let sh = ss.getSheetByName('State backup');
  if (!sh) { sh = ss.insertSheet('State backup'); sh.appendRow(['Saved', 'Player', 'Updated', 'Data (JSON, may continue in the next columns)']); }
  while (old.length > 2 && old[old.length - 1] === '') old.pop();
  sh.appendRow([new Date(), old[0], old[1]].concat(old.slice(2).map(x => text_(String(x)))));
  const who = sh.getRange(1, 2, sh.getLastRow(), 1).getValues(), mine = [];
  who.forEach((r, i) => { if (r[0] === old[0]) mine.push(i + 1); });
  mine.slice(0, Math.max(0, mine.length - BACKUPS)).reverse().forEach(n => sh.deleteRow(n));
}

function doPost(e) {
  const raw = e && e.postData && e.postData.contents;
  if (typeof raw !== 'string' || raw.length > MAX_POST) return json_({ ok: false, error: 'post too big or empty' });
  const lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    const d = JSON.parse(raw);
    if (!obj_(d) || Object.keys(d).some(k => POST_KEYS.indexOf(k) < 0)) return json_({ ok: false, error: 'unknown post' });
    if (PLAYERS.indexOf(d.m) < 0) return json_({ ok: false, error: 'unknown player' });
    if (d.picks !== undefined && !goodPicks_(d.picks)) return json_({ ok: false, error: 'bad picks' });
    if (d.bets !== undefined && !goodBets_(d.bets)) return json_({ ok: false, error: 'bad bets' });
    if (d.pins !== undefined && !Array.isArray(d.pins)) return json_({ ok: false, error: 'bad pins' });
    if (d.log !== undefined && !Array.isArray(d.log)) return json_({ ok: false, error: 'bad log' });
    if (d.cards !== undefined && (!obj_(d.cards) || !Array.isArray(d.cards.pulls) || !d.cards.pulls.every(pull_))) return json_({ ok: false, error: 'bad cards' });
    const pins = d.pins && cleanPins_(d.pins);
    if (d.pins && d.pins.length && !pins.length) return json_({ ok: false, error: 'bad pins' }); // all bad: keep the saved ones
    const sh = stateSheet_(), v = sh.getDataRange().getValues();
    let row = -1; for (let i = 1; i < v.length; i++) if (v[i][0] === d.m) row = i + 1;
    // anything the post leaves out is kept from the saved row. If the saved row can't be read, this throws and nothing is written
    const partial = true; // cards always merge with what is saved
    const was = row > 0 ? v[row - 1].slice(2).join('') : '', old = was && partial ? JSON.parse(was) : {};
    const now = Date.now(), pinsT = d.pins !== undefined ? now : pinsT_(old); // our clock, not the phone's
    const s = JSON.stringify({ picks: (d.picks !== undefined ? d.picks : old.picks) || {}, bets: (d.bets !== undefined ? d.bets : old.bets) || {},
      pins: pins || cleanPins_(old.pins), pinsT: pinsT, cards: d.cards !== undefined ? mergeCards_(old.cards, d.cards) : cleanCards_(old.cards) });
    if (s !== was && (d.picks !== undefined || d.bets !== undefined || d.pins !== undefined || d.cards !== undefined)) {
      if (row > 0) backup_(v[row - 1].slice());
      const parts = []; for (let i = 0; i < s.length; i += CHUNK) parts.push(text_(s.slice(i, i + CHUNK)));
      // "Updated" means picks and bets, so a pins-only post leaves it alone
      const when = d.picks === undefined && d.bets === undefined ? (row > 0 ? v[row - 1][1] : '') : new Date();
      if (row < 0) row = sh.getLastRow() + 1;
      // one write, padded with blanks, so there is never a moment with the old row gone and the new one missing
      const cells = [d.m, when].concat(parts); while (cells.length < sh.getLastColumn()) cells.push('');
      sh.getRange(row, 1, 1, cells.length).setValues([cells]);
    }
    const log = SpreadsheetApp.openById(SHEET_ID).getSheets()[0];
    (d.log || []).filter(obj_).slice(0, 25).forEach(L => log.appendRow([new Date()].concat([L.who, L.session, L.prop, L.pick, L.bet, L.odds, L.bal].map(cell_))));
    return json_({ ok: true, pinsT: pinsT });
  } catch (err) { return json_({ ok: false, error: String(err) }); }
  finally { lock.releaseLock(); }
}
