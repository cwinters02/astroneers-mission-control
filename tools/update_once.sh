#!/bin/bash
# One full update: pull the feed, merge, report draft, smoke test, push. Used by tools/watch.sh.
# $1 = pass number. Pass 1 always pushes (so "Last checked" moves); later passes push only when something new came in.
PASS=${1:-1}; T=${RUNNER_TEMP:-/tmp}; mkdir -p "$T/feeds"; FEED="$T/feeds/feed-$PASS.json"; SUM=${GITHUB_STEP_SUMMARY:-/dev/null}
export NODE_PATH="$PWD/node_modules"
git pull -q --rebase --autostash origin main || true
if node tools/pull_feed_ea.cjs "$FEED"; then echo "Pass $PASS: EA direct" >> "$SUM"
elif node tools/pull_feed_node.cjs "$FEED"; then echo "Pass $PASS: ChelHead (EA refused)" >> "$SUM"
elif node tools/pull_feed_eapage.cjs "$FEED" .; then echo "Pass $PASS: ea.com page (basic stats only)" >> "$SUM"
else echo "Pass $PASS: every source failed" >> "$SUM"; exit 1; fi
node tools/update.cjs "$FEED" . || exit 1
timeout 120 node tools/pull_dtw.cjs . || true
node tools/gen_report.cjs . || true
node tools/save_wrapped.cjs . || true
# a rating mismatch is saved as a note for Home, it never blocks new games
rm -f "$T/ratings.json"; RATINGS_WARN="$T/ratings.json" node tests/smoke.cjs . || { echo "Pass $PASS: smoke test failed, not pushed" >> "$SUM"; exit 1; }
node -e 'const fs=require("fs"),M=JSON.parse(fs.readFileSync("matches.json"));M.health=M.health||{base:1};let r=[];try{r=JSON.parse(fs.readFileSync(process.argv[1]))}catch(e){}if(r.length)M.health.ratings=r;else delete M.health.ratings;fs.writeFileSync("matches.json",JSON.stringify(M))' "$T/ratings.json"
FILES="data.json matches.json reports.json shotcharts.json careerlog.json wrapped.json"
if [ "$PASS" -gt 1 ]; then
  N=$(node -p 'JSON.parse(require("fs").readFileSync("matches.json")).matches.length')
  O=$(git show HEAD:matches.json | node -p 'JSON.parse(require("fs").readFileSync(0)).matches.length')
  if [ "$N" = "$O" ] && git diff --quiet -- reports.json careerlog.json shotcharts.json wrapped.json; then echo "nothing new"; exit 0; fi
fi
git config user.name "Astroneers update bot"; git config user.email "actions@users.noreply.github.com"
git add $FILES; git commit -qm "Nightly update (GitHub Actions)" || { echo "nothing changed"; exit 0; }
git pull -q --rebase origin main && git push -q origin HEAD:main || exit 1
gh api -X POST "repos/$GITHUB_REPOSITORY/pages/builds" > /dev/null || true
