# Updating the Astroneers dashboard

The site is static. It shows whatever is in `data.json`, `matches.json` and `reports.json`.

After a night of games:
1. Get the new ChelHead export (or paste the box scores and the coach report) into a Claude chat.
2. Ask Claude to update the dashboard. It edits the three JSON files, runs `smoke.cjs`, and pushes to `main`.
3. GitHub Pages republishes in a minute or two. The "Updated" time at the top of the site shows the data date.

Night grades are calculated in the browser from the box scores in `matches.json` (grading method v4,
see `GRADING_METHOD.md` in the handoff). Nothing else needs editing when new games are added.

Smoke test (needs Playwright): `NODE_PATH=$(npm root -g) node tests/smoke.cjs .`

Other tests:
- `node tests/update.cjs`: merging games and career snapshots.
- `bash tests/update_push.sh`: someone else pushing while an update runs (throwaway repos only).
- `NODE_PATH=$(npm root -g) node tests/sync.cjs`: pins, picks, bets, loading and the health note, with the Apps Script files on a pretend sheet.

Any test or tool that opens the site must launch Chromium with `--proxy-server=direct://` and `--host-resolver-rules=MAP script.google.com 127.0.0.1:9`. Stubbing with `page.route` alone lets posts sent as a page closes reach the live crew sheets.

## Tools (in `tools/`)
- `pull_feed.js`: run in the browser on the ChelHead club page. Saves `astroneers_feed_YYYYMMDDHHMM.json` with the newest games (full player lines, opponent goalie type, divisions) and the club's career totals. Gamertags are mapped to the dashboard's player keys before anything is saved.
- `update.cjs`: `node tools/update.cjs astroneers_feed_YYYYMMDDHHMM.json .` merges that file into `matches.json` and `data.json`.
- A game's "night" is the Eastern date of the evening it started (games before 5 AM Eastern count for the evening before).
- `gen_report.cjs`: `NODE_PATH=$(npm root -g) node tools/gen_report.cjs .` writes an auto draft coach report for a finished night (newest game over 60 minutes old) that has no report yet. Hand-written reports are never replaced.
- Chrome blocks a second automatic download from the same tab, so open a fresh tab on the ChelHead club page for each pull.

## Nightly auto-update
A scheduled task runs the pull, merge, report and smoke test, then pushes to `main`. It needs the owner's Mac awake with Chrome and the Claude extension signed in. ChelHead's overall ratings, insights and archetypes are not refreshed by this routine.

## Automatic updates (GitHub Actions)
`.github/workflows/update.yml` runs `tools/watch.sh`: one full update (`tools/update_once.sh`), then another every 10 minutes while the newest game is under 75 minutes old. The feed only shows the **5 newest games of each type** and we can play 6 in an hour, so hourly checks are not enough.
- **Starts:** twice an hour from about 7 PM to 3 AM Eastern, plus late morning and midday. GitHub skips many scheduled runs, so `career-snap.yml` starts it too when the last update is 40+ minutes old, and a Claude scheduled task does the same. Start it by hand from the Actions tab, or push any change to `.github/nudge`.
- **Missed games:** `update.cjs` compares EA's own count of regular club games (`clubStats.totalGames`) with ours and stores the result in `matches.json` > `health`. `base: 1` is the gap that already existed on Dec 21, 2026. Home shows a note for 3 days (`healthNote`). The count comes from the ChelHead club page, which has refused GitHub since Dec 20, so the check isn't running and career totals are from that day (`data.json` > `fetchedAt`). Home doesn't say so: the owner took that note off.
- **Career totals** come from the ChelHead club page (or EA direct), games from the ChelHead feed. The club page has refused GitHub with HTTP 403 since Dec 20, 2026. Home says so when totals are over 48 hours old, or when the missed-game check hasn't run for 48 hours (`health.eaAt`). To refresh totals by hand, run `pull_feed.js` in a browser on the club page, then `update.cjs`.
- **Same game or a rematch?** Two different EA match IDs are always two games. Club and score only decide when one side has no real ID. A real game replaces its `eapage-` backup copy.
- **Someone pushes mid-run:** `update_once.sh` starts over from GitHub's copy, merges the pulled feeds again and retries up to 4 times. Feeds that still didn't get out go with the next pass. On your own computer it stops if there is other unsaved or unpushed work.
- **Career log:** a snapshot with fewer games played than the last one is ignored.
- **Quiet updater:** Home shows a note after 20 hours without an update, or 3 hours late at night.
- **Raw feeds** are kept 30 days as a run artifact, so a bad merge can be redone.
- **Ratings that don't match** never block an update (`RATINGS_WARN`); they show as a note on Home. Run without that variable, the smoke test still fails on them.
- EA's server answers GitHub with HTTP 403, so ChelHead is the working source. The ea.com page is the last resort (basic stats).

