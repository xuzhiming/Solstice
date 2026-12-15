import * as THREE from './lib/three.module.min.js';

const {clamp,smoothstep}=THREE.MathUtils;
const tau=Math.PI*2;

// Blender exports a fixed body and twelve successive poses of the wings and tail.
export async function loadSwallow() {
  const response=await fetch('./swallow.json?v=1');
  if (!response.ok) throw new Error('无法加载飞鸟模型');
  const {position,colors,index,strokes}=await response.json();
  const metres=values=>Float32Array.from(values,v=>v*.0001);
  const rgb=new Uint8Array(colors.length*3);
  colors.forEach((c,i)=>rgb.set([c>>16,c>>8,c],i*3));
  return {glide:metres(position),strokes:strokes.map(metres),
          plumage:new THREE.BufferAttribute(rgb,3,true),
          index:new THREE.BufferAttribute(new Uint16Array(index),1)};
}

const vertex=`
attribute vec3 plumage;
varying vec3 tint;
void main() {
  vec3 p=(modelMatrix*vec4(position,1.)).xyz;
  vec3 view=normalize(cameraPosition-p);
  vec3 n=normalize(mat3(modelMatrix)*normal);
  if(dot(n,view)<0.) n=-n;
  vec3 light=normalize(vec3(-.12,3.,4.05)-p);
  float rim=pow(1.-clamp(dot(view,n),0.,1.),3.);
  float sun=max(0.,dot(n,light));
  tint=plumage*vec3(1.13,.91,.84)*(.61+.16*n.z+.21*sun);
  tint+=vec3(.51,.19,.061)*(.14*sun+.6*rim*max(.0,dot(light,-view)));
  float mist=smoothstep(7.,29.,distance(p,cameraPosition));
  tint=mix(tint,vec3(.52,.21,.27),mist);
  gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);
}`;
const fragment=`
varying vec3 tint;
uniform float opacity;
void main(){gl_FragColor=vec4(tint,opacity);}`;

function swallow(model) {
  const geometry=new THREE.BufferGeometry();
  geometry.setAttribute('position',new THREE.BufferAttribute(model.glide.slice(),3).setUsage(THREE.DynamicDrawUsage));
  geometry.setAttribute('plumage',model.plumage);
  geometry.setIndex(model.index);
  geometry.boundingSphere=new THREE.Sphere(new THREE.Vector3(),.48);
  const material=new THREE.ShaderMaterial({
    vertexShader:vertex,fragmentShader:fragment,side:THREE.DoubleSide,
    uniforms:{opacity:{value:1}},transparent:true,forceSinglePass:true
  });
  const mesh=new THREE.Mesh(geometry,material);
  mesh.name='Swallow';
  mesh.visible=false;
  return mesh;
}

function wings(geometry,{glide,strokes},phase,power) {
  const position=geometry.attributes.position;
  const sample=(phase-Math.floor(phase))*strokes.length;
  const i=Math.floor(sample), f=sample-i;
  const a=strokes[i], b=strokes[(i+1)%strokes.length];
  for(let k=0;k<a.length;k++){
    const wing=a[k]+f*(b[k]-a[k]);
    position.array[k]=glide[k]+power*(wing-glide[k]);
  }
  position.needsUpdate=true;
  geometry.computeVertexNormals();
}

