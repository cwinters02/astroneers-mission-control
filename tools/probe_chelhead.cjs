// One-off probe: shows every field ChelHead's club-matches feed gives for the newest match, so we can find DTW.
const H = {'user-agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36', accept: 'application/json, text/plain, */*', origin: 'https://chelhead.com', referer: 'https://chelhead.com/view-club/common-gen5/69789'};
(async () => {
  const r = await fetch('https://stats.chelhead.com/club-matches?platform=common-gen5&clubId=69789&matchType=all', {headers: H});
  console.log('club-matches HTTP', r.status);
  if (!r.ok) return console.log('blocked', (await r.text()).slice(0, 200));
  const raw = await r.json();
  const first = (raw.find(a => a && a.length) || [])[0];
  if (!first) return console.log('no matches');
  const trim = (o, d = 0) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, v && typeof v === 'object' ? (d < 2 ? trim(v, d + 1) : '[obj]') : v]));
  const top = Object.keys(first);
  console.log('TOP KEYS', top.join(','));
  console.log(JSON.stringify(trim({...first, players: undefined}), null, 1).slice(0, 6000));
  console.log('DTW-like keys anywhere:', JSON.stringify(raw).match(/"[A-Za-z_]*(dtw|deserve|DTW)[A-Za-z_]*":[^,}]*/g) ? JSON.stringify(raw).match(/"[A-Za-z_]*(dtw|deserve|DTW)[A-Za-z_]*":[^,}]*/g).slice(0, 10) : 'none');
  const id = first.matchId || first.id;
  for (const u of [`https://stats.chelhead.com/match?platform=common-gen5&matchId=${id}`, `https://stats.chelhead.com/match/${id}`, `https://stats.chelhead.com/matches/${id}?platform=common-gen5`, `https://stats.chelhead.com/club-match?platform=common-gen5&matchId=${id}`]) {
    try { const x = await fetch(u, {headers: H}); const t = await x.text(); console.log(u, x.status, /dtw|deserve/i.test(t) ? 'HAS DTW: ' + (t.match(/.{0,60}(dtw|deserve).{0,80}/i) || [''])[0] : 'no dtw', t.length); } catch (e) { console.log(u, 'ERR', e.message); }
  }
})();