## Grades, locked
`tools/save_grades.cjs` runs with every update. From 10 AM Eastern the next day it saves that night's grades and game stars to `grades.json`, and the site shows the saved copy from then on. A saved night never changes, with two exceptions: `GRADE_METHOD` in `index.html` changes (only when the owner changes the grading criteria; the next update grades and saves every night again), or a missing game turns up for that night (that night only). Don't edit `grades.json` by hand, and never change grading formulas without the owner asking and a new `GRADE_METHOD`.

## Wrapped, saved for good
`tools/save_wrapped.cjs` runs with every update. From 10 AM Eastern on Jan 1 it saves every deck to `wrapped.json` as it looked, once per year, and never overwrites a saved year. Club > Wrapped (`#wraps`) lists all years. For a new year, change `WRAP` in `index.html` (and give `wrapGames` a start date) in December.

## Data source order (EA direct, ChelHead backup)
The workflow tries `tools/pull_feed_ea.cjs` first (EA's own club endpoints), then `tools/pull_feed_node.cjs` (ChelHead), then `tools/pull_feed_chelstats.cjs` (chelstats.app's public club-games endpoint: the same EA match records, checked cell for cell against ChelHead on Dec 23, 2026), then the ea.com page (basic stats only). Rink Rivals and ChelDB sit behind a Cloudflare check and Rink Rivals' API needs a key, so they can't be used from GitHub. The run summary says which one was used. EA's endpoints are unofficial, so they can break or block GitHub's servers without notice; the backup keeps the site updating when that happens. The EA puller keeps only games where each side has 4 or fewer players, so 6v6 games are not mixed in.

## DTW (Deserve to Win)
ChelHead calculates DTW from shots, possession, passing, faceoffs, takeaways/giveaways, defensive plays and discipline, and does not publish the formula. The dashboard shows ChelHead's number on a game when `matches.json` has it (`dtw`). The pullers store it automatically if the feed carries a DTW field; otherwise it has to be copied from ChelHead's match list. We do not estimate it ourselves, because we lack the opponent's side of those stats.

## Shot chart history
EA only exposes shot locations as career totals. `shotcharts.json` snapshots those arrays on every refresh (`tools/shotcharts.cjs`; `node tools/shotcharts.cjs backfill` rebuilds it from git history). The change between snapshots estimates where a night's shots came from; the coach only uses it when the change lines up with the tracked shot count.

## Win recipe, Wrapped and "Whose phone is this?"
- **Win recipe** (`RECIPE` in `index.html`): all three skaters score, 3 or fewer goals against, 30+ completed passes. Finished games only; records recount themselves after every update.
- **Wrapped** (`WRAP` in `index.html`): builds itself from tracked games up to `WRAP.end` (Dec 31, 2026). The Home card hides on `WRAP.homeUntil`; the button on each player page stays. Tap-through stories (cover, first game, season bars, guess, card pack, puck status, better half, receipt, crew ranks, Coach) plus a crew quiz; all the copy is in the `WSTATUS`, `WPRAISE` and `WKNOCK` lists. Direct links: `#wrapped-quiz`, `#wrapped-moose`, `#wrapped-flappy`, `#wrapped-gordy`, `#wrapped-gumbo`, `#wrapped-club`.
- **Whose phone is this?** shows at the top of Home until someone picks a name. "Just looking" shrinks it to one line for a week, with a button to bring the question back.
- **Self-update:** `checkUpdate` compares the page's Last-Modified date with GitHub's and reloads once when there is a newer version, so Home Screen apps don't sit on an old copy.

