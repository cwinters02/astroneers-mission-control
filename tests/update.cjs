/* Checks tools/update.cjs and tools/careerlog.cjs on small made-up data (no browser, no internet).
   Run from the site folder:  node tests/update.cjs [folder whose tools/ to test] */
const fs=require('fs'),os=require('os'),path=require('path'),cp=require('child_process');
const ROOT=path.resolve(process.argv[2]||'.'),bad=[];let n=0;
const ok=(name,v,got)=>{n++;console.log((v?'ok    ':'FAIL  ')+name+(v?'':'  got '+JSON.stringify(got)));if(!v)bad.push(name)};
const T0=1797600000,H=3600;/* Dec 18, 2026, 8:20 AM Eastern */
const line=(name,g,a)=>[name,'center',g,a,null];
const game=(id,ts,o)=>Object.assign({id,ts,type:'public',opp:'Rivals',oppClubId:5,us:4,th:2,usShots:20,thShots:10,usDivision:5,oppDivision:5,usDnfWin:0,oppDnfWin:0,dtw:null,oppGoalie:null,oppPlayers:3,
  rows:[line('astroneer_moose',3,1),line('astroneer_flappy',1,2)]},o||{});
const run=(feeds,matches)=>{const d=fs.mkdtempSync(path.join(os.tmpdir(),'amc-upd-'));fs.writeFileSync(d+'/matches.json',JSON.stringify({matches:matches||[]}));fs.writeFileSync(d+'/data.json',JSON.stringify({members:[]}));
  feeds.forEach((games,i)=>{fs.writeFileSync(d+'/f.json',JSON.stringify({pulledAt:'2026-12-19T0'+i+':00:00.000Z',keys:['name','position','skgoals','skassists','glsaves'],games,club:null}));cp.execFileSync('node',[ROOT+'/tools/update.cjs',d+'/f.json',d])});
  return JSON.parse(fs.readFileSync(d+'/matches.json')).matches};
const ids=M=>M.map(m=>m.id).sort();
{const M=run([[game('1001',T0)],[game('1001',T0),game('1002',T0+30*60)]]);ok('a rematch with the same score 30 minutes later is a second game',ids(M).join()==='1001,1002',ids(M))}
{const M=run([[game('1001',T0)],[game('1001',T0)]]);ok('the same game twice is stored once',M.length===1,ids(M))}
{const M=run([[game('1001',T0)]],[{id:'seen-by-hand',ts:T0+600,sessionNight:'2026-12-18',us:{score:4},opp:{name:'Rivals',score:2},type:'public'}]);ok('a hand-saved game without an ID still matches its real game',M.length===1&&M[0]._stats.length===2,ids(M))}
{const M=run([[game('1001',T0)]],[{id:'seen-by-hand',ts:null,sessionNight:'2026-11-20',us:{score:4},opp:{name:'Rivals',score:2},type:'public'}]);ok('a hand-saved game from a month ago is not this one',M.length===2,ids(M))}
const eap=(ts,o)=>game('eapage-'+ts+'-Rivals',ts,o);
{const M=run([[eap(T0-10*H,{rows:[line('astroneer_moose',3,1)]})],[game('1001',T0,{dtw:61})]]);const m=M[0];
 ok('a real game replaces its backup copy from another night',M.length===1&&m.id==='1001'&&m.ts===T0&&m.sessionNight==='2026-12-18'&&m._stats.length===2&&m.dtw===61,M.map(x=>[x.id,x.sessionNight]))}
{const M=run([[eap(T0-10*H,{rows:[line('astroneer_moose',0,4)]})],[game('1001',T0)]]);ok('a backup copy with other player lines is another game',M.length===2,ids(M))}
{const M=run([[game('1001',T0)],[eap(T0+9*H,{rows:[line('astroneer_moose',3,1)]})]]);ok('a backup copy never writes over the real game',M.length===1&&M[0].id==='1001'&&M[0]._stats.length===2,M.map(x=>[x.id,x._stats.length]))}
{const M=run([[eap(T0+5*H)],[game('1001',T0),game('1002',T0+4*H)]]);ok('two real games and one backup copy make two games',ids(M).join()==='1001,1002',ids(M))}
/* career log */
{const d=fs.mkdtempSync(path.join(os.tmpdir(),'amc-log-')),{record}=require(ROOT+'/tools/careerlog.cjs');const D=(a,b)=>({members:[{name:'astroneer_moose',skgp:a,skgoals:a},{name:'astroneer_gumbo',skgp:b,skgoals:b}]});
 const rd=()=>JSON.parse(fs.readFileSync(d+'/careerlog.json')).snaps.length;
 record(D(10,10),d,'a');record(D(11,11),d,'b');const r=record(D(10,11),d,'c');ok('a career snapshot cannot go backwards',r===false&&rd()===2,rd());
 const r2=record(D(12,11),d,'d');ok('the next good one is still saved',r2===true&&rd()===3,rd())}
console.log(bad.length?`FAIL ${bad.length} of ${n}`:'UPDATE OK '+n);process.exit(bad.length?1:0);
