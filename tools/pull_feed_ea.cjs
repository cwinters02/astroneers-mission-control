// node tools/pull_feed_ea.cjs OUT.json
// Pulls straight from EA's club endpoints (no ChelHead). Writes the same feed file as pull_feed_node.cjs.
// Exits 1 on ANY problem (blocked, bad JSON, no 3v3 games) so the workflow can fall back to ChelHead.
// Unofficial endpoints: EA can change or block them without notice.
const fs = require('fs');
const {gamesFrom, allKeys} = require('./pull_feed_node.cjs');
const out = process.argv[2] || 'feed.json';
const ME = '69789', PLATFORM = 'common-gen5', BASE = 'https://proclubs.ea.com/api/nhl';
const MAP = {WINTRXS: 'astroneer_moose', TheCicc_WP: 'astroneer_flappy', TheHoax_WP: 'astroneer_gordy', Toastedlemur669: 'astroneer_gumbo'};
// EA's own match type names, in the order the dashboard labels them (public, cup, private).
const MATCH_TYPES = ['gameType5', 'gameType10', 'club_private'];
const H = {'user-agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36',
  'accept': 'application/json, text/plain, */*', 'accept-language': 'en-US,en;q=0.9', 'origin': 'https://www.ea.com', 'referer': 'https://www.ea.com/'};
const fail = m => { console.error('EA FAILED: ' + m); process.exit(1); };
async function get(path) {
  const r = await fetch(BASE + path, {headers: H, signal: AbortSignal.timeout(20000)});
  if (!r.ok) throw new Error(path.split('?')[0] + ' HTTP ' + r.status);
  const t = await r.text();
  try { return JSON.parse(t); } catch (e) { throw new Error(path.split('?')[0] + ' did not return JSON'); }
}
(async () => {
  const raw = [];
  for (const mt of MATCH_TYPES) {
    try {
      const arr = await get(`/clubs/matches?matchType=${mt}&platform=${PLATFORM}&clubIds=${ME}`);
      raw.push(Array.isArray(arr) ? arr : []);
    } catch (e) { console.error(e.message); raw.push([]); }
  }
  if (!raw.some(a => a.length)) fail('no matches returned from any match type');
  // 3v3 only: a 3v3 side has at most 4 player rows (3 skaters + goalie). Anything bigger is another mode.
  const is3v3 = m => m.clubs && m.clubs[ME] && Object.values((m.players && m.players[ME]) || {}).length <= 4 &&
    Object.keys(m.clubs).every(k => Object.values((m.players && m.players[k]) || {}).length <= 4);
  const rawFiltered = raw.map(a => a.filter(is3v3));
  const cols = allKeys(rawFiltered), games = gamesFrom(rawFiltered, cols);
  if (!games.length) fail('matches came back but none looked like 3v3 games');
  let club = null;
  try {
    const [st, mem, info] = await Promise.all([
      get(`/clubs/stats?platform=${PLATFORM}&clubIds=${ME}`),
      get(`/members/stats?platform=${PLATFORM}&clubId=${ME}`),
      get(`/clubs/info?platform=${PLATFORM}&clubIds=${ME}`).catch(() => null)
    ]);
    const clubStats = Array.isArray(st) ? st[0] : st && (st[ME] || Object.values(st)[0]);
    const members = (mem.members || []).filter(m => MAP[m.name]).map(m => ({...m, name: MAP[m.name]}));
    if (clubStats && members.length === 4) club = {positionCount: mem.positionCount, clubStats, club: info && (info[ME] || info) || {}, members};
    else console.error('club report incomplete (members found: ' + members.length + ')');
  } catch (e) { console.error('club report: ' + e.message); }
  fs.writeFileSync(out, JSON.stringify({pulledAt: new Date().toISOString(), source: 'EA club API', keys: ['name', ...cols], games, club}));
  console.log(`EA direct: pulled ${games.length} games, club report ${club ? club.members.length + ' members' : 'MISSING'}`);
})().catch(e => fail(e.message));
