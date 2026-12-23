/* Crew sync: the Apps Script files run against a pretend Google Sheet, and real pages (phones) talk to them on this computer.
   Nothing goes to the live sheets: the page is given local addresses, and script.google.com points at a dead port.
   Run from the site folder:  NODE_PATH=$(npm root -g) node tests/sync.cjs [folder to test]   (needs playwright) */
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path'),vm=require('vm');
const ROOT=path.resolve(process.argv[2]||'.'),GS=ROOT+'/tools/apps-script/',OLD=__dirname+'/old/',PORT=Number(process.env.PORT)||0,bad=[];let count=0;
const ok=(name,v,got)=>{count++;console.log((v?'ok    ':'FAIL  ')+name+(v||got===undefined?'':'  got '+JSON.stringify(got).slice(0,220)));if(!v)bad.push(name)};
const MO='astroneer_moose',FL='astroneer_flappy';

/* ---- a pretend sheet that treats text the way Google does: '=..' runs, "'.." is plain text, '+5' turns into a number ---- */
class Sheet{constructor(n){this.name=n;this.c=[];this.formulas=0}
  put(r,k,v){if(typeof v==='string'){if(v.length>50000)throw new Error('cell too long');if(v[0]==="'")v=v.slice(1);else if(/^[=+\-@]/.test(v)){if(/^[+-]?\d+(\.\d+)?$/.test(v))v=Number(v);else{this.formulas++;v='#ERROR!'}}}(this.c[r]=this.c[r]||[])[k]=v===undefined||v===null?'':v}
  getLastRow(){let n=0;this.c.forEach((r,i)=>{if(r&&r.some(x=>x!==''&&x!==undefined))n=i+1});return n}
  getLastColumn(){return Math.max(1,...this.c.map(r=>r?r.reduce((a,x,i)=>x!==''&&x!==undefined?i+1:a,0):0))}
  getRange(r,k,nr=1,nk=1){const s=this,at=(i,j)=>{const x=(s.c[r-1+i]||[])[k-1+j];return x===undefined?'':x},each=f=>{for(let i=0;i<nr;i++)for(let j=0;j<nk;j++)f(i,j)};
    return {getValues:()=>Array.from({length:nr},(_,i)=>Array.from({length:nk},(_,j)=>at(i,j))),getValue:()=>at(0,0),setValue:v=>s.put(r-1,k-1,v),setValues:v=>{if(v.length!==nr||v[0].length!==nk)throw new Error('size mismatch');each((i,j)=>s.put(r-1+i,k-1+j,v[i][j]))},clearContent:()=>each((i,j)=>s.put(r-1+i,k-1+j,'')),setNumberFormat(){}}}
  getDataRange(){return this.getRange(1,1,Math.max(1,this.getLastRow()),this.getLastColumn())}
  appendRow(v){const r=this.getLastRow();this.c[r]=[];v.forEach((x,k)=>this.put(r,k,x))}
  deleteRow(r){this.c.splice(r-1,1)}}
const book=()=>{const L=[new Sheet('Log')];L[0].appendRow(['Header','','','']);return {L,getSheets:()=>L,getSheetByName:n=>L.find(s=>s.name===n)||null,insertSheet:n=>{const s=new Sheet(n);L.push(s);return s}}};
function script(file,ss=book()){const C={SpreadsheetApp:{openById:()=>ss},ContentService:{MimeType:{JSON:1},createTextOutput:t=>({t,setMimeType(){return this}})},LockService:{getScriptLock:()=>({waitLock(){},releaseLock(){}})},
    Utilities:{formatDate:d=>d.toISOString().slice(0,10)},Date,JSON,console};
  vm.createContext(C);vm.runInContext(fs.readFileSync(file,'utf8')+'\n;this.G=doGet;this.P=doPost',C);
  const S={ss,get:()=>JSON.parse(C.G({}).t),raw:b=>{try{return JSON.parse(C.P({postData:{contents:b}}).t)}catch(e){return {ok:false,threw:String(e)}}},post:o=>S.raw(JSON.stringify(o)),tab:n=>ss.L.find(s=>s.name===n),row:m=>((ss.L.find(s=>s.name==='State')||{c:[]}).c.find(r=>r&&r[0]===m)||[]).slice(2).join('')};return S}

