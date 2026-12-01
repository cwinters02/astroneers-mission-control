// Keeps shotcharts.json: a time series of each player's career shot-location arrays (EA only gives career totals).
// Differences between snapshots estimate where a night's shots came from.
// node tools/shotcharts.cjs backfill   -> rebuild from git history of data.json
// require('./shotcharts.cjs').record(D, dir) -> append a snapshot when the arrays changed
const fs = require('fs'), path = require('path'), cp = require('child_process');
const arr = (m, p) => Array.from({length: 16}, (_, i) => Number(m[p + (i + 1)]) || 0);
const snapMembers = D => {
  const o = {};
  (D.members || []).forEach(m => {
    const n = String(m.name).replace('astroneer_', '');
    o[n] = {gp: Number(m.skgp) || 0, ggp: Number(m.glgp) || 0, sk: arr(m, 'skShotsLocationOnIce'), sg: arr(m, 'skGoalsLocationOnIce'), gl: arr(m, 'glShotsLocationOnIce')};
  });
  return o;
};
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
function record(D, dir, at) {
  const f = path.join(dir, 'shotcharts.json');
  const S = fs.existsSync(f) ? JSON.parse(fs.readFileSync(f)) : {note: 'Career shot-location arrays over time (16 zones). sk = skater shots, sg = skater goals, gl = shots faced as goalie.', snaps: []};
  const m = snapMembers(D), last = S.snaps[S.snaps.length - 1];
  if (last && same(last.m, m)) return false;
  S.snaps.push({at: at || D.fetchedAt || new Date().toISOString(), m});
  fs.writeFileSync(f, JSON.stringify(S));
  return true;
}
module.exports = {record, snapMembers};
if (require.main === module && process.argv[2] === 'backfill') {
  const dir = process.cwd(), f = path.join(dir, 'shotcharts.json');
  const hs = cp.execSync('git log --reverse --format="%H %cI" -- data.json', {cwd: dir}).toString().trim().split('\n');
  const S = {note: 'Career shot-location arrays over time (16 zones). sk = skater shots, sg = skater goals, gl = shots faced as goalie.', snaps: []};
  hs.forEach(l => {
    const [h, ci] = l.split(' ');
    let D; try { D = JSON.parse(cp.execSync(`git show ${h}:data.json`, {cwd: dir, maxBuffer: 1e8}).toString()); } catch (e) { return; }
    if (!D.members || !D.members.length) return;
    const m = snapMembers(D), last = S.snaps[S.snaps.length - 1];
    if (last && same(last.m, m)) return;
    S.snaps.push({at: D.fetchedAt || ci, m});
  });
  fs.writeFileSync(f, JSON.stringify(S));
  console.log(S.snaps.length + ' snapshots from ' + hs.length + ' commits');
  S.snaps.forEach((s, i) => { if (i) { const p = S.snaps[i - 1].m; console.log(s.at, Object.keys(s.m).map(n => n + ' +' + (s.m[n].gp - (p[n] ? p[n].gp : 0)) + 'gp/+' + (s.m[n].sk.reduce((a, b) => a + b, 0) - (p[n] ? p[n].sk.reduce((a, b) => a + b, 0) : 0)) + 'sh').join(' ')); } });
}
