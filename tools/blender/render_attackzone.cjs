/* Turns models/attackzone.glb into the shot maps' rink art, in the site's own comic shading:
     art/rink-zone.webp (ice and boards) and art/rink-net.webp (just the net, drawn over the heat tiles)
   and prints ZP, the numbers index.html uses to lay each zone flat on that ice. Paste ZP and the size in if the camera changes.
   NODE_PATH=$(npm root -g) THREE=/path/to/node_modules/three node tools/blender/render_attackzone.cjs [preview.png]
   With a preview path it also draws the four Astro poses there. Needs playwright, three@0.170 and ImageMagick. */
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path'),{execFileSync}=require('child_process');
const ROOT=path.resolve(__dirname,'../..'),THREE_DIR=process.env.THREE,MODELS=process.env.MODELS||path.join(ROOT,'models'),prev=process.argv[2];
const PAGE=`<script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script><script type="module">
import * as THREE from 'three';import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const grad=new THREE.DataTexture(new Uint8Array([90,170,255]),3,1,THREE.RedFormat);grad.minFilter=grad.magFilter=THREE.NearestFilter;grad.needsUpdate=true;
const NO=/glass|shine|rim|disk|streak|ring|flame|light|glow|handle|netv|neth|rain|cheerstar|ice/;
const load=n=>new Promise((r,j)=>new GLTFLoader().load('/models/'+n+'.glb',g=>{const ms=[];g.scene.traverse(o=>o.isMesh&&ms.push(o));ms.forEach(o=>{const m=o.material,em=m.emissiveIntensity>0&&m.emissive.getHex();
  o.material=em?new THREE.MeshBasicMaterial({color:m.color}):new THREE.MeshToonMaterial({color:m.color,gradientMap:grad});
  if(!NO.test(o.name)&&n!=='attackzone'){const l=new THREE.Mesh(o.geometry,new THREE.MeshBasicMaterial({color:0x0b1230,side:THREE.BackSide}));l.scale.setScalar(1.07);o.add(l)}});r(g.scene)},undefined,j));
function stage(w,h){const R=new THREE.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true});R.setSize(w,h);const s=new THREE.Scene();s.add(new THREE.AmbientLight(0xffffff,1.1));const d=new THREE.DirectionalLight(0xffffff,2.2);d.position.set(-3,4,5);s.add(d);return {R,s}}
window.rink=async()=>{const W=1360,m=await load('attackzone'),cam=new THREE.PerspectiveCamera(20,1,1,50),pitch=57*Math.PI/180,D=10.4,cz=.05;
  cam.position.set(0,Math.sin(pitch)*D,cz+Math.cos(pitch)*D);cam.lookAt(0,0,cz);cam.updateMatrixWorld();cam.updateProjectionMatrix();
  let b=[9,9,-9,-9];m.updateMatrixWorld(true);m.traverse(o=>{if(!o.isMesh)return;const p=o.geometry.attributes.position,v=new THREE.Vector3();for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i).applyMatrix4(o.matrixWorld).project(cam);b=[Math.min(b[0],v.x),Math.min(b[1],v.y),Math.max(b[2],v.x),Math.max(b[3],v.y)]}});
  const pad=.006;b=[b[0]-pad,b[1]-pad,b[2]+pad,b[3]+pad];const H=Math.round(W*(b[3]-b[1])/(b[2]-b[0]));
  const crop=new THREE.Matrix4().makeScale(2/(b[2]-b[0]),2/(b[3]-b[1]),1).multiply(new THREE.Matrix4().makeTranslation(-(b[0]+b[2])/2,-(b[1]+b[3])/2,0));cam.projectionMatrix.premultiply(crop);cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
  const {R,s}=stage(W,H);s.add(m);const isNet=o=>/^(goalpost|netv|neth)/.test(o.name),shot=f=>{m.traverse(o=>{if(o.isMesh)o.visible=f(o)});R.render(s,cam);return R.domElement.toDataURL()};
  const vh=340*H/W,M=new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse),e=M.elements,row=i=>[e[i],e[i+4],e[i+8],e[i+12]];
  /* map units (u,v,height) -> glTF world: x=(u-170)/100, y=height/100, z=(v-152)/100 */
  const cv=r=>[r[0]/100,r[2]/100,r[1]/100,r[3]-1.7*r[0]-1.52*r[2]],X=cv(row(0)),Y=cv(row(1)),Wd=cv(row(3)),k=1/Wd[3];
  const ZP=[X.map((x,i)=>(x+Wd[i])*170*k),Y.map((y,i)=>(Wd[i]-y)*vh/2*k),Wd.map(w=>w*k)].map(r=>r.map(x=>+x.toPrecision(6)));
  return {base:shot(o=>!isNet(o)),net:shot(isNet),ZP,vh:+vh.toFixed(1)}};
window.astro=async()=>{const {R,s}=stage(1800,560),cam=new THREE.OrthographicCamera(-9,9,3.9,-1.7,-50,50);s.background=new THREE.Color(0x101a3c);let i=0;for(const n of ['astro','astro_cheer','astro_sad','astro_lost'])for(const ry of n==='astro'?[0,.9]:[.3]){const m=await load(n),g=new THREE.Group();g.add(m);g.rotation.y=ry;g.position.x=-7.2+3.5*i++;s.add(g)}R.render(s,cam);return R.domElement.toDataURL()};
/* one model as a square picture. zoom/dy frame just part of it (the Players icon is head and shoulders) */
window.sprite=async(n,px,ry,zoom,dy,dx)=>{const {R,s}=stage(px,px),m=await load(n),g=new THREE.Group();g.add(m);const b=new THREE.Box3().setFromObject(m),c=b.getCenter(new THREE.Vector3()),z=b.getSize(new THREE.Vector3()),k=Math.max(z.x,z.y)*.54/(zoom||1);m.position.sub(c);g.rotation.y=ry||0;s.add(g);
  const y=(dy||0)*z.y,x=(dx||0)*z.x;R.render(s,new THREE.OrthographicCamera(-k+x,k+x,k+y,-k+y,-50,50));return R.domElement.toDataURL()};
window.ok=1</script>`;
const srv=http.createServer((q,r)=>{const u=q.url.split('?')[0];if(u==='/'){r.setHeader('content-type','text/html');return r.end(PAGE)}const f=u.startsWith('/three/')?path.join(THREE_DIR,u.slice(7)):path.join(MODELS,u.replace('/models/',''));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);return r.end()}r.setHeader('content-type',f.endsWith('.js')?'text/javascript':'model/gltf-binary');r.end(d)})}).listen(0,async()=>{
  const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']}),pg=await b.newPage();pg.on('pageerror',e=>console.log('ERR',e.message));await pg.goto('http://127.0.0.1:'+srv.address().port+'/');await pg.waitForFunction('window.ok');
  const save=(d,f)=>{const t=f.replace(/\.webp$/,'.png');fs.writeFileSync(t,Buffer.from(d.split(',')[1],'base64'));if(t!==f){execFileSync('convert',[t,'-resize','1020x','-quality','86',f]);fs.unlinkSync(t)}};
  const o=await pg.evaluate(()=>rink());save(o.base,path.join(ROOT,'art/rink-zone.webp'));save(o.net,path.join(ROOT,'art/rink-net.webp'));console.log('ZP='+JSON.stringify(o.ZP)+' height '+o.vh);
  const art=(f,w)=>path.join(ROOT,'art',f);for(const [n,f,px,...a] of [['astro_lost','astro-lost.webp',640,.15],['astro','emo/astronaut.webp',432,.2,1.5,.19,.05],['astro_cheer','emo/cheer.webp',432,.2],['astro_sad','emo/sad.webp',432,.2],['sheriff','emo/sheriff.webp',432,0]]){const d=await pg.evaluate(a=>sprite(...a),[n,px,...a]),t='/tmp/spr.png';fs.writeFileSync(t,Buffer.from(d.split(',')[1],'base64'));execFileSync('convert',[t,'-resize',px/(px===640?2:3)+'x','-quality','88',art(f)])}
  if(prev)save(await pg.evaluate(()=>astro()),prev);await b.close();srv.close()});
