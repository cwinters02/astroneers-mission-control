/*
  Astroneers Props sync (Google Apps Script for the "Astroneers Props" sheet).
  Setup, once: a standalone Apps Script project (script.google.com, New project) or Extensions > Apps Script; paste this whole file, Save,
  then Deploy > New deployment > Select type: Web app > Execute as: Me > Who has access: Anyone > Deploy.
  Copy the Web app URL (ends in /exec) and send it to Claude.

  Tab 1 (the first tab) is a readable log of every pick and bet.
  The "State" tab is created automatically and holds each player's full picks, bets and pinned stats for the site.

  Pins (Dec 2026): rows now also hold pins, and a post that leaves out picks, bets or pins keeps what is already saved.
  To update the live script: paste this file over the old one, Save,
  then Deploy > Manage deployments > edit (pencil) > Version: New version > Deploy, so the URL stays the same.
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
      players[r[0]] = { t: r[1] instanceof Date ? r[1].getTime() : Number(r[1]) || 0, picks: d.picks || {}, bets: d.bets || {}, pins: d.pins || [], pinsT: d.pinsT || 0 };
    } catch (e) {}
  });
  return json_({ ok: true, v: 2, players: players }); // v: 2 tells the site this script keeps pins
}

function doPost(e) {
  const lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    const d = JSON.parse(e.postData.contents);
    if (PLAYERS.indexOf(d.m) < 0) return json_({ ok: false, error: 'unknown player' });
    const sh = stateSheet_(), v = sh.getDataRange().getValues();
    let row = -1; for (let i = 1; i < v.length; i++) if (v[i][0] === d.m) row = i + 1;
    // anything the post leaves out is kept from the saved row. If the saved row can't be read, this throws and nothing is written
    const partial = d.picks === undefined || d.bets === undefined || d.pins === undefined;
    const old = row > 0 && partial ? JSON.parse(v[row - 1].slice(2).join('')) : {};
    const keep = k => d[k] !== undefined ? d[k] : old[k];
    const s = JSON.stringify({ picks: keep('picks') || {}, bets: keep('bets') || {}, pins: keep('pins') || [], pinsT: keep('pinsT') || 0 }), parts = [];
    for (let i = 0; i < s.length; i += CHUNK) parts.push(s.slice(i, i + CHUNK));
    // "Updated" means picks and bets, so a pins-only post leaves it alone
    const when = d.picks === undefined && d.bets === undefined ? (row > 0 ? v[row - 1][1] : '') : new Date();
    if (row < 0) row = sh.getLastRow() + 1;
    sh.getRange(row, 1, 1, Math.max(sh.getLastColumn(), 2 + parts.length)).clearContent();
    sh.getRange(row, 1, 1, 2 + parts.length).setValues([[d.m, when].concat(parts)]);
    const log = SpreadsheetApp.openById(SHEET_ID).getSheets()[0];
    (d.log || []).slice(0, 25).forEach(L => log.appendRow([new Date(), L.who, L.session, L.prop, L.pick, L.bet, L.odds, L.bal]));
    return json_({ ok: true });
  } catch (err) { return json_({ ok: false, error: String(err) }); }
  finally { lock.releaseLock(); }
}
