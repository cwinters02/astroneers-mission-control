/*
  Astroneers Props sync (Google Apps Script for the "Astroneers Props" sheet).
  Setup, once: a standalone Apps Script project (script.google.com, New project) or Extensions > Apps Script; paste this whole file, Save,
  then Deploy > New deployment > Select type: Web app > Execute as: Me > Who has access: Anyone > Deploy.
  Copy the Web app URL (ends in /exec) and send it to Claude.

  Tab 1 (the first tab) is a readable log of every pick and bet.
  The "State" tab is created automatically and holds each player's full picks and bets for the site.
*/
const SHEET_ID = '1As-lxx79RBbIphYsh7zkcjubIyvxXOUqzIULp7iWNmU';
const PLAYERS = ['astroneer_moose', 'astroneer_flappy', 'astroneer_gordy', 'astroneer_gumbo'];
const CHUNK = 45000; // a sheet cell holds 50,000 characters, so long data is split across columns

function stateSheet_() {
  const ss = SpreadsheetApp.openById(SHEET_ID);
  let sh = ss.getSheetByName('State');
  if (!sh) { sh = ss.insertSheet('State'); sh.appendRow(['Player', 'Updated', 'Data (JSON, may continue in the next columns)']); }
  return sh;
}
function json_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }

function doGet() {
  const rows = stateSheet_().getDataRange().getValues().slice(1), players = {};
  rows.forEach(r => {
    if (PLAYERS.indexOf(r[0]) < 0) return;
    try {
      const d = JSON.parse(r.slice(2).join(''));
      players[r[0]] = { t: r[1] instanceof Date ? r[1].getTime() : Number(r[1]) || 0, picks: d.picks || {}, bets: d.bets || {} };
    } catch (e) {}
  });
  return json_({ ok: true, players: players });
}

function doPost(e) {
  const lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    const d = JSON.parse(e.postData.contents);
    if (PLAYERS.indexOf(d.m) < 0) return json_({ ok: false, error: 'unknown player' });
    const s = JSON.stringify({ picks: d.picks || {}, bets: d.bets || {} }), parts = [];
    for (let i = 0; i < s.length; i += CHUNK) parts.push(s.slice(i, i + CHUNK));
    const sh = stateSheet_(), v = sh.getDataRange().getValues();
    let row = -1; for (let i = 1; i < v.length; i++) if (v[i][0] === d.m) row = i + 1;
    if (row < 0) row = sh.getLastRow() + 1;
    sh.getRange(row, 1, 1, Math.max(sh.getLastColumn(), 2 + parts.length)).clearContent();
    sh.getRange(row, 1, 1, 2 + parts.length).setValues([[d.m, new Date()].concat(parts)]);
    const log = SpreadsheetApp.openById(SHEET_ID).getSheets()[0];
    (d.log || []).slice(0, 25).forEach(L => log.appendRow([new Date(), L.who, L.session, L.prop, L.pick, L.bet, L.odds, L.bal]));
    return json_({ ok: true });
  } catch (err) { return json_({ ok: false, error: String(err) }); }
  finally { lock.releaseLock(); }
}
