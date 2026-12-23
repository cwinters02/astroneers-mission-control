#!/bin/bash
# Checks tools/update_once.sh and tools/watch.sh when someone pushes the data files while an update runs.
# Everything happens in throwaway git repos in a new temp folder, with stand-in pull and smoke scripts. The scripts reset and push,
# so guard() makes sure we are inside that folder and "GitHub" is a folder there before each run.
# bash tests/update_push.sh [folder whose tools/ to test]
SRC=$(cd "${1:-.}" && pwd) || exit 1; TOP=$(mktemp -d) || exit 1; BAD=0; N=0
ok() { if [ "$2" = "$3" ]; then echo "ok    $1"; else echo "FAIL  $1 (want $2, got $3)"; BAD=1; fi; }
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t GIT_CONFIG_GLOBAL=/dev/null GIT_CEILING_DIRECTORIES="$TOP" RETRY_SLEEP=0 WATCH_SLEEP=0
unset GITHUB_STEP_SUMMARY GH_TOKEN GITHUB_TOKEN GIT_DIR GIT_WORK_TREE
guard() { [ "$(git rev-parse --show-toplevel)" = "$W/me" ] && [ "$(git remote get-url origin)" = "$W/remote.git" ] || { echo "not in the test repo, stopping"; exit 2; }; }
setup() { # $1 = how many times someone else pushes matches.json during our run
  N=$((N + 1)); W="$TOP/$N"; mkdir -p "$W/bin" "$W/tmp"; printf '#!/bin/sh\nexit 0\n' > "$W/bin/gh"; chmod +x "$W/bin/gh"; echo "$1" > "$W/left"
  git init -q --bare -b main "$W/remote.git" && git clone -q "$W/remote.git" "$W/me" 2>/dev/null && cd "$W/me" || exit 2
  guard; git checkout -q -B main
  mkdir -p tools tests; cp "$SRC"/tools/{update_once.sh,watch.sh,update.cjs,careerlog.cjs,shotcharts.cjs} tools/
  echo 'process.exit(1)' > tools/pull_feed_ea.cjs; cp tools/pull_feed_ea.cjs tools/pull_feed_eapage.cjs
  for f in pull_dtw gen_report save_wrapped save_grades; do echo '' > tools/$f.cjs; done
  # the stand-in feed has one new game per pass
  cat > tools/pull_feed_node.cjs <<'JS'
const fs=require('fs'),p=(process.argv[2].match(/feed-(\d+)/)||[])[1];
fs.writeFileSync(process.argv[2],JSON.stringify({pulledAt:new Date().toISOString(),keys:['name','position'],club:null,games:[{id:'90'+p,ts:1797600000+Number(p)*1000,type:'public',opp:'Feed '+p,us:3,th:1,usDivision:5,oppDivision:5,rows:[['astroneer_moose','center']],oppPlayers:3}]}));
JS
  # while "testing", someone else pushes a game of their own
  cat > tests/smoke.cjs <<JS
const fs=require('fs'),cp=require('child_process');let n=Number(fs.readFileSync('$W/left'));if(n>0){fs.writeFileSync('$W/left',String(n-1));
const o='$W/other-'+n+'-'+Date.now(),f=o+'/matches.json';cp.execSync('git clone -q $W/remote.git '+o);const M=JSON.parse(fs.readFileSync(f));
M.matches.unshift({id:'70'+n,ts:1797500000+n,type:'public',us:{score:1},opp:{name:'Other '+n,score:0}});fs.writeFileSync(f,JSON.stringify(M));
cp.execSync('git commit -qam other && git push -q origin HEAD:main',{cwd:o})}
JS
  echo '{"matches":[{"id":"1","ts":1797400000,"type":"public","us":{"score":2},"opp":{"name":"Old","score":1}}]}' > matches.json; echo '{"members":[]}' > data.json
  for f in reports shotcharts careerlog wrapped grades; do echo '{}' > $f.json; done
  git add -A; git commit -qm start; git push -q origin HEAD:main
}
ids() { git --git-dir="$W/remote.git" show main:matches.json | node -p 'JSON.parse(require("fs").readFileSync(0)).matches.map(m=>m.id).sort().join()' 2>&1 | tail -1; }
marks() { grep -c '<<<<<<<\|>>>>>>>' matches.json; }
once() { guard; PATH="$W/bin:$PATH" RUNNER_TEMP="$W/tmp" timeout 60 bash tools/update_once.sh "$1" > "$W/log" 2>&1; }
watch() { guard; PATH="$W/bin:$PATH" RUNNER_TEMP="$W/tmp" timeout 20 bash tools/watch.sh > "$W/log" 2>&1; }

setup 0; once 1; ok "a quiet run pushes" 0 $?; ok "  the new game is on main" 1,901 "$(ids)"
setup 1; once 1; ok "one push while we work: still ends well" 0 $?; ok "  both games are on main" 1,701,901 "$(ids)"; ok "  no conflict marks left" 0 "$(marks)"
setup 99; TRIES=3 once 1; ok "endless pushes: gives up" 1 $?; ok "  no conflict marks left" 0 "$(marks)"
echo 0 > "$W/left"; once 2; ok "  the next pass works" 0 $?; ok "  and brings the first pass's game too" yes "$(ids | grep -q '901.*902' && echo yes || ids)"
setup 1; watch; ok "watch.sh ends by itself" 0 $?
setup 0; echo '<<<<<<< broken' > matches.json; echo 'exit 1' > tools/update_once.sh; watch; ok "watch.sh stops when matches.json can't be read" 1 $?
setup 0; echo '// my work' >> tools/update.cjs; once 1; ok "someone's own unsaved work is never thrown away" 1 "$(grep -c 'my work' tools/update.cjs)"
[ $BAD = 0 ] && echo "PUSH OK"; echo "(test repos left in $TOP)"; exit $BAD
