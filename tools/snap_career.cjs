// node tools/snap_career.cjs [dir]
// Light, frequent job: grabs only EA's member career totals and adds a careerlog.json snapshot if anything changed.
// Run every few minutes during game hours so most snapshots are one game apart. That way stats EA keeps only as
// career totals (penalty shots, breakaways, dekes) can be tied to a single game and split by AI vs human goalie.
const path = require('path');
const {record} = require('./careerlog.cjs');
const dir = process.argv[2] || '.';
const ME = '69789', PLATFORM = 'common-gen5', BASE = 'https://proclubs.ea.com/api/nhl';
const MAP = {WINTRXS: 'astroneer_moose', TheCicc_WP: 'astroneer_flappy', TheHoax_WP: 'astroneer_gordy', Toastedlemur669: 'astroneer_gumbo'};
const H = {'user-agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36',
  'accept': 'application/json, text/plain, */*', 'accept-language': 'en-US,en;q=0.9', 'origin': 'https://www.ea.com', 'referer': 'https://www.ea.com/'};
async function fromEA() {
  const r = await fetch(`${BASE}/members/stats?platform=${PLATFORM}&clubId=${ME}`, {headers: H, signal: AbortSignal.timeout(20000)});
  if (!r.ok) throw new Error('EA members HTTP ' + r.status);
  const mem = await r.json();
  return (mem.members || []).filter(m => MAP[m.name]).map(m => ({...m, name: MAP[m.name]}));
}
// GitHub's runners are usually blocked by EA, so fall back to ChelHead's club page (same EA numbers, refreshed within minutes)
async function fromChelHead() {
  const {parseNgState, clubFrom} = require('./pull_feed_node.cjs');
  const p = await fetch('https://chelhead.com/view-club/common-gen5/' + ME, {headers: {'user-agent': H['user-agent'], accept: 'text/html'}, signal: AbortSignal.timeout(20000)});
  if (!p.ok) throw new Error('ChelHead club page HTTP ' + p.status);
  const st = parseNgState(await p.text()), club = st && clubFrom(st);
  return (club && club.members) || [];
}
(async () => {
  let members = [], src = '';
  try { members = await fromEA(); src = 'EA'; } catch (e) { console.log(e.message + ', trying ChelHead'); }
  if (members.length !== 4) { try { members = await fromChelHead(); src = 'ChelHead'; } catch (e) { console.log(e.message); } }
  if (members.length !== 4) { console.log('only ' + members.length + ' members found, skipping'); return; }
  const at = new Date().toISOString().replace(/\.\d+Z$/, 'Z');
  console.log(src + ': ' + (record({members}, path.resolve(dir), at) ? 'snapshot saved ' + at : 'no change'));
})().catch(e => console.log('skipped: ' + e.message));