## Numbers rules (Dec 21 cleanup)
- One Nov 16 game (9-3, bowl snappers) was stored twice; the copy is gone and `tools/update.cjs` now treats the same second plus the same score as the same game.
- Division seasons take their division from `gameCtx`, so the Nov 15-16 games count in Div 10. Ties share an award (`awWin`).
- Quit games show the final score, or our goalie's own line for 3-0 forfeits. Never guess a score from plus-minus.
- ChelHead insight and trend cards are off the site because the snapshot went stale (Nov 17).
- **Quit buckets** (`quitInfo`): they quit (we were up 3+, or up 2 with double the shots), we quit (down 3+), everything else is a lost connection. It's a read of the score and shots; EA gives no reason.
- **Votes:** "Who carried us?" saves to the same blame sheet with 3 in front of the year (3026-12-18 = carried vote for 2026-12-18). Counts hide until you vote, or two days after the night. Nobody can vote for himself on this one (`selfCarry`).
- **What changed** (`nightNews`) on Home: Overall moves, up to two new personal bests (10+ earlier games), rematches.
- **More win ingredients** (`RECIPE_MORE`): shown behind a tap, sorted by how much each one swings our record. The main three (`RECIPE`) stay fixed so the 2-of-3 record stays comparable.
- **Overalls**: every rating comes from `ovrOf(key,sel,night)` (`ovrNow(key,sel)` for today). `sel` is a position, `S` (all skating), `G` (net) or empty (everything, games-weighted). Never compute a rating anywhere else. `syncRep` rewrites the Overall lines in saved reports on load. The smoke test switches positions and fails if two spots disagree.
- **Goalie difficulty** (`goalieSignal`): the expected save % is built per game from breakaways, penalty shots and all other shots (`gkBar`), then shifted by opponent division (`GK_OPP`, half the skater amount; goals against uses the full amount). `goalieBench().loc` adds shot location to the Overall only. `GK_WIN` is the weight on the record (.05, same as skaters). The bar pools human opposing goalies and ours: never count AI goalies, who stop about 78% against 68% for people.
- **Goalie scale** (`GK_FULL`): full marks at +10 save % points for the Overall (from ChelHead's 3v3 goalie rankings), +12 for a night grade.
- **Skater defense rules** (Dec 21): the weaker of hits and takeaways hands 40% of its weight to the stronger one, and bad puck care is no longer capped at half. Checked against ChelHead's ratings; Gumbo on defense was the outlier.
- **Road to 90** (`roadTo`, `roadCard`): reruns the real rating formula (`overallCalc` with `mod`) with one stat 25% better (percentages 5 points better, saves +0.5 a game) in every game at that position. `focus` is the best gain among stats where he's below average. New rating rules flow through on their own.
- **Weekly club report** (`weekReport`, `weekCard`, `shareWeek`): covers the last finished Monday to Sunday week, shows on Home from Monday, hides once it's two weeks old. The goal comes from the win-recipe lists (`crewGoal`) and counts finished games only. The weak link comes from the nightly votes, so it's missing when nobody voted.

## Club Finals
EA only reports how many Club Finals we've played (`clubfinalsplayed`) and cups won, not which games. `tools/track_finals.cjs` runs with every update: when the count goes up, the newest night of games is saved as that Club Finals in `matches.json` → `finals`. The site credits whoever played that night (Hall of Fame marks: 3+ Club Finals, won a cup). To add or fix one by hand, put it in `season.json`: `"finals": [{"night": "2026-12-20", "won": false}]`. The 1 Club Finals played before tracking started has no night yet.
