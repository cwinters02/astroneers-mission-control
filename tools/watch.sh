#!/bin/bash
# Update now, then keep checking every 10 minutes for as long as the boys are playing (newest game under 75 minutes old).
# Why: the feed only shows the 5 newest regular games and we can play 6 in an hour, so hourly checks can miss some.
END=$(( $(date +%s) + 5 * 3600 )); i=1; FAIL=0
while :; do
  if bash tools/update_once.sh $i; then FAIL=0; else FAIL=1; fi
  AGE=$(node -p 'const m=JSON.parse(require("fs").readFileSync("matches.json")).matches;Math.round((Date.now()/1000-Math.max(...m.map(x=>x.ts||0)))/60)')
  echo "pass $i done, newest game is $AGE minutes old"
  if [ "$AGE" -ge 75 ] && { [ $FAIL = 0 ] || [ $i -ge 3 ]; }; then break; fi
  [ "$(date +%s)" -ge $END ] && break
  sleep ${WATCH_SLEEP:-600}; i=$((i + 1))
done
exit $FAIL
