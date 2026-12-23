/* Numbers check: what the pages show against values worked out here straight from matches.json.
   Run from the site folder:  NODE_PATH=$(npm root -g) node tests/numbers.cjs   (needs playwright) */
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const ROOT=process.argv[2]||'.';const mime={'.html':'text/html','.json':'application/json','.png':'image/png'};
const M=JSON.parse(fs.readFileSync(path.join(ROOT,'matches.json'),'utf8')),R=JSON.parse(fs.readFileSync(path.join(ROOT,'reports.json'),'utf8'));
const n=v=>Number.isFinite(Number(v))?Number(v):0,bad=[],ok=(name,got,want)=>{if(String(got)===String(want))console.log('ok  '+name+': '+got);else bad.push(`${name}: page says ${got}, matches.json says ${want}`)};
/* our own reading of the raw file */
const games=M.matches.filter(m=>Number(m.gameType)===206&&m.confirmed3v3!==false&&(m.clubId==null||String(m.clubId)==='69789')).map((m,idx)=>{const us=n(m.us.score),th=n(m.opp.score),base=n(m.us.result)%16384;
  return {id:m.id,idx,ts:n(m.ts),night:m.sessionNight||m.observedDate||(m.ts?new Intl.DateTimeFormat('en-CA',{timeZone:'America/New_York'}).format(new Date(m.ts*1000-4*3600e3)):''),w:us>th||(us===th&&(base===1||base===5)),ot:base===5||base===6,dnf:!!(m.dnf||n(m.us.dnfWin)||n(m.opp.dnfWin)||n(m.us.result)>=16384),
    rows:m._stats&&m._stats.length?m._stats:(m.players||[]).map(r=>Object.fromEntries(M.playerKeys.map((k,i)=>[k,r[i]])))}}).sort((a,b)=>a.night<b.night?-1:a.night>b.night?1:a.ts-b.ts||b.idx-a.idx);
