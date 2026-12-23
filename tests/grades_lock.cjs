/* Locked grades (grades.json) must not move whatever else updates: career totals, league numbers, snapshots or box scores.
   Only a new GRADE_METHOD, or a changed list of games for that night, opens a lock.
   Run from the site folder:  node tests/grades_lock.cjs   (needs playwright) */
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path'),os=require('os'),{execFileSync}=require('child_process');
const ROOT=path.resolve(process.argv[2]||'.'),rd=f=>JSON.parse(fs.readFileSync(path.join(ROOT,f)));
const srv=http.createServer((q,r)=>{let p=q.url.split('?')[0];if(p==='/')p='/index.html';fs.readFile(path.join(ROOT,p),(e,d)=>{r.writeHead(e?404:200,{'content-type':p.endsWith('.json')?'application/json':'text/html'});r.end(d)})}).listen(0,async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined,args:['--proxy-server=direct://','--host-resolver-rules=MAP script.google.com 127.0.0.1:9']});let bad=0;
 const ok=(t,c,x)=>{console.log((c?'ok    ':'FAIL  ')+t+(c||x==null?'':' :: '+x));if(!c)bad++};
 const load=async(o={},html)=>{const pg=await b.newPage();pg.on('pageerror',e=>ok('no page errors',false,e.message));await pg.route(/script\.google/,r=>r.abort());
  for(const [f,v] of Object.entries(o))await pg.route(u=>u.pathname==='/'+f,r=>v?r.fulfill({contentType:'application/json',body:JSON.stringify(v)}):r.fulfill({status:404,body:''}));
  if(html)await pg.route(u=>u.pathname==='/',r=>r.fulfill({contentType:'text/html',body:html}));
  await pg.goto('http://127.0.0.1:'+srv.address().port+'/');await pg.waitForFunction(()=>{try{return window.AST.computeGrades().length>0}catch(e){return false}},null,{timeout:30000});
  const v=JSON.parse(await pg.evaluate(()=>JSON.stringify(window.AST.gradeDump())));await pg.close();return v.nights};
 const diff=(x,y)=>Object.keys(x).filter(k=>JSON.stringify(x[k])!==JSON.stringify(y[k]));
 const L=rd('grades.json').nights,nights=Object.keys(L),now=await load(),keep=o=>Object.fromEntries(nights.map(k=>[k,o[k]]));
 ok(nights.length+' locked nights are shown exactly as saved',!diff(L,now).length,diff(L,now));
 /* everything grading leans on moves: career totals up, league numbers up, no snapshots */
 const D=rd('data.json');D.members.forEach(m=>Object.keys(m).forEach(k=>{if(/^(sk|gl)/.test(k)&&isFinite(m[k])&&m[k]!=='')m[k]=Math.round(Number(m[k])*(/sav|goals/i.test(k)?1.4:1.1)+3)}));
 const M=rd('matches.json');Object.values(M.gradingBenchmarks.roles).forEach(r=>Object.keys(r).forEach(k=>{if(typeof r[k]==='number')r[k]*=1.2}));
 const moved={'data.json':D,'matches.json':M,'shotcharts.json':null,'careerlog.json':null};
 const free=await load({...moved,'grades.json':null}),held=await load(moved);
 ok('without the lock that would move grades ('+diff(L,keep(free)).length+' nights)',diff(L,keep(free)).length>0);
 ok('with the lock nothing moves',!diff(L,held).length,diff(L,held));
 /* a game goes missing from (or turns up on) one night: only that night is graded again */
 const M2=rd('matches.json'),mid=nights.find(k=>L[k].ids.length>4),id=L[mid].ids[0];M2.matches=M2.matches.filter(m=>String(m.id)!==id);
 const one=await load({'matches.json':M2});ok('a changed game list opens only that night',diff(L,one).join()===mid,diff(L,one));
 /* new criteria: the saved grades step aside */
 const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8'),h2=html.replace(/var GRADE_METHOD='[^']+'/,"var GRADE_METHOD='test'");
 const nw=await load(moved,h2);ok('new grading criteria grade every night again',h2!==html&&JSON.stringify(nw)===JSON.stringify(free));
 /* the saver never touches a saved night, and leaves a damaged file alone */
 const t=fs.mkdtempSync(path.join(os.tmpdir(),'amc-lock-'));fs.readdirSync(ROOT).filter(f=>/\.(json|html)$/.test(f)).forEach(f=>fs.copyFileSync(path.join(ROOT,f),path.join(t,f)));
 for(const [f,v] of Object.entries(moved))v?fs.writeFileSync(path.join(t,f),JSON.stringify(v)):fs.rmSync(path.join(t,f));
 const run=()=>{try{return execFileSync('node',[path.join(ROOT,'tools/save_grades.cjs'),t],{encoding:'utf8',stdio:'pipe'})}catch(e){return 'exit '+e.status}};
 const last=nights[nights.length-1],G=rd('grades.json');delete G.nights[last];fs.writeFileSync(path.join(t,'grades.json'),JSON.stringify(G));run();
 const after=JSON.parse(fs.readFileSync(path.join(t,'grades.json'))).nights;ok('the saver adds a new night and leaves the rest alone',!!after[last]&&!diff(G.nights,after).length);
 fs.writeFileSync(path.join(t,'grades.json'),'{oops');const e=run();ok('a damaged grades file is left alone',/exit 1/.test(e)&&fs.readFileSync(path.join(t,'grades.json'),'utf8')==='{oops');
 fs.rmSync(t,{recursive:true,force:true});console.log(bad?'FAIL '+bad:'GRADES LOCK OK');await b.close();srv.close();process.exit(bad?1:0)});
