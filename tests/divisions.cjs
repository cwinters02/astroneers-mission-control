/* Division numbering self-check (site scale: Div 1 is the best; the ChelHead feed is the other way round).
   Run from the site folder:  node tests/divisions.cjs */
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const ROOT=process.argv[2]||'.';const mime={'.html':'text/html','.json':'application/json','.png':'image/png'};
const srv=http.createServer((q,r)=>{let p=q.url.split('?')[0];if(p==='/')p='/index.html';fs.readFile(path.join(ROOT,p),(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'content-type':mime[path.extname(p)]||'x'});r.end(d)})}).listen(0,async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined,args:['--proxy-server=direct://','--host-resolver-rules=MAP script.google.com 127.0.0.1:9']});const pg=await b.newPage();
 await pg.route(/script\.google\.com/,r=>r.fulfill({status:200,contentType:'application/json',body:'{"ok":true,"players":{},"votes":{}}'}));
 await pg.goto('http://127.0.0.1:'+srv.address().port+'/');await pg.waitForFunction(()=>{return !!(window.AST&&window.AST.games&&window.AST.games().length)});
 const bad=await pg.evaluate(()=>{const {gameCtx,games}=window.AST,MS=games(),bad=[],is=(name,g,ud,od)=>{const c=gameCtx(g);if(c.ud!==ud||c.od!==od)bad.push(`${name}: got us Div ${c.ud} vs Div ${c.od}, want ${ud} vs ${od}`)};
  is('feed 10 is Div 1',{dk:'2027-01-05',m:{oppContext:{ourDivision:10,oppDivision:10,goalie:'human'}}},1,1);
  is('feed 1 is Div 10',{dk:'2027-01-05',m:{oppContext:{ourDivision:1,oppDivision:1,goalie:'human'}}},10,10);
  is('stored Div 1 game, no feed context',{dk:'2027-01-05',m:{us:{division:1},opp:{division:2}}},1,2);
  is('Nov 15 pull stored on the feed scale',{dk:'2026-11-15',m:{us:{division:1},opp:{division:2}}},10,9);
  /* every real game: the stored division and the feed context must agree */
  MS.forEach(g=>{const m=g.m,c=m.oppContext,x=gameCtx(g);if(!c||c.ourDivision==null||c.oppDivision==null)return;
   if(x.ud!==11-c.ourDivision||x.od!==11-c.oppDivision)bad.push(g.id+': context not flipped');
   if(m.us.division!=null&&m.us.division>1&&m.us.division!==x.ud)bad.push(g.id+`: stored Div ${m.us.division}, context says Div ${x.ud}`);
   if(m.opp.division!=null&&m.us.division>1&&m.opp.division!==x.od)bad.push(g.id+`: opponent stored Div ${m.opp.division}, context says Div ${x.od}`)});
  return bad});
 console.log(bad.length?'FAIL\n'+bad.join('\n'):'DIVISIONS OK');await b.close();srv.close();process.exit(bad.length?1:0)});