const active=r=>{const t=r.toiseconds;if(t!=null&&t!==''&&n(t)>0&&n(t)<300)return false;return n(t)>=300||['skgoals','skassists','skshots','sktakeaways','skgiveaways','skbs','skhits'].some(k=>n(r[k])>0)};
const nights=[...new Set(games.map(g=>g.night).filter(k=>/^\d{4}/.test(k)))].sort(),last=nights[nights.length-1],prev=nights[nights.length-2];
const skate=(k,pos)=>games.flatMap(g=>g.rows.filter(r=>r.name===k&&r.position!=='goalie'&&r.skgoals!=null&&(!pos||r.position===pos)&&active(r)).map(r=>({g,r}))),pts=x=>n(x.r.skgoals)+n(x.r.skassists);
const srv=http.createServer((q,r)=>{let p=q.url.split('?')[0];if(p==='/')p='/index.html';fs.readFile(path.join(ROOT,p),(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'content-type':mime[path.extname(p)]||'x'});r.end(d)})}).listen(0,async()=>{
 const b=await chromium.launch({args:['--no-proxy-server','--host-resolver-rules=MAP script.google.com 127.0.0.1:9'],...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{})});
 const base='http://127.0.0.1:'+srv.address().port+'/',open=async file=>{const pg=await b.newPage({viewport:{width:390,height:844}});pg.on('pageerror',e=>bad.push('pageerror '+e.message));
  await pg.route(/script\.google\.com/,r=>r.fulfill({status:200,contentType:'application/json',body:'{"ok":true,"players":{},"votes":{}}'}));
  if(file)await pg.route(/\/matches\.json/,r=>r.fulfill({status:200,contentType:'application/json',body:JSON.stringify(file)}));
  await pg.goto(base+'#home');await pg.waitForFunction(()=>window.AST&&window.AST.games&&window.AST.games().length>0&&document.querySelector('#view').innerText.length>200,null,{timeout:30000});return pg};
 try{
 const pg=await open();
 /* 1. last night's finished-games record on Home */
 {const L=games.filter(g=>g.night===last),fin=L.filter(g=>!g.dnf),txt=await pg.$eval('#cRes .hero-meta',e=>e.innerText);
  const w=fin.filter(g=>g.w).length,otl=fin.filter(g=>!g.w&&g.ot).length,want=`${w}–${fin.length-w-otl}${otl?'–'+otl:''}`;
  if(fin.length&&fin.length<L.length)ok('finished record on Home',(txt.match(/^(\S+) in finished games$/m)||[])[1]||'missing',want);
  else ok('no finished line when nobody quit',/finished games/.test(txt),false)}
 /* 2. position totals: tiles, trading card and pins all count every game */
 await pg.evaluate(()=>{location.hash='#players'});await pg.waitForSelector('[data-psel]');
 for(const k of await pg.$$eval('[data-psel]',x=>x.map(e=>e.dataset.psel))){await pg.click(`[data-psel="${k}"]`);if(await pg.$('.rtile[data-role=S]')){await pg.click('.rtile[data-role=S]');await pg.waitForTimeout(700)}
  if(await pg.$('[data-sc=career]'))await pg.click('[data-sc=career]');
  for(const pos of await pg.$$eval('.posbar [data-pos]',x=>x.map(e=>e.dataset.pos).filter(Boolean))){await pg.click(`.posbar [data-pos="${pos}"]`);await pg.waitForTimeout(60);
   const all=skate(k,pos),fin=all.filter(x=>!x.g.dnf),t=await pg.evaluate(()=>{const o={};document.querySelectorAll('#view .stat').forEach(e=>{const l=e.querySelector('.k'),v=e.querySelector('.v');if(l&&v&&!(l.textContent in o))o[l.textContent]=v.textContent});
     const c=document.querySelector('#cCard'),s={};if(c)c.querySelectorAll('.tc-stats>div').forEach(d=>s[d.querySelector('small').textContent]=d.querySelector('b').textContent);return {o,s}});
   if(!fin.length)continue;const P=all.reduce((a,x)=>a+pts(x),0),pg_=(fin.reduce((a,x)=>a+pts(x),0)/fin.length).toFixed(2),nm=k.replace('astroneer_','')+' '+pos;
   ok(nm+' points tile',t.o.Points,P);ok(nm+' points per game tile',t.o['Points per game'],pg_);
   if(all.length>=3&&t.s.PTS!=null){ok(nm+' card points',t.s.PTS,P);ok(nm+' card games',t.s.GP,all.length);ok(nm+' card points per game',t.s['P/GP'],pg_)}}
  await pg.click('.posbar [data-pos=""]')}
 /* 13. one medal count per player, everywhere */
 {const seen={};for(const k of await pg.$$eval('[data-psel]',x=>x.map(e=>e.dataset.psel))){await pg.click(`[data-psel="${k}"]`);await pg.waitForTimeout(60);seen[k]=await pg.evaluate(()=>[document.querySelector('.mline .mlv b').textContent,((document.querySelector('.tc-foot')||{}).textContent||'').match(/(\d+) medal/)?.[1]])}
  await pg.evaluate(()=>{location.hash='#trophies'});await pg.waitForTimeout(700);
  for(const k in seen){const want=await pg.evaluate(k=>window.AST.medals(k),k);ok(k+' medals on Players',seen[k][0],want);if(seen[k][1])ok(k+' medals on the card',seen[k][1],want)}
  const club=(await pg.$$eval('#view .pill',x=>x.map(e=>(e.textContent.match(/^(\d+) levels/)||[])[1]).filter(Boolean))).sort().join(),pl=Object.values(seen).map(x=>x[0]).sort().join();if(club!==pl)bad.push(`medals: Club shows ${club}, Players shows ${pl}`);else console.log('ok  medals on Club match Players: '+club)}
 /* 14. the headline streak is the most impressive one */
 {await pg.evaluate(()=>{location.hash='#games'});await pg.waitForSelector('#cStreaks',{state:'attached'});const rows=await pg.$$eval('#cStreaks .srk',x=>x.map(e=>[e.querySelector('b').textContent.trim().split(' ').pop(),e.querySelector('.stks').textContent.trim()]));
  for(const [nm,txt] of rows){const L=skate('astroneer_'+nm.toLowerCase()).filter(x=>!x.g.dnf).reverse(),run=f=>{const i=L.findIndex(x=>!f(x));return i<0?L.length:i},p=run(x=>pts(x)>0),g=run(x=>n(x.r.skgoals)>0),hat=L.length&&n(L[0].r.skgoals)>=3;
   const c=[g>=2&&[2*g,g+'-game goal streak'],hat&&[6,'Hat trick last game'],p>=3&&[p,p+'-game point streak']].filter(Boolean).sort((a,z)=>z[0]-a[0])[0];
   if(c)ok(nm+' streak',txt.startsWith(c[1])?c[1]:txt,c[1])}}
 /* 4. three whole priorities out of every saved report */
 for(const r of R.reports){const m=String(r.summary).match(/🎯 THE NEXT (?:GAME|SKATE)\n([\s\S]+?)(?:\n\n|$)/);if(!m)continue;const T=await pg.evaluate(t=>window.AST.reportTop3(t),r.summary);
  const src=m[1].toLowerCase().replace(/\s+/g,' ');if(T.length!==3||T.some(x=>/^because/i.test(x)||!src.includes(x.toLowerCase().replace(/\.$/,'')))||(m[1].includes('because')&&!T.some(x=>/because/.test(x))))bad.push('priorities '+r.night+': '+JSON.stringify(T))}
 {const T=await pg.evaluate(()=>window.AST.reportTop3('H\n\nTHE FINKLESTEIN REPORT | X\n\nLede.\n\n🎯 THE NEXT GAME\nCut the giveaways, take a real break after game two, because we are 20–12 in the first two games of a night and 28–30 after that, finish every game we start.'));ok('priority 2 keeps its reason',T[1],'Take a real break after game two, because we are 20–12 in the first two games of a night and 28–30 after that');ok('priority 3',T[2],'Finish every game we start')}
 /* 3. a past night's Overall is not moved by later games */
 {const keys=[...new Set(games.flatMap(g=>g.rows.map(r=>r.name)))].filter(k=>/^astroneer_(moose|flappy|gordy|gumbo)$/.test(k)),get=(p,ns)=>p.evaluate(([keys,ns])=>Object.fromEntries(ns.flatMap(x=>keys.flatMap(k=>['','S','G'].map(s=>[x+' '+k+' '+s,window.AST.overall(k,s,x)])))),[keys,ns]);
  const drop=new Set(games.filter(g=>g.night===last).map(g=>g.id)),p2=await open({...M,matches:M.matches.filter(m=>!drop.has(m.id))}),old=nights.slice(0,-2),A=await get(pg,old),B=await get(p2,old),mv=Object.keys(A).filter(k=>A[k]!==B[k]);
  if(mv.length)bad.push('Overall history moved: '+mv.slice(0,5).map(k=>`${k} ${B[k]} -> ${A[k]}`).join(', '));else console.log('ok  Overall history unchanged by the newest night: '+Object.keys(A).length+' ratings');
  /* what he was rated before last night: "today" with those games left out (EA's career totals are newer, so allow 1) */
  const a=await get(pg,[prev]),z=await get(p2,[prev]);Object.keys(a).forEach(k=>{if(a[k]!=null&&Math.abs(a[k]-z[k])>1)bad.push(`Overall before last night, ${k}: ${a[k]}, without those games it was ${z[k]}`)});
  const same=await pg.evaluate(([keys,l])=>keys.every(k=>window.AST.overall(k,'',l)===window.AST.overall(k)),[keys,last]);ok('newest night is today\'s rating',same,true);await p2.close()}
 /* 8. a tie is a push after Dec 22, 2026 and never before */
 {const {G,S}=await pg.evaluate(()=>{const ns=[...new Set(window.AST.games().map(g=>g.key))].filter(k=>/^\d{4}/.test(k)).sort();return {S:ns,G:Object.fromEntries(ns.map(k=>[k,window.AST.gradeProps(k).map(p=>({k:p.k,id:p.id,role:p.role,line:p.line,act:p.act,res:p.res}))]))}});let old=0,nw=0;
  const F={pts:x=>pts(x),g:x=>n(x.r.skgoals),a:x=>n(x.r.skassists),shots:x=>n(x.r.skshots),hits:x=>n(x.r.skhits),takeaways:x=>n(x.r.sktakeaways),int:x=>n(x.r.skinterceptions),pass:x=>n(x.r.skpasses),gv:x=>n(x.r.skgiveaways)};
  const check=(k,L,late)=>L.forEach(p=>{if(p.role!=='S'||p.res==='void'||!F[p.id])return;const x=skate(p.k).filter(y=>y.g.night===k),v=x.reduce((a,y)=>a+F[p.id](y),0)/x.length,r=Math.round(v*10)/10,want=late?(Math.abs(v-p.line)<1e-9?'push':v>p.line?'hit':'miss'):r>p.line?'hit':'miss';late?nw++:old++;if(p.res!==want)bad.push(`prop ${k} ${p.k} ${p.id}: ${p.res}, want ${want} (${v} on ${p.line})`)});
  S.forEach(k=>check(k,G[k],k>'2026-12-22'));
  /* the same last night played as if it were Dec 23 or later */
  if(last<='2026-12-22'){const late='2026-12-23',mm={...M,matches:M.matches.map(m=>games.some(g=>g.id===m.id&&g.night===last)?{...m,sessionNight:late}:m)},p3=await open(mm);const L=await p3.evaluate(k=>window.AST.gradeProps(k).map(p=>({k:p.k,id:p.id,role:p.role,line:p.line,act:p.act,res:p.res})),late);games.forEach(g=>{if(g.night===last)g.night=late});check(late,L,true);await p3.close()}
  console.log(`ok  props graded: ${old} under the old rule, ${nw} under the new one`)}
 }catch(e){bad.push('check could not finish: '+e.message.split('\n')[0])}
 console.log(bad.length?'FAIL\n'+bad.join('\n'):'NUMBERS OK');await b.close();srv.close();process.exit(bad.length?1:0)});
