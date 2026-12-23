// node tools/probe_sources.cjs : looks for the data endpoints behind other EASHL stat sites (Rink Rivals, chelstats, ChelDB).
// Prints the API-looking paths found in each site's page and scripts, then tries the likely club-matches ones.
const UA={'user-agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'};
const SITES=[];
const get=async(u,a='text/html')=>{try{const r=await fetch(u,{headers:{...UA,accept:a}});return {s:r.status,t:await r.text(),ct:r.headers.get('content-type')}}catch(e){return {s:'ERR '+e.message,t:''}}};
(async()=>{for(const [name,url] of SITES){const p=await get(url);console.log(`\n== ${name} ${url} -> ${p.s} ${p.t.length} bytes`);
  const base=new URL(url).origin,srcs=[...p.t.matchAll(/<script[^>]+src=["']([^"']+)["']/g)].map(m=>new URL(m[1],base).href).slice(0,40),found=new Set();
  const scan=t=>{for(const m of t.matchAll(/["'`]((?:https?:\/\/[a-z0-9.-]+)?\/(?:api|v\d|eashl|club|clubs|matches|members)[a-zA-Z0-9_\-\/.{}$?=&]*)["'`]/g))found.add(m[1]);for(const m of t.matchAll(/https?:\/\/(?:api|stats|data)[a-z0-9.-]*\.[a-z]+[a-zA-Z0-9_\-\/.?=&]*/g))found.add(m[0])};
  scan(p.t);for(const s of srcs){const r=await get(s,'*/*');scan(r.t)}
  if(/__NEXT_DATA__/.test(p.t))console.log('has __NEXT_DATA__');
  console.log([...found].filter(x=>/match|club|game|member|eashl|api/i.test(x)).slice(0,120).join('\n'))}
  const tries=['https://chelstats.app/api/clubs/69789/games?matchType=gameType5&limit=10','https://chelstats.app/api/clubs/69789/games?matchType=club_private&limit=10','https://chelstats.app/api/clubs/69789','https://chelstats.app/api/club/69789/info','https://chelstats.app/api/clubs/stats?clubId=69789&platform=common-gen5','https://chelstats.app/api/clubs/69789/period-stats?scope=all','https://api.rinkrivals.com/eashl/club/69789','https://api.rinkrivals.com/eashl/clubs/69789/matches','https://www.rinkrivals.com/api/eashl/club/69789','https://www.rinkrivals.com/api/eashl/club/69789/matches','https://chelstats.app/api/club/69789','https://chelstats.app/api/clubs/69789/matches','https://cheldb.net/api/club/69789','https://cheldb.net/api/club-matches?clubId=69789&platform=common-gen5',
    'https://proclubs.ea.com/api/nhl/clubs/matches?clubIds=69789&platform=common-gen5&matchType=gameType5'];
  for(const u of tries){const r=await get(u,'application/json');console.log(`TRY ${u} -> ${r.s} ${r.ct||''} ${r.t.slice(0,700).replace(/\s+/g,' ')}`)}})();