// Mark half-metre cells once, including the instanced trunks in the far woods.
// Leaves are permeable. Test routes only at departure, not on each wingbeat.
function flightSpace({tiles,origin,size,step,heights}) {
  const occupied=new Uint8Array(256*256*64);
  const cell=(x,y,z)=>Math.floor(128+2*x)+256*Math.floor(128+2*y)+65536*Math.floor(2*z);
  function mark(x,y,z){
    if(z>0 && z<32) occupied[cell(x,y,z)]=1;
  }
  for(const {geometry,layer,placements} of tiles){
    const points=geometry.attributes.position.array, paint=geometry.attributes.paint.array;
    const instances=layer==='trees' ? placements : null;
    const solid=[];
    for(let i=0,k=3;i<points.length;i+=3,k+=4){
      if(paint[k]!==1) continue;
      if(instances) solid.push(i);
      else mark(points[i],points[i+1],points[i+2]);
    }
    if(!instances) continue;
    for(const [x,y,z,angle,scale] of instances){
      const c=Math.cos(angle)*scale, s=Math.sin(angle)*scale;
      for(const i of solid) mark(x+c*points[i]-s*points[i+1],
                                y+s*points[i]+c*points[i+1],z+scale*points[i+2]);
    }
  }
  return ({x,y,z})=>{
    if(z<1.05 || z>=31 || Math.abs(x)>63 || Math.abs(y)>63) return false;
    if((x+.12)**2+(y-3)**2+(z-4.05)**2<2.62**2) return false;
    const col=clamp(Math.round((x-origin[0])/step),0,size-1);
    const row=clamp(Math.round((y-origin[1])/step),0,size-1);
    if(z<.001*heights[row*size+col]+.96) return false;
    const i=cell(x,y,z);
    return !(occupied[i] || occupied[i-1] || occupied[i+1] || occupied[i-256] ||
             occupied[i+256] || occupied[i-65536] || occupied[i+65536]);
  };
}

// Distance s is measured along the horizontal tangent at the middle of the pass.
function point(route,s,out) {
  const {center,dx,dy,bend,grade,dip}=route;
  return out.set(center.x+dx*s-dy*bend*s*s,center.y+dy*s+dx*bend*s*s,
                 center.z+grade*s+dip*s*s);
}

