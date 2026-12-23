/* Grades are "as of" each game night: adding a new night must never move an earlier night's grade.
   Loads the site, captures every night grade (and every per-game star score), then reloads with the newest night's games
   taken out of matches.json and checks every earlier night is identical. Also prints how far the as-of method moved grades
   compared with the old way (all-games averages), the one-time shift from back-dating.
   Run from the site folder:  NODE_PATH=$(npm root -g) node tests/grades_asof.cjs   (needs playwright) */
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const ROOT=process.argv[2]||'.';const mime={'.html':'text/html','.json':'application/json','.png':'image/png'};
const srv=http.createServer((q,r)=>{let p=q.url.split('?')[0];if(p==='/')p='/index.html';fs.readFile(path.join(ROOT,p),(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'content-type':mime[path.extname(p)]||'x'});r.end(d)})}).listen(0,async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined,args:['--proxy-server=direct://','--host-resolver-rules=MAP script.google.com 127.0.0.1:9']});const bad=[];
 const base='http://127.0.0.1:'+srv.address().port+'/';
 const flat=G=>{const o={};G.forEach(x=>['rows','alt'].forEach(t=>Object.entries(x[t]||{}).forEach(([k,r])=>{o[x.night+'|'+t+'|'+k]=r.score;Object.entries(r.byPos||{}).forEach(([ps,v])=>o[x.night+'|'+t+'|'+k+'|'+ps]=v.score)})));return o};
 const load=async(dropIds)=>{const pg=await b.newPage();pg.on('pageerror',e=>bad.push('pageerror '+e.message));
  await pg.route(/script\.google\.com/,r=>r.fulfill({status:200,contentType:'application/json',body:'{"ok":true,"players":{},"votes":{}}'}));
  await pg.route(/\/grades\.json/,r=>r.fulfill({status:404,body:''}));/* this checks the calculation itself, so no locked grades (tests/grades_lock.cjs checks those) */
  if(dropIds){const M=JSON.parse(fs.readFileSync(path.join(ROOT,'matches.json'),'utf8'));const drop=new Set(dropIds);M.matches=M.matches.filter(m=>!drop.has(m.id));
   await pg.route(/\/matches\.json/,r=>r.fulfill({status:200,contentType:'application/json',body:JSON.stringify(M)}))}
  await pg.goto(base+'#home');await pg.waitForFunction(()=>window.AST&&window.AST.gradesAllGames&&window.AST.games&&window.AST.games().length>0&&window.AST.computeGrades().length>0,null,{timeout:30000});
  const out=await pg.evaluate(()=>{const G=window.AST.computeGrades();const last=G[G.length-1].night;
   return {G,old:window.AST.gradesAllGames(),st:window.AST.gameScoresAll(),last,ids:window.AST.nightMatchIds(last),method:window.AST.gradeMethod()}});
  await pg.close();return out};
 const A=await load(null);
 const B=await load(A.ids);
 console.log('Grade method',A.method,'· nights',A.G.length,'· newest night',A.last,'('+A.ids.length+' games) removed for the second load');
 const fa=flat(A.G),fb=flat(B.G);let same=0;
 Object.keys(fa).filter(k=>!k.startsWith(A.last+'|')).forEach(k=>{if(fa[k]===fb[k])same++;else bad.push('night grade moved: '+k+' '+fa[k]+' -> '+fb[k])});
 Object.keys(fb).forEach(k=>{if(!(k in fa))bad.push('grade appeared: '+k)});
 if(Object.keys(fb).some(k=>k.startsWith(A.last+'|')))bad.push('newest night still present after removal');
 const drop=new Set(A.ids);let st=0;Object.keys(B.st).forEach(k=>{if(drop.has(k.split('|')[0]))return;if(A.st[k]===B.st[k])st++;else bad.push('game score moved: '+k+' '+A.st[k]+' -> '+B.st[k])});
 console.log('Earlier night grades unchanged:',same,'· per-game star scores unchanged:',st);
 /* how the old way (all-games averages) drifts on the same test, for contrast */
 const oa=flat(A.old),ob=flat(B.old);const drift=Object.keys(ob).filter(k=>oa[k]!==ob[k]).length;
 console.log('For contrast, the old all-games method moves',drift,'earlier grades when that night is removed');
 /* one-time shift: as-of grades vs the old all-games grades on today's data */
 const night=k=>k.split('|').length===3,keys=Object.keys(fa).filter(night),moved=keys.filter(k=>fa[k]!==oa[k]);
 const letter=s=>s>=90?'A':s>=80?'B':s>=70?'C':s>=60?'D':'F',lt=moved.filter(k=>letter(fa[k])!==letter(oa[k]));
 const d=moved.map(k=>fa[k]-oa[k]);
 console.log(`\nOne-time shift from back-dating (night grades, ${keys.length} total): ${moved.length} moved, ${lt.length} changed letter, `+
  `up ${d.filter(x=>x>0).length} / down ${d.filter(x=>x<0).length}, mean |change| ${(d.reduce((a,x)=>a+Math.abs(x),0)/Math.max(1,d.length)).toFixed(1)}`);
 console.log('Biggest moves:');console.log('  night       role  player      old -> new');
 moved.sort((x,y)=>Math.abs(fa[y]-oa[y])-Math.abs(fa[x]-oa[x])).slice(0,10).forEach(k=>{const [n,t,p]=k.split('|');
  console.log(`  ${n}  ${t==='alt'?'alt ':'main'}  ${p.replace('astroneer_','').padEnd(10)}  ${String(oa[k]).padStart(2)} ${letter(oa[k])} -> ${String(fa[k]).padStart(2)} ${letter(fa[k])}  (${fa[k]-oa[k]>0?'+':''}${fa[k]-oa[k]})`)});
 console.log(bad.length?'FAIL\n'+bad.slice(0,30).join('\n'):'GRADES AS-OF OK');await b.close();srv.close();process.exit(bad.length?1:0)});
