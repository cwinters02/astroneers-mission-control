#!/bin/bash
# One full update: pull the feed, merge, report draft, smoke test, push. Used by tools/watch.sh.
# $1 = pass number. Pass 1 always pushes (so "Last checked" moves); later passes push only when something new came in.
# If someone else pushes the data files while this runs, we start over from their copy and merge our feeds again, up to TRIES times.
# Never leave a half-finished rebase behind: conflict marks in matches.json would break every pass after it.
PASS=${1:-1}; T=${RUNNER_TEMP:-/tmp}; mkdir -p "$T/feeds"; FEED="$T/feeds/feed-$PASS.json"; SUM=${GITHUB_STEP_SUMMARY:-/dev/null}; TRIES=${TRIES:-4}
PEND="$T/feeds-to-push.txt" # feeds not pushed yet, oldest first. A failed pass leaves its feed here for the next one
[ "$PASS" = 1 ] && rm -f "$PEND"
FILES="data.json matches.json reports.json shotcharts.json careerlog.json wrapped.json grades.json"
MSG="Nightly update (GitHub Actions)"
export NODE_PATH="$PWD/node_modules"

# Same files as GitHub's main, nothing half done.
fresh() {
  git rebase --abort 2>/dev/null; git merge --abort 2>/dev/null
  git fetch -q origin +main:refs/remotes/origin/main || return 1
  # on someone's own computer: never throw away work that isn't this script's
  local others=() f; for f in $FILES; do others+=(":(exclude)$f"); done
  if [ -n "$(git status --porcelain --untracked-files=no -- . "${others[@]}")" ] || git log --format=%s origin/main..HEAD | grep -qvxF "$MSG"; then
    echo "there are other changes here that are not on main, stopping so they are not lost"; exit 1; fi
  git reset -q --hard origin/main
}
# Merge every feed we hold, then write the report and test the site.
build() {
  local f ok=0 bad=
  while read -r f; do node tools/update.cjs "$f" . && ok=1 || { echo "could not merge $f, leaving it out"; bad="$f"; break; }; done < "$PEND"
  # one broken feed must not block the next passes (the raw file is kept with the run)
  if [ -n "$bad" ]; then grep -vxF "$bad" "$PEND" > "$PEND.new"; mv "$PEND.new" "$PEND"; return 1; fi
  [ $ok = 1 ] || return 1
  timeout 120 node tools/pull_dtw.cjs . || true
  node tools/track_finals.cjs . || true
  node tools/gen_report.cjs . || true
  node tools/save_wrapped.cjs . || true
  node tools/save_grades.cjs . || true
  # a rating mismatch is saved as a note for Home, it never blocks new games
  rm -f "$T/ratings.json"; RATINGS_WARN="$T/ratings.json" node tests/smoke.cjs . || { echo "Pass $PASS: smoke test failed, not pushed" >> "$SUM"; return 1; }
  node -e 'const fs=require("fs"),M=JSON.parse(fs.readFileSync("matches.json"));M.health=M.health||{base:1};let r=[];try{r=JSON.parse(fs.readFileSync(process.argv[1]))}catch(e){}if(r.length)M.health.ratings=r;else delete M.health.ratings;fs.writeFileSync("matches.json",JSON.stringify(M))' "$T/ratings.json"
}
# Push our commit. If main moved but nobody touched the data files, put our commit on top. Otherwise fail, and the caller merges again.
send() {
  local base; base=$(git rev-parse HEAD~1)
  git push -q origin HEAD:main && return 0
  git fetch -q origin +main:refs/remotes/origin/main || return 1
  git diff --quiet "$base" origin/main -- $FILES || return 1
  git rebase -q origin/main || { git rebase --abort; return 1; }
  git push -q origin HEAD:main
}

fresh || echo "could not reach GitHub, trying again after the pull"
if node tools/pull_feed_ea.cjs "$FEED"; then echo "Pass $PASS: EA direct" >> "$SUM"
elif node tools/pull_feed_node.cjs "$FEED"; then echo "Pass $PASS: ChelHead (EA refused)" >> "$SUM"
elif node tools/pull_feed_chelstats.cjs "$FEED"; then echo "Pass $PASS: chelstats (ChelHead down)" >> "$SUM"
elif node tools/pull_feed_eapage.cjs "$FEED" .; then echo "Pass $PASS: ea.com page (basic stats only)" >> "$SUM"
else echo "Pass $PASS: every source failed" >> "$SUM"; exit 1; fi
if node -e 'if(!Array.isArray(JSON.parse(require("fs").readFileSync(process.argv[1])).games))process.exit(1)' "$FEED"; then echo "$FEED" >> "$PEND"
else echo "Pass $PASS: the feed file is not readable" >> "$SUM"; exit 1; fi

git config user.name "Astroneers update bot"; git config user.email "actions@users.noreply.github.com"
for try in $(seq 1 "$TRIES"); do
  [ "$try" -gt 1 ] && { echo "main changed while we were working, merging again (try $try of $TRIES)"; sleep "${RETRY_SLEEP:-5}"; }
  fresh || continue
  build || exit 1
  if [ "$PASS" -gt 1 ]; then
    N=$(node -p 'JSON.parse(require("fs").readFileSync("matches.json")).matches.length')
    O=$(git show HEAD:matches.json | node -p 'JSON.parse(require("fs").readFileSync(0)).matches.length')
    if [ "$N" = "$O" ] && git diff --quiet -- reports.json careerlog.json shotcharts.json wrapped.json grades.json; then echo "nothing new"; rm -f "$PEND"; exit 0; fi
  fi
  git add $FILES; git commit -qm "$MSG" || { echo "nothing changed"; rm -f "$PEND"; exit 0; }
  if send; then
    rm -f "$PEND"
    gh api -X POST "repos/$GITHUB_REPOSITORY/pages/builds" > /dev/null || true
    exit 0
  fi
done
echo "Pass $PASS: main kept changing, gave up after $TRIES tries. The next pass picks this feed up" >> "$SUM"
fresh
exit 1
