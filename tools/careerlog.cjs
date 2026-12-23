// Keeps careerlog.json: each player's EA career totals over time.
// EA's per-game box score leaves out some stats (breakaways, penalty shots, dekes, screens...).
// The change between two snapshots is what each player did in the games played in between,
// so the site can show those stats for recent games instead of career only.
// node tools/careerlog.cjs backfill   -> rebuild from git history of data.json
// require('./careerlog.cjs').record(D, dir, at) -> append a snapshot when anyone's totals changed
const fs = require('fs'), path = require('path'), cp = require('child_process');
const NOTE = 'EA career totals per player over time. Differences between snapshots = stats from the games played in between.';
const snapMembers = D => {
  const o = {};
  (D.members || []).forEach(m => {
    const r = {};
    Object.keys(m).forEach(k => {
      if (!/^(sk|gl)/.test(k) || /Location/.test(k) || /pct$|percent|gaa$/i.test(k)) return;
      const v = Number(m[k]);
      if (Number.isFinite(v) && v !== 0) r[k] = v;
    });
    o[String(m.name).replace('astroneer_', '')] = r;
  });
  return o;
};
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
// ignore a snapshot that goes backwards (a bad or stale pull), it would make negative differences
const backwards = (last, m) => Object.keys(m).some(n => last[n] && (m[n].skgp || 0) < (last[n].skgp || 0));
function record(D, dir, at) {
  const f = path.join(dir, 'careerlog.json');
  const S = fs.existsSync(f) ? JSON.parse(fs.readFileSync(f)) : {note: NOTE, snaps: []};
  const m = snapMembers(D), last = S.snaps[S.snaps.length - 1];
  if (!Object.keys(m).length || (last && same(last.m, m))) return false;
  if (last && backwards(last.m, m)) { console.log('career log: totals went backwards, snapshot ignored'); return false; }
  S.snaps.push({at: at || D.fetchedAt || new Date().toISOString(), m});
  fs.writeFileSync(f, JSON.stringify(S));
  return true;
}
module.exports = {record, snapMembers};
if (require.main === module && process.argv[2] === 'backfill') {
  const dir = process.cwd(), f = path.join(dir, 'careerlog.json');
  const hs = cp.execSync('git log --reverse --format="%H %cI" -- data.json', {cwd: dir}).toString().trim().split('\n');
  const S = {note: NOTE, snaps: []};
  hs.forEach(l => {
    const [h, ci] = l.split(' ');
    let D; try { D = JSON.parse(cp.execSync(`git show ${h}:data.json`, {cwd: dir, maxBuffer: 1e8}).toString()); } catch (e) { return; }
    if (!D.members || D.members.length !== 4) return;
    const m = snapMembers(D), last = S.snaps[S.snaps.length - 1];
    if (last && same(last.m, m)) return;
    if (last && backwards(last.m, m)) return;
    S.snaps.push({at: D.fetchedAt || ci, m});
  });
  fs.writeFileSync(f, JSON.stringify(S));
  console.log(S.snaps.length + ' snapshots from ' + hs.length + ' commits, ' + (fs.statSync(f).size / 1024).toFixed(0) + ' KB');
}
