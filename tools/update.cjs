// node tools/update.cjs FEED_JSON [REPO_DIR]
// Merges a pull_feed.js download into matches.json and data.json. Adds new 3v3 games, upgrades known games with
// full player lines, tags each game with opponent goalie type (human/ai) and divisions, refreshes career totals.
const fs = require('fs'), path = require('path');
const feedFile = process.argv[2], dir = process.argv[3] || process.cwd();
const F = JSON.parse(fs.readFileSync(feedFile));
const mp = path.join(dir, 'matches.json'), dp = path.join(dir, 'data.json');
const M = JSON.parse(fs.readFileSync(mp)), D = JSON.parse(fs.readFileSync(dp));
const etDate = ms => new Intl.DateTimeFormat('en-CA', {timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit'}).format(new Date(ms));
const nightOf = ts => etDate(ts * 1000 - 5 * 3600e3); // games before 5 AM ET belong to the evening before
let added = 0, upgraded = 0, kept = 0, skipped = [];
// ---- is this game already stored? ----
// A numeric ID is EA's own match ID. Two different ones are two different games, even a quick rematch with the same score.
// Without one we go by club and score: the ea.com backup page (`eapage-` IDs) only says "3 hours ago" or "1 day ago", so its time can be
// up to 13 hours off; there the players' goals, assists and saves must not disagree. Hand-saved games need a time within 2 hours, or no time and a night at most a day off.
const realId = id => /^\d+$/.test(String(id)), backup = id => /^eapage-/.test(String(id));
const LINE = ['skgoals', 'skassists', 'glsaves'];
const clash = (a, b) => (a || []).some(x => { const y = (b || []).find(q => q.name === x.name);
  return y && LINE.some(k => x[k] != null && y[k] != null && Number(x[k]) !== Number(y[k])); });
const claimed = new Set(); // stored games this feed has already matched
function stored(g, rows) {
  const same = M.matches.find(x => String(x.id) === g.id) ||
    /* same second and same score is the same game, even if it was saved earlier under another club name */
    M.matches.find(x => x.ts === g.ts && Number(x.us.score) === g.us && Number(x.opp.score) === g.th && !backup(x.id) && !backup(g.id));
  if (same) return same;
  const near = M.matches.filter(x => {
    if (claimed.has(x) || (realId(x.id) && realId(g.id))) return false;
    if (!x.opp || x.opp.name !== (g.opp || 'Unnamed club') || Number(x.us.score) !== g.us || Number(x.opp.score) !== g.th) return false;
    if (x.ts == null) return !x.sessionNight || Math.abs(Date.parse(x.sessionNight) - Date.parse(nightOf(g.ts))) <= 864e5;
    const off = Math.abs(x.ts - g.ts);
    return backup(x.id) || backup(g.id) ? off < 13 * 3600 && !clash(rows, x._stats) : off < 7200;
  });
  return near.sort((a, b) => Math.abs((a.ts || 0) - g.ts) - Math.abs((b.ts || 0) - g.ts))[0];
}
const seen = {}, fresh = {}; // per match type: games in this feed, and how many of them were new
F.games.slice().sort((a, b) => a.ts - b.ts).forEach(g => {
  if (g.rows.length > 4 || g.oppPlayers > 4) { skipped.push(g.opp + ' (not 3v3)'); return; }
  const rows = g.rows.map(r => ({...Object.fromEntries(F.keys.map((k, i) => [k, r[i]])), verifiedStats: true, partialStats: false}));
  const ctx = {goalie: g.oppGoalie ? 'human' : 'ai', goalieLeftEarly: g.oppGoalie && g.oppGoalie.toi < 300 || undefined,
    goalieShots: g.oppGoalie ? g.oppGoalie.shots : 0, goalieSaves: g.oppGoalie ? g.oppGoalie.saves : 0,
    oppDivision: g.oppDivision, ourDivision: g.usDivision, source: (F.source || 'ChelHead club-matches feed') + ', ' + F.pulledAt.slice(0, 10)};
  let m = stored(g, rows);
  seen[g.type] = (seen[g.type] || 0) + 1;
  const game = () => ({id: g.id, ts: g.ts, observedDate: etDate(g.ts * 1000), observedAt: new Date(g.ts * 1000).toISOString(),
      source: 'ChelHead club-matches feed', clubId: 69789, clubName: 'Astroneers', gameType: 206, confirmed3v3: true, uiVerified: false,
      verifiedAt: F.pulledAt, modeLabel: '3v3 lobby', type: g.type, sessionNight: nightOf(g.ts), dateNote: 'Timestamp from the ChelHead feed.',
      dnf: !!(g.usDnfWin || g.oppDnfWin), dtw: g.dtw != null ? g.dtw : null,
      us: {score: g.us, shots: g.usShots, result: g.us > g.th ? 1 : 2, division: 11 - g.usDivision},
      opp: {name: g.opp || 'Unnamed club', clubId: g.oppClubId, score: g.th, shots: g.thShots, division: 11 - g.oppDivision}});
  if (m) {
    claimed.add(m);
    // the backup page only has basic numbers and a rough time: it never writes over a game we already have
    if (backup(g.id) && String(m.id) !== g.id) { kept++; return; }
    // the real game takes the place of its backup copy: real ID, time, night and numbers
    if (backup(m.id) && realId(g.id)) { const dtw = m.dtw; Object.assign(m, game()); if (m.dtw == null && dtw != null) m.dtw = dtw; }
    upgraded++;
  } else {
    fresh[g.type] = (fresh[g.type] || 0) + 1;
    m = game(); claimed.add(m);
    M.matches.unshift(m); added++;
  }
  if (g.dtw != null) m.dtw = g.dtw;
  if (m.ts == null) m.ts = g.ts;
  if (!m.sessionNight) m.sessionNight = nightOf(g.ts);
  m._stats = rows; m.statsSource = (F.source || 'ChelHead club-matches feed') + ' (full player lines)'; m.oppContext = ctx;
  if (m.coverageNote) m.coverageNote = String(m.coverageNote).replace(/Visible basic player lines only\.\s*/, '').replace(/EA LUCK has no captured player lines\.\s*/, '');
});
// newest first, games without a timestamp keep their relative order after timestamped ones
M.matches.sort((a, b) => (b.ts || 0) - (a.ts || 0) || 0);
M.updatedAt = F.pulledAt;
// Did we miss games? The feed only holds the 5 newest games of each type. Best check: EA's own count of regular club games
// against ours. `base` is the gap that was already there on Dec 21, 2026 (1 game). Without a club report, a feed where all
// 5 games of a type were new means older ones may have dropped off before we looked.
{
  const H = M.health = M.health || {base: 1}, ea = F.club && F.club.clubStats && Number(F.club.clubStats.totalGames);
  const ours = M.matches.filter(m => m.type === 'public').length;
  if (ea) { const was = H.missing || 0; H.ea = ea; H.eaAt = F.pulledAt; /* the site says so when this check stops running */ H.ours = ours; H.missing = Math.max(0, ea - ours - H.base); delete H.maybe;
    if (H.missing > was) H.missAt = F.pulledAt; /* Home shows the note for 3 days after a new miss */ }
  else if (Object.keys(fresh).some(t => fresh[t] >= 5 && fresh[t] === seen[t])) H.maybe = F.pulledAt;
  console.log('missed-game check: EA ' + (ea || 'n/a') + ', ours ' + ours + ', missing ' + (H.missing || 0) + (H.maybe ? ', possible gap' : ''));
}
M.contextNote = 'oppContext: opponent goalie is "ai" when the opposing club had no goalie row (3 human skaters), otherwise "human". Divisions in oppContext are the raw per-game clubDivision from the feed (10 is the top division); us/opp.division are stored on the site scale (11 minus the feed value, Div 1 is the best). Games without oppContext are older than the feed window and are treated as unknown.';
fs.writeFileSync(mp, JSON.stringify(M));
if (F.club && F.club.members && F.club.members.length === 4) {
  D.fetchedAt = F.pulledAt.replace(/\.\d+Z$/, 'Z'); D.club = F.club.club; D.clubStats = F.club.clubStats; D.positionCount = F.club.positionCount; D.members = F.club.members;
  fs.writeFileSync(dp, JSON.stringify(D, null, 1));
  try { if (require('./shotcharts.cjs').record(D, dir, F.pulledAt)) console.log('shot chart snapshot saved'); } catch (e) { console.log('shot chart snapshot skipped:', e.message); }
  try { if (require('./careerlog.cjs').record(D, dir, F.pulledAt)) console.log('career log snapshot saved'); } catch (e) { console.log('career log snapshot skipped:', e.message); }
  console.log('career totals refreshed:', D.members.map(m => m.name.replace('astroneer_', '') + ' ' + m.skgp + 'GP ' + m.skpoints + 'P').join(', '));
} else console.log('career totals NOT refreshed (club report missing)');
console.log(`games: ${added} added, ${upgraded} updated, ${kept ? kept + ' backup copies ignored, ' : ''}${skipped.length} skipped ${skipped.join(', ')}; ${M.matches.length} total`);
