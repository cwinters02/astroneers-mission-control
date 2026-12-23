#!/usr/bin/env node
/* Club Finals log. EA only gives a club count (clubfinalsplayed) and cups won (totalCupsWon), not which games were the finals.
   When the count goes up, the newest night of games is saved as that Club Finals, so the site can credit whoever played.
   Saved in matches.json as "finals": {seen, cups, list:[{night, won}]}. season.json "finals" can add or fix nights by hand. */
const fs=require('fs'),path=require('path'),dir=process.argv[2]||'.';
const D=JSON.parse(fs.readFileSync(path.join(dir,'data.json'))),M=JSON.parse(fs.readFileSync(path.join(dir,'matches.json')));
const cs=D.clubStats||{},seen=Number(cs.clubfinalsplayed),cups=Number(cs.totalCupsWon);
if(!Number.isFinite(seen)){console.log('finals: EA gave no Club Finals count, nothing to do');process.exit(0)}
const F=M.finals=M.finals||{seen,cups:Number.isFinite(cups)?cups:0,before:seen,list:[]};
const nights=(M.matches||[]).map(m=>m.sessionNight||m.observedDate).filter(Boolean).sort(),last=nights[nights.length-1]||null;
let changed=false;
if(seen>F.seen&&last){for(let i=F.seen;i<seen;i++)F.list.push({night:last,won:false});F.seen=seen;changed=true}
if(Number.isFinite(cups)&&cups>F.cups){const L=F.list.filter(x=>!x.won);if(L.length)L[L.length-1].won=true;F.cups=cups;changed=true}
fs.writeFileSync(path.join(dir,'matches.json'),JSON.stringify(M));
console.log(changed?`finals: now ${F.seen} played, ${F.cups} cups`:`finals: no change (${F.seen} played)`);
