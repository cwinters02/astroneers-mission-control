/*
  Astroneers Usage (Google Apps Script for the "Astroneers Usage" sheet).
  Counts which tabs, taps and drop-downs get used on Mission Control, so we know what to cut.
  Setup, once: script.google.com > New project, paste this whole file, Save,
  then Deploy > New deployment > Select type: Web app > Execute as: Me > Who has access: Anyone > Deploy.
  Copy the Web app URL (ends in /exec) and send it to Claude (it goes in SYNC.usage in index.html).

  Columns: Day | Who | What | Count. One row per day, person and item; counts add up.
*/
const SHEET_ID = '1DWyFNpvB84isDiJm-NC2MvY025qIxE6HQlM4ASQyGqk';
const WHO = ['astroneer_moose', 'astroneer_flappy', 'astroneer_gordy', 'astroneer_gumbo', 'anon'];
function sheet_() { return SpreadsheetApp.openById(SHEET_ID).getSheets()[0]; }
function json_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
const day_ = v => v instanceof Date ? Utilities.formatDate(v, 'America/New_York', 'yyyy-MM-dd') : String(v);

function doGet() {
  const cutoff = Utilities.formatDate(new Date(Date.now() - 30 * 864e5), 'America/New_York', 'yyyy-MM-dd'), keys = Object.create(null);
  sheet_().getDataRange().getValues().slice(1).forEach(r => {
    const d = day_(r[0]); if (!d || d < cutoff) return;
    const k = keys[r[2]] = keys[r[2]] || { n: 0, days: {}, who: {} };
    k.n += Number(r[3]) || 0; k.days[d] = 1; if (r[1] !== 'anon') k.who[r[1]] = 1;
  });
  Object.keys(keys).forEach(x => { keys[x].days = Object.keys(keys[x].days).length; keys[x].who = Object.keys(keys[x].who); });
  return json_({ ok: true, keys: keys });
}

const KEYS = ['m', 'd', 'c'], MAX_POST = 50000;
// a leading ' makes the sheet keep the cell as plain text, so nothing sent here can run as a formula
const text_ = s => /^[\s]*[=+\-@']/.test(s) ? "'" + s : s;
function doPost(e) {
  const raw = e && e.postData && e.postData.contents;
  if (typeof raw !== 'string' || raw.length > MAX_POST) return json_({ ok: false, error: 'post too big or empty' });
  const lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    const d = JSON.parse(raw), sh = sheet_(), plain = x => !!x && typeof x === 'object' && !Array.isArray(x);
    if (!plain(d) || Object.keys(d).some(x => KEYS.indexOf(x) < 0)) return json_({ ok: false, error: 'unknown post' });
    if (WHO.indexOf(d.m) < 0 || typeof d.d !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(d.d) || !plain(d.c)) return json_({ ok: false, error: 'bad data' });
    const v = sh.getDataRange().getValues(), at = Object.create(null);
    for (let i = 1; i < v.length; i++) if (day_(v[i][0]) === d.d && v[i][1] === d.m) at[v[i][2]] = i + 1;
    Object.keys(d.c).slice(0, 200).forEach(k => {
      const n = typeof d.c[k] === 'number' ? Math.min(500, Math.floor(d.c[k])) : 0, key = k.trim().slice(0, 80); if (!(n > 0) || !key) return;
      if (at[key]) { const c = sh.getRange(at[key], 4); c.setValue((Number(c.getValue()) || 0) + n); }
      else { sh.appendRow([d.d, d.m, text_(key), n]); at[key] = sh.getLastRow(); }
    });
    sh.getRange(2, 1, Math.max(1, sh.getLastRow() - 1), 1).setNumberFormat('@');
    return json_({ ok: true });
  } catch (err) { return json_({ ok: false, error: String(err) }); }
  finally { lock.releaseLock(); }
}
