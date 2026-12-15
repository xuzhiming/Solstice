// Bake the exact same pose matrices as the interactive scene for Blender.
import {readFileSync,writeFileSync,mkdirSync,copyFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';

const root=fileURLToPath(new URL('../',import.meta.url));
const dir=resolve(root,'out/fawn/bake');
mkdirSync(dir+'/lib',{recursive:true});
writeFileSync(dir+'/package.json','{"type":"module"}');
for(const js of ['gait','trails','grass'])copyFileSync(root+'walk/'+js+'.js',dir+'/'+js+'.js');
for(const js of ['three.module','three.core'])copyFileSync(root+'docs/lib/'+js+'.min.js',dir+'/lib/'+js+'.min.js');
const {Vector3,Matrix4,Quaternion}=await import(dir+'/lib/three.module.min.js');
const {meadowGrass,grassMotion}=await import(dir+'/grass.js');
const {fawnTrail,forestFloor,meadows}=await import(dir+'/trails.js');
const {animateFawn}=await import(dir+'/gait.js');
const pack=gunzipSync(readFileSync(root+'out/preview/walk/grove.bin.gz'));
const meta=JSON.parse(pack.subarray(0,pack.indexOf(10)));
const n=meta.size*meta.size,last=pack.byteOffset+pack.length;
const heights=new Int16Array(pack.buffer.slice(last-3*n,last-n));
const walls=pack.subarray(pack.length-n);
const land=forestFloor({...meta,heights,walls});
const buffer=gunzipSync(readFileSync(root+'walk/fawn.bin'));
const {joints}=JSON.parse(buffer.subarray(0,buffer.indexOf(10)));
const matrices=joints.map(()=>new Matrix4());
const fps=30;
const frames=[],passes=[],markers=[],beats=[];
const grass=meadowGrass(meadows,land);
const bending=grassMotion(),blades=new Float32Array(grass.positions);
const changed=new Set();
bending.register(blades,null,start=>changed.add(start));
grass.poses=[];
const round=x=>Math.round(x*1e6)*1e-6;
function key(p,ground){
  return {location:[p.position.x,p.position.y,ground].map(round),yaw:round(p.angle),
          pose:matrices.map(m=>m.toArray().map(round))};
}
// A reproducible tour of both sides of the stream for the Blender timeline.
let seed=4839155;
const trail=fawnTrail(()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296),land);
const animate=animateFawn(joints,matrices,land);
const eye=new Vector3(0,-10.8,1.615);
const walkedIn=new Set();
let activity;
let error=0,grounded=0,inside=0,wet=0,previous;
for(let f=0;f<fps*80;f++){
  const dt=f?1/fps:0;
  const p=trail(dt,eye);
  if(p.deep && p.walking>.95 && !p.running && Math.abs(p.position.x)>8)walkedIn.add(p.bank);
  const mode=p.grazing>.94?'Graze':p.deep?'Woodland • '+p.bank:p.bank;
  if(mode!==activity){
    markers.push([mode,f+1]);
    activity=mode;
  }
  const pose=animate(p,f/fps,eye,dt);
  const {ground,feet,hoofbeat}=pose;
  if(hoofbeat){
    if(p.waiting || p.grazing || (p.leap>0 && p.leap<1))throw Error('Unexpected hoof strike at '+f);
    beats.push([f,hoofbeat.force,hoofbeat.running,hoofbeat.landing]);
  }
  // Store only moving blades, sampled at half rate for Blender shape keys.
  changed.clear();
  bending.update(dt,pose);
  if(f%2===0 && changed.size){
    const moving=[];
    for(const start of changed){
      moving.push([start/3,...Array.from(blades.subarray(start,start+18),round)]);
    }
    grass.poses.push([f+1,moving]);
  }
  if((previous??0)<.5 && p.leap>=.5)passes.push(f);
  previous=p.leap;
  frames.push(key(p,ground));
  if(p.leap===0||p.leap===1)for(const v of feet) {
    if(land.blocked(v.x,v.y))inside++;
    if(v.z<-.02)wet++;
    if(v.z-land(v.x,v.y)<.006)grounded++;
  }
  for(const m of matrices){
    if(!Number.isFinite(m.determinant()))throw Error('invalid joint at '+f);
    error=Math.max(error,Math.abs(m.determinant()-1));
  }
}
console.log({frames:frames.length,passes,markers,grounded,inside,wet,error,
             beats:beats.length,grassFrames:grass.poses.length});
if(!walkedIn.has('west') || !walkedIn.has('east'))throw Error('Tour missed a woodland walk');
if(beats.filter(b=>b[3]).length!==passes.length)throw Error('Missed landing');
if(error>1e-5||inside||wet)throw Error('Invalid hoof or skeleton');
const neutral=fawnTrail(()=>.5)(0);
const route={at:d=>({position:new Vector3(0,d,0),forward:new Vector3(0,1,0),right:new Vector3(1,0,0)})};
const clips={};
for(const action of ['Walk','Listen','Bound','Graze','Canter']){
  const steps={Walk:27,Listen:108,Bound:39,Graze:165,Canter:16}[action];
  const pose=animateFawn(joints,matrices,()=>0);
  const keys=clips[action]=[];
  for(let f=0;f<=steps;f++){
    const t=f/fps,progress=f/steps;
    const canter=action==='Canter';
    const moving=action==='Walk'||canter;
    const d=moving?(canter?1.68:.79)*progress:0;
    const ramp=x=>x*x*(3-2*x);
    const grazing=action==='Graze'?ramp(Math.min(1,f/36,(steps-f)/33)):0;
    const leap=action==='Bound'?Math.min(1,Math.max(0,(f-8)/22)):0;
    const compress=action!=='Bound'?0:f<8?Math.sin(Math.PI*f/8)**2:f>30?Math.sin(Math.PI*(f-30)/9)**2:0;
    const p={...neutral,...route.at(d),d,leap,compress,route,angle:0,walking:moving?1:0,running:canter?1:0,grazing,
             departure:new Vector3(0,d,0),landing:new Vector3(0,d,0)};
    pose(p,t,null,1/fps);
    keys.push({...key(p,0),location:[0,0,0]});
  }
  // Crossfade the independent head, breathing and ear clocks across the seam.
  for(let j=1;j<=6;j++) {
    const w=(j/6)**2*(3-2*(j/6));
    const i=steps-6+j;
    for(const k of matrices.keys()){
      const m=new Matrix4().fromArray(keys[i].pose[k]),n=new Matrix4().fromArray(keys[0].pose[k]);
      const a=new Vector3(),b=new Vector3(),s=new Vector3();
      const q=new Quaternion(),r=new Quaternion();
      m.decompose(a,q,s);n.decompose(b,r,s);
      // Keep the cyclic walk of the legs intact.
      if((action==='Walk'||action==='Canter') && (k===0||/_(fore|hind)_/.test(joints[k][0])))continue;
      keys[i].pose[k]=m.compose(a.lerp(b,w),q.slerp(r,w),s.set(1,1,1)).toArray().map(round);
    }
  }
  keys[steps]=keys[0];
}
writeFileSync(dir+'/motion.json',JSON.stringify({joints,frames,passes,markers,fps,clips,grass,beats}));
