/* Smoke test: every tab renders, nothing overflows a phone screen, no console errors.
   Run from the site folder:  NODE_PATH=$(npm root -g) node smoke.cjs   (needs playwright) */
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const ROOT=process.argv[2]||'.';const mime={'.html':'text/html','.json':'application/json','.png':'image/png'};
const tabs=['home','games','explore','coach','players','compare','lineups','ratings','club','trophies','hof','shame','rivals','stats','usage'];
const srv=http.createServer((q,r)=>{let p=q.url.split('?')[0];if(p==='/')p='/index.html';fs.readFile(path.join(ROOT,p),(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'content-type':mime[path.extname(p)]||'x'});r.end(d)})}).listen(0,async()=>{
 const b=await chromium.launch(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{});const pg=await b.newPage({viewport:{width:390,height:844}});const bad=[];
 pg.on('pageerror',e=>bad.push('pageerror '+e.message));await pg.route(/script\.google\.com/,r=>r.fulfill({status:200,contentType:'application/json',body:'{"ok":true,"players":{},"votes":{}}'}));/* crew-sync sheets are stubbed: the test machine may be offline */
 pg.on('console',m=>m.type()==='error'&&bad.push('console '+m.text()));
 const base='http://127.0.0.1:'+srv.address().port+'/';
 for(const t of tabs){await pg.goto(base+'#'+t);await pg.waitForTimeout(500);await pg.evaluate(()=>window.dispatchEvent(new Event('hashchange')));await pg.waitForTimeout(200);
  const r=await pg.evaluate(()=>({sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth,txt:document.querySelector('#view').innerText.length,err:!!document.querySelector('#view .empty')&&/went wrong/.test(document.querySelector('#view').innerText)}));
  if(r.sw>r.cw+1)bad.push(t+': page scrolls sideways');if(r.txt<200)bad.push(t+': looks empty');if(r.err)bad.push(t+': render error');console.log(t,r.txt,'chars')}
 /* one Overall per player: Players page, trading card, Ratings card and the latest coach report must agree */
 await pg.goto(base+'#players');await pg.waitForTimeout(500);const who=await pg.$$eval('[data-psel]',x=>x.map(b=>[b.dataset.psel,b.textContent.trim().split(' ')[0]])),ov={},add=(k,w,v)=>{k=k.replace(/[^A-Za-z]/g,'');(ov[k]=ov[k]||{})[w]=v};
 for(const [k,nm] of who){await pg.click(`[data-psel="${k}"]`);await pg.waitForTimeout(250);const r=await pg.evaluate(()=>({top:([...document.querySelectorAll('.pill')].map(x=>x.textContent.trim().match(/^Overall (\d+)$/)).find(Boolean)||[])[1],card:(document.querySelector('.tc-ov b')||{}).textContent}));add(nm,'page',r.top);if(r.card)add(nm,'card',r.card)}
 (await pg.$$eval('.stat',x=>x.map(e=>[e.querySelector('.k')?.textContent||'',e.querySelector('.v')?.textContent||'',e.closest('section')?.querySelector('h2')?.textContent||'']))).filter(x=>/Astroneers Overall/.test(x[0])).forEach((x,i)=>add(x[2].trim().split(' ')[0],'rating'+i,(x[1].match(/^\d+/)||[])[0]));
 await pg.goto(base+'#coach');await pg.waitForTimeout(600);(await pg.$$eval('.prep',x=>x.map(e=>[e.querySelector('.pname').textContent.trim(),...[...e.querySelectorAll('.rsum>b,.rovr b')].map(b=>b.textContent)]))).forEach(([nm,...v])=>v.forEach((o,i)=>add(nm,'report'+i,o)));
 for(const nm in ov){const v=[...new Set(Object.values(ov[nm]))];if(v.length!==1||!/^\d+$/.test(v[0]||''))bad.push('Overall differs for '+nm+': '+JSON.stringify(ov[nm]));else console.log('Overall',nm,v[0],'in',Object.keys(ov[nm]).length,'spots')}
 console.log(bad.length?'FAIL\n'+bad.join('\n'):'ALL TABS OK');await b.close();srv.close();process.exit(bad.length?1:0)});