export function forestBirds(data,random=Math.random) {
  const space=flightSpace(data);
  const flock=new THREE.Group();
  flock.name='Woodland swallows';
  for(let i=0;i<4;i++) flock.add(swallow(data.swallow));
  const range=(a,b)=>a+(b-a)*random();
  const probe=new THREE.Vector3(), forward=new THREE.Vector3();
  let next=range(.25,.85), first=true;
  let callsLeft=0,nextCall=0;

  // Limit each end of the arc at the first obstruction. Fading in the
  // outermost part of the path lets the bird emerge from tree cover.
  function measure(route){
    if(!space(route.center)) return 0;
    function reach(sign) {
      let s=.25;
      while(s<=12 && space(point(route,sign*s,probe))) s+=.25;
      return s-.25;
    }
    route.before=reach(-1);
    route.after=reach(1);
    return Math.min(route.before,route.after)+.2*(route.before+route.after);
  }

  function depart(camera,now,player) {
    camera.getWorldDirection(forward);
    const across=Math.atan2(-forward.x,forward.y)+(random()<.5?Math.PI:0);
    const focus=camera.position.clone();
    if(player && !player.overview){
      const motion=new THREE.Vector3(player.speedEast||0,player.speedNorth||0,0);
      focus.add(motion.multiplyScalar(1.35).clampLength(0,6));
    }
    const speed=range(4.6,6.2);
    // Pick the opening from the current view once. Paths then stay fixed in
    // the forest, including while walking, looking around or flying away.
    let lead, best=0;
    for(let i=0;i<48;i++){
      // In dense stands widen the search towards the edges of the clearing.
      const wide=i>=22;
      const depth=wide?range(7,16):first?range(6.5,9.2):range(5.8,13.2);
      const center=focus.clone().addScaledVector(forward,depth);
      const lateral=i===0?0:range(-1,1)*depth*(wide ? .51 : .22);
      center.x+=Math.cos(across)*lateral;
      center.y+=Math.sin(across)*lateral;
      const lift=wide?range(-2.2,6.8):first?range(.65,1.88):range(-1.2,3.2);
      center.z=clamp(center.z+lift,1.45,27.5);
      const angle=across+range(-.82,.82);
      const route={center,dx:Math.cos(angle),dy:Math.sin(angle),grade:range(-.18,.18),
                   bend:range(-.05,.05),dip:range(.001,.03)};
      const score=measure(route);
      if(score>best){lead=route;best=score;}
      if(best>12) break;
    }
    if(best<4.4){next=now+range(.8,1.6);return;}
    const count=first?3:1+Math.floor(random()*4);
    let crossing=0, start=now;
    const departures=[];
    for(let i=0;i<count;i++){
      const bird=flock.children[i];
      let route=lead;
      if(i){
        let score=0;
        for(let j=0;j<10;j++){
          const offset=range(.55,1.32)*(i%2?1:-1);
          const center=lead.center.clone().add(new THREE.Vector3(-lead.dy*offset,lead.dx*offset,range(-.66,.75)));
          const candidate={...lead,center,grade:lead.grade+range(-.064,.064),bend:lead.bend+range(-.012,.012)};
          const quality=measure(candidate);
          if(quality>score){route=candidate;score=quality;}
          if(quality>11)break;
        }
        if(score<3.8) continue;
        crossing+=range(.23,.47);
      }
      const scale=range(.86,1.12);
      bird.scale.setScalar(scale);
      const flight={route,crossing,speed:speed*range(.96,1.04),phase:random(),
                    frequency:range(4.5,5.3)/scale,cycle:range(1.35,2.1)};
      bird.userData=flight;
      departures.push(flight);
      start=Math.max(start,now+route.before/flight.speed-crossing);
    }
    // Even a bird taking a longer approach must start outside its visible arc.
    for(const flight of departures) flight.crossing+=start;
    next=start+crossing+range(5.9,11.8);
    // One short exchange per pass, shared even by a flock of four.
    callsLeft=random()<.5?2:3;
    nextCall=start-range(.46,.86);
    first=false;
  }

  function update(camera,time,player){
    if(time>=next) depart(camera,time,player);
    const calling=callsLeft>0 && time>=nextCall;
    if(calling) camera.updateMatrixWorld();
    let caller,closest=Infinity;
    for(const bird of flock.children){
      const {route,crossing,speed,phase,frequency,cycle}=bird.userData;
      if(!route) continue;
      const s=(time-crossing)*speed;
      const edge=Math.min(s+route.before,route.after-s);
      bird.visible=edge>0;
      if(!bird.visible) continue;
      const beat=phase+time*frequency;
      const power=smoothstep(Math.cos(tau*(time/cycle+phase)),-.54,.4);
      wings(bird.geometry,data.swallow,beat,power);
      point(route,s,bird.position);
      bird.position.z-=.012*Math.cos(beat*tau)*power;
      const turn=2*route.bend*s;
      const pitch=Math.atan2(route.grade+2*route.dip*s,Math.hypot(1,turn));
      const yaw=Math.atan2(-route.dx+route.dy*turn,route.dy+route.dx*turn);
      const bank=-Math.atan2(2*route.bend*speed*speed,9.81*Math.hypot(1,turn));
      bird.rotation.set(pitch+.035,bank,yaw,'ZXY');
      const opacity=smoothstep(edge,0,1.95)*smoothstep(bird.position.distanceTo(camera.position),.4,1.6);
      bird.material.uniforms.opacity.value=opacity;
      // Choose the bird closest to its crossing, while it is in frame
      // and has enough flight left to finish the note.
      if(calling && opacity>.6 && route.after-s>speed*.32 && Math.abs(s)<closest){
        const {x,y,z}=probe.copy(bird.position).project(camera);
        if(Math.max(Math.abs(x),Math.abs(y),Math.abs(z))<1){
          caller=bird.position;
          closest=Math.abs(s);
        }
      }
    }
    if(caller){
      callsLeft--;
      nextCall=time+range(.32,.76);
    }
    return caller;
  }
  return {flock,update};
}