const pin=(s,k=MO)=>({k,s,r:'S'}),PICKS={'2026-12-18':{'astroneer_moose:pts':'o'}},BETS={b:{'2026-12-18':{'astroneer_moose:pts':{v:'o',stake:25,odds:-110}}},par:{},refills:0};
function scripts(){console.log('\nprops.gs');
  {const s=script(GS+'props.gs');s.post({m:MO,picks:PICKS,bets:BETS});s.post({m:MO,pins:[pin('Goals')],pinsT:5});let p=s.get().players[MO];
   ok('a pins-only post keeps picks and bets',p.picks['2026-12-18']&&p.bets.b['2026-12-18']&&p.pins.length===1,p);
   s.post({m:MO,picks:{},bets:BETS});p=s.get().players[MO];ok('a picks post keeps pins',p.pins.length===1,p);
   s.post({m:MO,bets:BETS});ok('a bets-only post keeps the rest',s.get().players[MO].pins.length===1)}
  {const s=script(GS+'props.gs'),far=Date.now()+1e12;s.post({m:MO,pins:[pin('Goals')],pinsT:1});
   const r=s.post({m:MO,pins:[null],pinsT:far}),p=s.get().players[MO];ok('pins:[null] is refused and the good pins stay',!r.ok&&p.pins.length===1&&p.pins[0]&&p.pins[0].s==='Goals',p.pins);
   s.post({m:MO,pins:[null,5,{},pin('x'.repeat(61)),{k:'nobody',s:'Goals',r:'S'},{k:MO,s:'Goals',r:'zz'},pin('Hits'),pin('Hits')],pinsT:far});const q=s.get().players[MO];
   ok('bad pins are dropped from a mixed list',q.pins.length===1&&q.pins[0]&&q.pins[0].s==='Hits',q.pins);ok('the server sets the time',q.pinsT<=Date.now(),q.pinsT);
   s.post({m:MO,pins:Array.from({length:500},(_,i)=>pin('S'+i)),pinsT:1});ok('200 pins at most',s.get().players[MO].pins.length===200,s.get().players[MO].pins.length)}
  {const o=script(OLD+'props_v2.gs');o.post({m:MO,picks:PICKS,bets:BETS,pins:[null,pin('Goals')],pinsT:Date.now()+1e12});const s=script(GS+'props.gs',o.ss),p=s.get().players[MO];
   ok('bad pins saved by the old script are cleaned when read',p.pins.length===1&&p.pinsT===0&&!!p.picks['2026-12-18'],p)}
  {const s=script(GS+'props.gs');s.post({m:MO,picks:PICKS,bets:BETS});const was=s.row(MO);
   [['picks as a list',{picks:[1]}],['a pick that is not o or u',{picks:{a:{b:'=1'}}}],['a bet of null',{bets:{b:{a:{b:null}}}}],['a parlay without legs',{bets:{par:{a:[{stake:5,odds:100}]}}}],['an unknown field',{zap:1}],['picks:null',{picks:null}]].forEach(([n,x])=>{const r=s.post({m:MO,...x});ok('refused, nothing changed: '+n,!r.ok&&s.row(MO)===was,r)});
   ok('refused: not an object',!s.raw('null').ok&&!s.raw('[]').ok&&!s.raw('{').ok);
   const r=s.raw(JSON.stringify({m:MO,picks:{a:{['x'.repeat(3e6)]:'o'}}}));ok('refused: too big',!r.ok&&s.row(MO)===was,r)}
  {const s=script(GS+'props.gs');s.post({m:MO,picks:PICKS,bets:BETS,log:[{who:'=IMPORTXML("http://x")',session:'+A1',prop:'-B2+1',pick:'@now',bet:25,odds:'+120',bal:975},null]});const L=s.tab('Log'),r=L.c[1]||[];
   ok('text cannot run as a formula',L.formulas===0&&r[1]==='=IMPORTXML("http://x")'&&r[4]==='@now',[L.formulas,r]);ok('plain numbers stay numbers',r[5]===25&&r[7]===975,r)}
  {const s=script(GS+'props.gs');s.post({m:MO,picks:PICKS,bets:BETS});s.post({m:MO,picks:{},bets:{}});const b=s.tab('State backup');
   ok('the old row is kept in State backup',!!b&&b.c[1]&&b.c[1][1]===MO&&JSON.parse(b.c[1].slice(3).join('')).picks['2026-12-18']['astroneer_moose:pts']==='o',b&&b.c);
   for(let i=0;i<40;i++)s.post({m:MO,picks:{['n'+i]:{a:'o'}},bets:{}});s.post({m:FL,picks:PICKS,bets:BETS});s.post({m:FL,picks:{},bets:BETS});const n=m=>b?b.c.filter(r=>r&&r[1]===m).length:0;ok('backups stop at 30 a player',n(MO)===30&&n(FL)===1,[n(MO),n(FL)])}
  {const s=script(GS+'props.gs'),big={};for(let i=0;i<9000;i++)big['n'+i]={'=-+@k':'o'};const r=s.post({m:MO,picks:big,bets:{}});ok('a long history survives being split over cells',r.ok&&Object.keys((s.get().players[MO]||{picks:{}}).picks).length===9000&&s.tab('State').formulas===0,r)}
  console.log('\nblame.gs and usage.gs');
  {const s=script(GS+'blame.gs');ok('a vote is saved',s.post({m:MO,night:'2026-12-18',k:FL}).ok&&s.get().votes['2026-12-18'][MO]===FL);ok('a carried vote is saved',s.post({m:MO,night:'3026-12-18',k:FL}).ok);
   ok('refused: extra fields, too big, wrong types',!s.post({m:MO,night:'2026-12-18',k:FL,x:1}).ok&&!s.raw(JSON.stringify({m:MO,night:'2026-12-18',k:FL})+' '.repeat(9999)).ok&&!s.post({m:MO,night:'2026-12-18',k:{}}).ok&&!s.post({m:MO,night:'2026-12-18',k:'=1'}).ok);
   s.post({m:MO,night:'2026-12-18',k:''});ok('a vote can be taken back',!s.get().votes['2026-12-18'])}
  {const s=script(GS+'usage.gs'),d=new Date().toISOString().slice(0,10);s.post({m:'anon',d,c:{'view: home':2,'=HYPERLINK("x")':1,neg:-5,constructor:1}});s.post({m:'anon',d,c:{'view: home':3,'=HYPERLINK("x")':1}});const k=s.get().keys;
   ok('counts add up',k['view: home']&&k['view: home'].n===5,k);ok('a formula is stored as text, and counted as one item',s.ss.L[0].formulas===0&&k['=HYPERLINK("x")']&&k['=HYPERLINK("x")'].n===2,k);ok('odd names and negative counts are safe',!k.neg&&!!k.constructor&&k.constructor.n===1);
   ok('refused: extra fields, too big, a list',!s.post({m:'anon',d,c:{a:1},x:1}).ok&&!s.raw(JSON.stringify({m:'anon',d,c:{a:1}})+' '.repeat(99999)).ok&&!s.post({m:'anon',d,c:[1]}).ok)}}

