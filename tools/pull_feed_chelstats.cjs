// node tools/pull_feed_chelstats.cjs OUT.json
// Backup source #2 (after ChelHead): chelstats.app's public club-games endpoint, which passes EA's own match records through
// (same shape as ChelHead's feed: clubs + players per match), so the same parser builds the full box scores.
// No club career report here, so the missed-game check sits out on these runs.
const fs = require('fs'), {gamesFrom, allKeys} = require('./pull_feed_node.cjs');
const out = process.argv[2] || 'feed.json', ME = '69789';
const H = {'user-agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36', accept: 'application/json'};
const TYPES = ['gameType5', 'gameType10', 'club_private'];/* public, cup, private: the order gamesFrom expects */
(async () => {
  const raw = [];let ok = 0;
  for (const t of TYPES) {
    try {const r = await fetch(`https://chelstats.app/api/clubs/${ME}/games?matchType=${t}&limit=10`, {headers: H});
      if (!r.ok) { console.error(`${t}: HTTP ${r.status}`); raw.push([]); continue }
      const j = await r.json();raw.push(Array.isArray(j.games) ? j.games : []);ok++;
    } catch (e) { console.error(`${t}: ${e.message}`); raw.push([]) }
  }
  if (!ok) { console.error('FAILED chelstats: no match type answered'); process.exit(1) }
  const cols = allKeys(raw), games = gamesFrom(raw, cols);
  if (!games.length) { console.error('FAILED chelstats returned no games'); process.exit(1) }
  const withRows = games.filter(g => g.rows && g.rows.length).length;
  if (!withRows) { console.error('FAILED chelstats games have no player lines'); process.exit(1) }
  fs.writeFileSync(out, JSON.stringify({pulledAt: new Date().toISOString(), source: 'chelstats club games', keys: ['name', ...cols], games, club: null}));
  console.log(`pulled ${games.length} games from chelstats (${withRows} with player lines), ${cols.length} columns`);
})();
