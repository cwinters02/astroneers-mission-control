/*
  Astroneers Blame Votes sync (Google Apps Script for the "Astroneers Blame Votes" sheet).
  Setup, once: a standalone Apps Script project (script.google.com, New project) or Extensions > Apps Script; paste this whole file, Save,
  then Deploy > New deployment > Select type: Web app > Execute as: Me > Who has access: Anyone > Deploy.
  Copy the Web app URL (ends in /exec) and send it to Claude.

  Columns: Night | Voter | Blamed | Updated. One row per voter per night; a new vote replaces the old one.
*/
const SHEET_ID = '1tisNCSwUEi0mreJ06i9k1joMu4LTsAeYiV4DfiL7Y6A';
const PLAYERS = ['astroneer_moose', 'astroneer_flappy', 'astroneer_gordy', 'astroneer_gumbo'];
function sheet_() { return SpreadsheetApp.openById(SHEET_ID).getSheets()[0]; }
function json_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }
const night_ = v => v instanceof Date ? Utilities.formatDate(v, 'America/New_York', 'yyyy-MM-dd') : String(v);

function doGet() {
  const votes = {};
  sheet_().getDataRange().getValues().slice(1).forEach(r => {
    const n = night_(r[0]);
    if (!n || PLAYERS.indexOf(r[1]) < 0 || PLAYERS.indexOf(r[2]) < 0) return;
    (votes[n] = votes[n] || {})[r[1]] = r[2];
  });
  return json_({ ok: true, votes: votes });
}

const KEYS = ['m', 'night', 'k'], MAX_POST = 500; // a vote is one short line
function doPost(e) {
  const raw = e && e.postData && e.postData.contents;
  if (typeof raw !== 'string' || raw.length > MAX_POST) return json_({ ok: false, error: 'post too big or empty' });
  const lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    const d = JSON.parse(raw), sh = sheet_();
    if (!d || typeof d !== 'object' || Array.isArray(d) || Object.keys(d).some(x => KEYS.indexOf(x) < 0)) return json_({ ok: false, error: 'unknown post' });
    // every cell below is a known player or a plain date, so no text can turn into a formula
    if (typeof d.night !== 'string' || (d.k !== undefined && typeof d.k !== 'string') || PLAYERS.indexOf(d.m) < 0 || !/^\d{4}-\d{2}-\d{2}$/.test(d.night)) return json_({ ok: false, error: 'bad vote' });
    const v = sh.getDataRange().getValues();
    let row = -1; for (let i = 1; i < v.length; i++) if (night_(v[i][0]) === d.night && v[i][1] === d.m) row = i + 1;
    if (!d.k) { if (row > 0) sh.deleteRow(row); return json_({ ok: true }); }
    if (PLAYERS.indexOf(d.k) < 0) return json_({ ok: false, error: 'bad player' });
    const vals = [[d.night, d.m, d.k, new Date()]];
    if (row < 0) sh.appendRow(vals[0]); else sh.getRange(row, 1, 1, 4).setValues(vals);
    sh.getRange(2, 1, Math.max(1, sh.getLastRow() - 1), 1).setNumberFormat('@'); // keep nights as text
    return json_({ ok: true });
  } catch (err) { return json_({ ok: false, error: String(err) }); }
  finally { lock.releaseLock(); }
}