/* ---- phones ---- */
let S=null,mode='ok',posts=[],gets=0;const mime={'.html':'text/html','.json':'application/json','.png':'image/png'};let hold=null;
const srv=http.createServer((q,r)=>{const p=q.url.split('?')[0];
  if(p==='/props'||p==='/none'){let b='';q.on('data',d=>b+=d);q.on('end',()=>{const send=o=>{r.writeHead(200,{'content-type':'application/json'});r.end(JSON.stringify(o))};if(p==='/none')return send({ok:true,votes:{}});
    if(q.method==='POST'){if(!/"pins":/.test(b))posts.push(JSON.parse(b));return mode==='down'?r.destroy():send(S.raw(b))}gets++;if(mode==='down')return r.destroy();if(mode==='bad')return send({ok:false});send(S.get())});return}
  if(hold&&hold.test(p))return hold.code?(r.writeHead(hold.code),r.end()):undefined;/* no answer at all */
  fs.readFile(path.join(ROOT,p==='/'?'/index.html':p),(e,d)=>{if(e){r.writeHead(404);r.end();return}r.writeHead(200,{'content-type':mime[path.extname(p)]||'text/html'});r.end(d)})});
const until=async(f,ms=8000)=>{const e=Date.now()+ms;while(Date.now()<e){if(await f())return true;await new Promise(r=>setTimeout(r,80))}return false};
async function main(){scripts();await new Promise(r=>srv.listen(PORT,'127.0.0.1',r));const base='http://127.0.0.1:'+srv.address().port+'/';
  const b=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined,args:['--proxy-server=direct://','--host-resolver-rules=MAP script.google.com 127.0.0.1:9']});
  const phone=async(ls={},o={})=>{const c=await b.newContext({viewport:{width:390,height:844},reducedMotion:'reduce'});await c.route(/script\.google\.com/,r=>r.abort());const pg=await c.newPage();pg.errs=[];pg.on('pageerror',e=>pg.errs.push(e.message));
    await pg.addInitScript(([ls,u,ss])=>{localStorage.setItem('amc-sync-test',JSON.stringify({props:u+'props',blame:u+'none',usage:''}));if(!localStorage.getItem('t-init')){localStorage.setItem('t-init','1');Object.entries(ls).forEach(([k,v])=>localStorage.setItem(k,typeof v==='string'?v:JSON.stringify(v)))}Object.entries(ss||{}).forEach(([k,v])=>sessionStorage.setItem(k,v))},[ls,base,o.ss]);
    await pg.goto(base+(o.hash||'#home'));if(!o.raw)await pg.waitForFunction(()=>window.AST&&window.AST.games().length&&!/^Loading/.test(document.querySelector('#view').innerText));return pg};
  const ls=(pg,k)=>pg.evaluate(k=>JSON.parse(localStorage.getItem(k)||'null'),k),txt=pg=>pg.evaluate(()=>document.querySelector('#view').innerText);
  const click=(pg,sel)=>pg.evaluate(s=>{const e=document.querySelector(s);if(!e)throw new Error('missing '+s);e.click()},sel);
  const bal=pg=>pg.evaluate(()=>{const e=[...document.querySelectorAll('.bank b,.bankt b')].map(x=>x.textContent).find(x=>/\d/.test(x));return e?Number(e.replace(/[^\d-]/g,'')):null});
  const done=pg=>pg.context().close();

  console.log('\nbad pins on a phone');
  {S=script(GS+'props.gs');const pg=await phone({'amc-me':MO,'amc-pins':{[MO]:{t:Date.now()+1e12,m:true,pins:[null,{k:MO,s:'Goals',r:'S'},7]}}});let t=await txt(pg);
   ok('Home opens',!/went wrong/.test(t)&&t.length>500,t.slice(0,90));await pg.evaluate(()=>{location.hash='#players'});await pg.waitForTimeout(400);t=await txt(pg);ok('Players opens',!/went wrong/.test(t)&&t.length>500,t.slice(0,90));
   const p=((await ls(pg,'amc-pins'))||{})[MO];ok('the phone fixed itself and kept the good pin',p&&p.pins.length===1&&p.pins[0]&&p.pins[0].s==='Goals'&&p.t<Date.now()+1e6,p);await done(pg)}
  for(const [n,f] of [['old script',OLD+'props_v2.gs'],['new script',GS+'props.gs']]){S=script(f);const s0=script(OLD+'props_v2.gs',S.ss);s0.post({m:MO,picks:PICKS,bets:BETS,pins:[null],pinsT:Date.now()+1e12});
   const pg=await phone({'amc-me':MO,'amc-pins':{[MO]:{t:5,m:true,pins:[pin('Goals')]}}});await until(async()=>gets&&/"(s|d)":|null/.test(JSON.stringify(await ls(pg,'amc-pins')))&&(S.get().players[MO].pins[0]||{}).s==='Goals',5000);
   const t=await txt(pg),p=(await ls(pg,'amc-pins'))[MO],q=S.get().players[MO];ok(n+': pins:[null] from the sheet does not break Home',!/went wrong/.test(t),t.slice(0,90));ok(n+': the phone keeps its good pin and repairs the sheet',p.pins.length===1&&p.pins[0]&&q.pins.length===1&&q.pins[0]&&q.pinsT<Date.now()+1e6&&!!q.picks['2026-12-18'],[p,q.pins]);await done(pg)}
  for(const [n,f] of [['old script',OLD+'props_v2.gs'],['new script',GS+'props.gs']]){S=script(f);const a=await phone({'amc-me':MO}),b2=await phone({'amc-me':MO}),tog=(pg,id)=>pg.evaluate(id=>{const x=document.createElement('button');x.dataset.pin=id;x.className='pinb';x.setAttribute('aria-label','Pin');document.body.appendChild(x);x.click();x.remove()},id),sync=pg=>pg.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
   await tog(a,MO+'|Goals|S');await until(()=>(S.get().players[MO]||{pins:[]}).pins.length===1);await sync(b2);const got=await until(async()=>((await ls(b2,'amc-pins'))||{[MO]:{pins:[]}})[MO].pins.length===1);
   await tog(b2,MO+'|Goals|S');await until(()=>S.get().players[MO].pins.length===0);await sync(a);ok(n+': pins still travel between phones, and so does unpinning',got&&await until(async()=>(await ls(a,'amc-pins'))[MO].pins.length===0),S.get().players[MO].pins);await done(a);await done(b2)}

  console.log('\nbad picks and bets');
  {S={get:()=>({ok:true,v:2,players:{[FL]:{t:1,picks:null,bets:{b:{x:null,'2026-12-17':{a:null,b:5}},par:{x:null,y:[null,{}]},refills:'z'}},[MO]:5,zz:null}}),raw:()=>({ok:true})};
   const pg=await phone({'amc-me':MO,'amc-picks':{a:null,'2026-12-17':5},'amc-bets':{b:{x:null,'2026-12-17':{q:null}},par:{x:[null],y:7},refills:null},'amc-crew':{x:null,[FL]:{m:FL}}});await pg.waitForTimeout(2500);const t=await txt(pg);
   ok('malformed bets and picks do not break Home',!/went wrong/.test(t)&&t.length>500&&!/NaN|undefined/.test(t),t.slice(0,90)+(t.match(/.{20}(NaN|undefined).{20}/)||[''])[0]);ok('no page errors',!pg.errs.length,pg.errs);await done(pg)}

  console.log('\ntwo phones, one player');
  let night=null,ids=[],past=null;
  {S=script(GS+'props.gs');const pg=await phone();[night,ids,past]=await pg.evaluate(()=>{const P=window.AST.propSheet(null),id=p=>p.k+':'+p.id;const out={picks:{},bets:{b:{},par:{},refills:1}};
     window.AST.computeGrades().slice(-4).forEach(g=>{const G=window.AST.gradeProps(g.night);if(!G.basis)return;const pk=out.picks[G.basis]={},bb=out.bets.b[G.basis]={};G.slice(0,6).forEach((p,i)=>{const v=i%2?'u':'o';pk[id(p)]=v;bb[id(p)]={v,stake:[10,25,50][i%3],odds:i%2?-120:115}});
      const L=G.slice(0,2).map(p=>({id:id(p),v:'o',odds:-105}));out.bets.par[G.basis]=[{legs:L,stake:25,odds:281},{legs:L,stake:25,odds:281}]});return [P.basis,P.slice(0,6).map(id),out]});await done(pg)}
  const pick=(pg,i,v)=>click(pg,`[data-pick="${night}|${ids[i]}|${v}"]`);
  for(const [n,f] of [['oldest script',OLD+'props_v1.gs'],['old script',OLD+'props_v2.gs'],['new script',GS+'props.gs']]){
   S=script(f);S.post({m:MO,...past});mode='ok';
   /* one phone, same picks as the sheet, saved by the site before this change */
   const one=await phone({'amc-me':MO,'amc-picks':past.picks,'amc-bets':past.bets});const b0=await bal(one);await until(()=>gets>0);await one.waitForTimeout(3200);const b1=await bal(one);ok(n+': one phone, the balance does not move ('+b0+')',b0!=null&&b0===b1&&(await ls(one,'amc-bets')).par[Object.keys(past.bets.par)[0]].length===2,[b0,b1]);
   /* a second, empty phone picks the name while the sheet can't be reached, and makes a pick */
   mode='down';posts=[];const two=await phone();await click(two,`[data-me="${MO}"]`);await pick(two,0,'o');await two.waitForTimeout(1800);ok(n+': nothing is posted while the sheet is out of reach',posts.length===0,posts.map(p=>Object.keys(p.picks)));
   mode='bad';await two.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));await two.waitForTimeout(700);ok(n+': or answers with an error',posts.length===0);
   mode='ok';await two.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));const all=()=>{const p=S.get().players[MO].picks;return Object.keys(past.picks).every(k=>JSON.stringify(Object.entries(p[k]||{}).sort())===JSON.stringify(Object.entries({...past.picks[k],...(k===night?{[ids[0]]:'o'}:{})}).sort()))&&(p[night]||{})[ids[0]]==='o'};
   ok(n+': then the second phone gets the old picks and adds its own',await until(all),S.get().players[MO].picks);ok(n+': the second phone shows the same bank',await until(async()=>{const x=await bal(two);return x!=null&&Math.abs(b0-x)<=25}),[b0,await bal(two)]);
   /* direct clash: phone one changes the same pick later; then removes another. Newer wins everywhere */
   await pick(one,0,'u');await until(()=>S.get().players[MO].picks[night][ids[0]]==='u');await two.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
   ok(n+': the newer pick wins on both phones',await until(async()=>((await ls(two,'amc-picks'))[night]||{})[ids[0]]==='u'),(await ls(two,'amc-picks'))[night]);
   await pick(two,0,'u');await until(()=>!(S.get().players[MO].picks[night]||{})[ids[0]]);await one.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
   ok(n+': a removed pick stays removed',await until(async()=>!((await ls(one,'amc-picks'))[night]||{})[ids[0]])&&!(S.get().players[MO].picks[night]||{})[ids[0]]);
   ok(n+': both phones end on the same picks and bank',await until(async()=>(await bal(one))===b0&&(await bal(two))===b0),[b0,await bal(one),await bal(two)]);
   /* quiet once settled: no phone keeps posting */
   await one.waitForTimeout(1500);posts=[];for(const p of [one,two,one])await p.evaluate(()=>document.dispatchEvent(new Event('visibilitychange'))),await p.waitForTimeout(500);ok(n+': no more posts once both agree',posts.length===0,posts.length);
   /* another name on the same phone gets its own picks */
   await click(two,'[data-me=""]');await click(two,`[data-me="${FL}"]`);await two.waitForTimeout(2200);const fl=S.get().players[FL];ok(n+": switching names does not copy one player's picks to another",!fl||!Object.keys(fl.picks).length,fl&&fl.picks);
   ok(n+': no page errors',!one.errs.length&&!two.errs.length,[one.errs,two.errs]);await done(one);await done(two)}

  console.log('\nloading');
  {S=script(GS+'props.gs');const o={raw:true,ss:{'amc-load-ms':'1200'}};hold=/matches\.json/;let pg=await phone({},o);
   const said=await until(async()=>!!(await pg.$('#loadRetry')),5000);ok('a stalled load says so and offers Retry',said,(await txt(pg)).slice(0,90));hold=null;if(said){await pg.click('#loadRetry');ok('Retry loads the page',await until(async()=>(await txt(pg)).length>500))}else ok('Retry loads the page',false);await done(pg);
   hold=/data\.json/;hold.code=500;pg=await phone({},o);ok('a failed load offers Retry too',await until(async()=>!!(await pg.$('#loadRetry')),5000));if(process.env.SHOTS)await pg.screenshot({path:process.env.SHOTS+'/failed.png'});await done(pg);
   hold=/legacy\.json/;pg=await phone({},o);ok('a stalled side file does not hold up the page',await until(async()=>(await txt(pg)).length>500,5000),(await txt(pg)).slice(0,60));await done(pg);
   hold=null;pg=await phone({},{ss:o.ss});const was=(await txt(pg)).length;hold=/matches\.json/;await click(pg,'#refreshBtn');ok('a failed refresh says so',await until(async()=>!!(await pg.$('#rfail')),5000));ok('and keeps the page',(await txt(pg)).length>=was-200,(await txt(pg)).length);if(process.env.SHOTS)await pg.screenshot({path:process.env.SHOTS+'/refresh.png'});
   hold=null;await click(pg,'#refreshBtn');ok('the note goes away after a good refresh',await until(async()=>!(await pg.$('#rfail')),3000));await done(pg)}

  console.log('\nhealth note');
  {const D=JSON.parse(fs.readFileSync(ROOT+'/data.json')),M=JSON.parse(fs.readFileSync(ROOT+'/matches.json')),now=Date.now(),iso=h=>new Date(now-h*36e5).toISOString();
   const home=async(career,games,health)=>{const pg=await phone({'amc-me':MO},{raw:true});await pg.route(/\/data\.json/,r=>r.fulfill({json:{...D,fetchedAt:iso(career)}}));await pg.route(/\/matches\.json/,r=>r.fulfill({json:{...M,updatedAt:iso(games),health}}));await pg.reload();await until(async()=>(await txt(pg)).length>500);const t=await pg.evaluate(()=>(document.querySelector('#cHealth')||{}).innerText||'');if(process.env.SHOTS&&career>48)await pg.screenshot({path:process.env.SHOTS+'/health.png'});await done(pg);return t};
   let t=await home(70,.1,{base:1});ok('old career totals are pointed out',/Career totals are from [A-Z][a-z]{2} \d+\./.test(t)&&/New games still come in\./.test(t)&&/can't check for missed games/.test(t),t);
   t=await home(.1,.1,{base:1,ea:99,eaAt:iso(.1)});ok('no note when all is well',t==='',t);
   t=await home(.1,.1,{base:1,ea:99,eaAt:iso(90)});ok('a missed-game check that stopped running is pointed out',/can't check for missed games/.test(t)&&!/Career/.test(t),t)}
  await b.close();srv.close();console.log('\n'+(bad.length?`FAIL ${bad.length} of ${count}\n`+bad.join('\n'):'SYNC OK '+count));process.exit(bad.length?1:0)}
main().catch(e=>{console.error('FAIL',e);process.exit(1)});
