/* The live crew sheets must never be touched: requests are stubbed, and the launch args send whatever slips past the stub (posts sent as
   a page closes) to a dead port. --proxy-server=direct:// matters: a proxy would look the address up itself, and --no-proxy-server is not always obeyed.
   Smoke test: every tab renders, nothing overflows a phone screen, no console errors.
   Run from the site folder:  NODE_PATH=$(npm root -g) node smoke.cjs   (needs playwright) */
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const ROOT=process.argv[2]||'.';const mime={'.html':'text/html','.json':'application/json','.png':'image/png'};
const tabs=['home','games','explore','coach','players','compare','lineups','ratings','club','trophies','hof','shame','rivals','wraps','stats','usage'];
const srv=http.createServer((q,r)=>{let p=q.url.split('?')[0];if(p==='/')p='/index.html';fs.readFile(path.join(ROOT,p),(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'content-type':mime[path.extname(p)]||'x'});r.end(d)})}).listen(0,async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined,args:['--proxy-server=direct://','--host-resolver-rules=MAP script.google.com 127.0.0.1:9']});const pg=await b.newPage({viewport:{width:390,height:844},reducedMotion:'reduce'});const bad=[];
 pg.on('pageerror',e=>bad.push('pageerror '+e.message));await pg.route(/script\.google\.com/,r=>r.fulfill({status:200,contentType:'application/json',body:'{"ok":true,"players":{},"votes":{}}'}));/* crew-sync sheets are stubbed: the test machine may be offline */
 pg.on('console',m=>m.type()==='error'&&!/script\.google\.com|fonts\.(googleapis|gstatic)\.com|cdn\.jsdelivr\.net/.test(m.location().url)&&bad.push('console '+m.text()));
 /* wait until the page has drawn, no animation is running and its size has stopped changing */
 const settle=()=>pg.evaluate(async()=>{const v=document.querySelector('#view'),end=performance.now()+8000;let was='',same=0;while(same<5&&performance.now()<end){await new Promise(r=>setTimeout(r,60));
  const now=[v.innerText.length,v.scrollHeight,document.documentElement.scrollWidth,location.hash].join();same=window.AST&&!/^Loading/.test(v.innerText.trim())&&now===was&&!v.getAnimations().some(a=>a.playState==='running')?same+1:0;was=now}});
 const base='http://127.0.0.1:'+srv.address().port+'/';
 for(const t of tabs){await pg.goto(base+'#'+t);await settle();await pg.evaluate(()=>window.dispatchEvent(new Event('hashchange')));await settle();
  const r=await pg.evaluate(()=>({sw:document.documentElement.scrollWidth,cw:document.documentElement.clientWidth,txt:document.querySelector('#view').innerText.length,err:!!document.querySelector('#view .empty')&&/went wrong/.test(document.querySelector('#view').innerText)}));
  if(r.sw>r.cw+1)bad.push(t+': page scrolls sideways');if(r.txt<200)bad.push(t+': looks empty');if(r.err)bad.push(t+': render error');console.log(t,r.txt,'chars')}
 /* ratings: every spot that shows a rating for the same player and position (or role, or everything) must agree, including after switching */
 const rw=[];try{
 const POS={center:'C',leftWing:'LW',rightWing:'RW',defenseMen:'D',goalie:'G',Skater:'S',Goalie:'G',Center:'C','Left wing':'LW','Right wing':'RW',Defense:'D','':'all'},ov={};
 const add=(nm,sel,w,v)=>{nm=nm.replace(/[^A-Za-z]/g,'');const k=nm+' '+(POS[sel]||sel);(ov[k]=ov[k]||{})[w]=v},num=x=>(String(x||'').match(/\d+/)||[])[0];
 const read=async(nm,w)=>{const r=await pg.evaluate(()=>({pills:[...document.querySelectorAll('.pill')].map(x=>x.textContent.replace(/\s+/g,' ').trim().match(/^(.*?) ?Overall (\d+)$/)).filter(Boolean).map(m=>[m[1],m[2]]),
   card:[(document.querySelector('.tc-role')||{}).textContent,(document.querySelector('.tc-ov b')||{}).textContent],chips:[...document.querySelectorAll('.posbar [data-pos]')].map(x=>[x.dataset.pos,(x.textContent.match(/(\d+) OVR/)||[])[1]]),
   dual:!!document.querySelector('.rtile'),tiles:[...document.querySelectorAll('.rtile')].map(x=>[x.dataset.role,(x.querySelector('.grade')||{}).textContent])}));
  r.pills.forEach(([l,v])=>add(nm,l,w+' pill',v));if(r.card[1])add(nm,r.card[0],w+' card',r.card[1]);r.tiles.forEach(([l,v])=>add(nm,l,w+' tile',v));r.chips.forEach(([l,v])=>v&&add(nm,l||(r.dual?'S':''),w+' chip',v))};
 await pg.goto(base+'#players');await settle();const who=await pg.$$eval('[data-psel]',x=>x.map(b=>[b.dataset.psel,b.textContent]));
 for(const [k,nm] of who){await pg.click(`[data-psel="${k}"]`);await pg.waitForTimeout(250);await read(nm,'open');
  for(const role of await pg.$$eval('.rtile',x=>x.map(b=>b.dataset.role).sort())){await pg.click(`.rtile[data-role=${role}]`);await pg.waitForTimeout(900);await read(nm,'role '+role)}
  if(await pg.$('.rtile[data-role=S]')){await pg.click('.rtile[data-role=S]');await pg.waitForTimeout(900)}
  for(const ps of await pg.$$eval('.posbar [data-pos]',x=>x.map(b=>b.dataset.pos))){await pg.click(`.posbar [data-pos="${ps}"]`);await pg.waitForTimeout(200);await read(nm,'pos '+(ps||'all'))}
  /* the trading card starts folded: open it like a person would */
  /* the trading card lives on the Card sub-tab now */
  if(await pg.$('[data-psub=card]')){await pg.click('[data-psub=card]');await pg.waitForTimeout(300)}
  if(await pg.$('#cCard details:not([open])>summary'))await pg.click('#cCard details>summary');
  for(const tc of await pg.$$eval('[data-tcpos]',x=>x.map(b=>b.dataset.tcpos))){await pg.click(`[data-tcpos="${tc}"]`);await pg.waitForTimeout(150);await read(nm,'card '+tc.split('|')[1])}
  if(await pg.$('[data-psub=overview]')){await pg.click('[data-psub=overview]');await pg.waitForTimeout(200)}}
 (await pg.$$eval('.stat',x=>x.map(e=>[e.querySelector('.k')?.textContent||'',e.querySelector('.v')?.textContent||'',e.closest('section')?.querySelector('h2')?.textContent||'',e.closest('section')?.textContent||'']))).filter(x=>/Overall$/.test(x[0])).forEach(x=>{const nm=x[2].trim().split(' ')[0];add(nm,x[0].replace(/ ?(Astroneers )?Overall$/,'').replace('Astroneers',''),'ratings',num(x[1]));const m=x[3].match(/Both roles together: (\d+)/);if(m)add(nm,'','ratings both '+x[0],m[1]);
  for(const q of x[3].matchAll(/(Center|Left wing|Right wing|Defense|Goalie) (\d+)(?= ·|Both|\d* G|$)/g))add(nm,q[1],'ratings split',q[2])});
 await pg.goto(base+'#coach');await settle();(await pg.$$eval('.prep',x=>x.map(e=>[e.querySelector('.pname').textContent,[['','top',e.querySelector('.rsum b')?.textContent],...[...e.querySelectorAll('.rpane')].map(q=>[q.querySelector('.rovr').textContent.match(/^(.*?) ?Overall/)[1],'pane',q.querySelector('.rovr b').textContent])]]))).forEach(([nm,v])=>v.forEach(([l,w,o])=>add(nm,l,'report '+w,o)));
 for(const k in ov){const v=[...new Set(Object.values(ov[k]))];if(v.length!==1||!/^\d+$/.test(v[0]||''))rw.push('Rating differs for '+k+': '+JSON.stringify(ov[k]));else console.log('Rating',k,v[0],'x'+Object.keys(ov[k]).length)}
 }catch(e){rw.push('Rating check could not finish: '+e.message.split('\n')[0])}
 /* RATINGS_WARN=file (the nightly bot): note mismatches there instead of failing, so they never hold up new games */
 if(rw.length){if(process.env.RATINGS_WARN){fs.writeFileSync(process.env.RATINGS_WARN,JSON.stringify(rw.filter(x=>/^Rating differs/.test(x)).map(x=>x.split(':')[0])));console.log('WARNING\n'+rw.join('\n'))}else bad.push(...rw)}
 console.log(bad.length?'FAIL\n'+bad.join('\n'):'ALL TABS OK');await b.close();srv.close();process.exit(bad.length?1:0)});
