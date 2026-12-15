import {CatmullRomCurve3,Vector3,MathUtils} from './lib/three.module.min.js';

const {clamp,smoothstep,lerp}=MathUtils;

// North to south. The outward tangent at either end of a crossing also
// determines the first and last few steps along the bank, in both directions.
const crossings=[
  {east:[1.61,-3.76],west:[-2.05,-3.95]},
  {east:[1.62,-5.32],west:[-1.62,-5.75]},
  {east:[1.35,-8.55],west:[-1.57,-8.66]}
];
const other=bank=>bank==='west'?'east':'west';
const point=(bank,i)=>new Vector3(...crossings[i][bank],0);
function edge(bank,i) {
  const p=point(bank,i),v=p.clone().sub(point(other(bank),i)).normalize();
  return [p.toArray(),p.addScaledVector(v,.44).toArray()];
}
const opening=[[1.74,-1.47],[1.21,-1.66],[1.07,-2.37],[1.57,-3.32],[2.04,-4.24],[2.15,-4.87]];
const banks={
  west:{
    '01':[[-2.73,-4.23],[-2.57,-5.02],[-2.53,-5.57]],
    '02':[[-2.71,-4.37],[-2.42,-5.49],[-2.18,-6.61],[-2.16,-7.45],[-2.49,-8.12]],
    '12':[[-2.43,-6.26],[-2.37,-7.24],[-2.47,-8.14]]
  },
  east:{
    '01':[[2.31,-4.06],[2.39,-4.69],[2.37,-5.13]],
    '02':[[2.31,-4.24],[2.53,-5.35],[2.82,-6.56],[2.68,-7.86]],
    '12':[[2.46,-5.62],[2.66,-6.36],[2.5,-7.33],[2.4,-8.07]]
  }
};

// A narrow gap between two buttresses opens into a loop around the stand of
// trees upstream. Walk through the gap on different lines going out and back.
function woodland(from,to,offset){
  const gate=[
    [[-2.95,-3.5]],
    [[-2.52,-5.38],[-2.8,-4.39],[-2.97,-3.54]],
    [[-2.62,-8.28],[-2.44,-7.13],[-2.35,-6.1],[-2.73,-4.71],[-2.97,-3.48]]
  ];
  return [...gate[from],[-3.18,-2.21],[-3.21,-1.26],[-2.94,-.5],[-2.06,.29],[-1.67,1.88],
    [-1.93,3.17],[-1.91,4.25],[-2.21,5.68],[-1.79,7.25],[-1.83,8.52],
    [-2.73,9.08+offset],[-4.29,8.95+offset],[-4.91,8.22],[-4.82,6.43],
    [-4.62,4.94],[-3.86,3.72],[-2.18,3.34],[-1.52,2.1],[-1.69,.44],
    [-2.45,-1.21],[-2.82,-2.26],...gate[to].slice().reverse()];
}

function bankPath(bank,from,to,deep,random){
  const a=Math.min(from,to),b=Math.max(from,to);
  const key=String(a)+b;
  let middle;
  if(deep)middle=woodland(from,to,random()*.24-.12);
  else {
    const shift=(random()-.5)*.26;
    middle=banks[bank][key].map(([x,y])=>[x+shift,y]);
    if(bank==='east' && key==='12' && random()<.55){
      middle=[...opening].reverse().concat([[2.01,-1.94],[1.94,-2.83],[2.23,-4.18],...middle]);
    }
    if(from>to)middle.reverse();
  }
  return path([...edge(bank,from),...middle,...edge(bank,to).reverse()]);
}
export function forestFloor({heights,size,origin,step}) {
  return (x,y)=>{
    const u=clamp((x-origin[0])/step,0,size-1.001),v=clamp((y-origin[1])/step,0,size-1.001);
    const i=Math.floor(v)*size+Math.floor(u);
    return .001*lerp(lerp(heights[i],heights[i+1],u%1),
                     lerp(heights[i+size],heights[i+size+1],u%1),v%1);
  };
}

// Distance is the animation clock for walking. Sampling past and future points
// on the same curve lets the supporting hooves stay planted through a turn.
function path(points) {
  const curve=new CatmullRomCurve3(points.map(([x,y])=>new Vector3(x,y,0)));
  const length=curve.getLength();
  function at(d) {
    const u=clamp(d/length,0,1);
    const position=curve.getPointAt(u);
    // Keep the tangent symmetric at the ends so the jump and the next
    // route agree on the landing heading.
    const span=Math.max(.0001,Math.min(.18/length,u,1-u));
    const forward=curve.getPointAt(Math.min(1,u+span)).sub(curve.getPointAt(Math.max(0,u-span))).normalize();
    position.addScaledVector(forward,d-u*length);
    const right=new Vector3(forward.y,-forward.x,0);
    return {position,forward,right,angle:Math.atan2(-forward.x,forward.y)};
  }
  return {length,at};
}

// The same positions seed the grass meshes in Blender and the browser.
export const meadows=[[-2.34,-7.23],[-2.44,-5.27],[2.65,-6.95],[2.31,-4.43],[1.92,-2.67]];
function grazingStop(route,random,floor){
  const candidates=[];
  for(let d=.67;d<route.length-.72;d+=.06){
    const {position,forward}=route.at(d);
    const nose=position.addScaledVector(forward,.57);
    if(!meadows.some(([x,y])=>Math.hypot(x-nose.x,y-nose.y)<.25))continue;
    const height=back=>floor(nose.x-back*forward.x,nose.y-back*forward.y);
    const reach=height(0)-height(.27);
    if(reach>-.055 && reach<.113 && Math.abs(height(.27)-height(.88))<.16)candidates.push(d);
  }
  return candidates[Math.floor(random()*candidates.length)];
}

export function fawnTrail(random=Math.random,floor=()=>0) {
  const range=(a,b)=>lerp(a,b,random());
  let bank='opening',route=path([...opening,...edge('east',1).reverse()]),d=0;
  let target=1,visits=0,nextTrip=2,deep=false;
  let wait=1.7,rest=Infinity,pace=range(.9,1.03),speed=0,bound=-1;
  let graze=false,restTime=0,air=.73;
  const crouch=.25,recovery=.29;
  function nextBank(){
    bank=bank==='west'?'east':'west';
    const from=target;
    if(bank==='west')visits++;
    deep=bank==='west' && visits===nextTrip;
    if(deep)nextTrip+=random()<.5?2:3;
    const firstMeal=bank==='west' && visits===1;
    const next=(from+1+(random()<.5?0:1))%3;
    target=firstMeal?2:next;
    route=bankPath(bank,from,target,deep,random);
    d=speed=0;
    pace=deep?range(3.05,3.59):range(.76,1.12);
    const patch=!deep?grazingStop(route,random,floor):undefined;
    graze=patch!==undefined && (firstMeal || random()<.63);
    rest=graze?patch:!deep && random()<.60?route.length*range(.32,.68):Infinity;
    air=[.81,.73,.69][target];
  }
  function advance(dt,observer) {
    if(bound>=0) {
      bound+=dt;
      if(bound>=crouch+air+recovery) {
        bound=-1;
        nextBank();
      }
    } else if(wait>0) {
      restTime+=dt;
      // Lift the head before walking away if a visitor comes very close.
      if(graze && observer && observer.distanceTo(route.at(d).position)<2.32)wait=Math.min(wait,.94);
      wait=Math.max(0,wait-dt);
    } else {
      const stop=Math.min(rest,route.length);
      const p=route.at(d);
      const alert=observer && observer.distanceTo(p.position)<2.9;
      let cruise=pace*(alert && !deep?1.36:1);
      if(deep){
        const turn=p.forward.dot(route.at(d+.94).forward);
        const clear=smoothstep(Math.min(d,route.length-d),.65,2.65);
        cruise=lerp(1.05,pace,clear*smoothstep(turn,.25,.95));
      }
      const desired=Math.min(cruise,Math.sqrt(Math.max(0,4.4*(stop-d))));
      speed+=clamp(desired-speed,-dt*4.6,dt*2.9);
      d=Math.min(stop,d+dt*speed);
      if(stop-d<.0001) {
        speed=0;
        d=stop;
        if(stop===rest){
          wait=graze?range(4.3,7.1):range(1.6,3.6);
          restTime=0;
          rest=Infinity;
        } else bound=0;
      }
    }
  }
  return (dt,observer)=>{
    while(dt>0){
      const step=Math.min(dt,1/60);
      advance(step,observer);
      dt-=step;
    }
    const pose=route.at(d);
    const leap=bound<0?0:clamp((bound-crouch)/air,0,1);
    const landing=point(other(bank),target);
    const departure=pose.position.clone();
    if(bound>=0)pose.position.lerp(landing,leap);
    const compress=bound<0 ? 0 : bound<crouch ?
      Math.sin(Math.PI*bound/crouch)**2 : Math.sin(Math.PI*clamp((bound-crouch-air)/recovery,0,1))**2;
    const grazing=graze?smoothstep(restTime,.18,1.34)*smoothstep(wait,.14,1.12):0;
    return {...pose,route,d,bank,deep,walking:smoothstep(speed,0,Math.min(pace,.98)*.95),
            running:smoothstep(speed,1.25,2.6),grazing,leap,air,compress,departure,landing,waiting:wait>0};
  };
}
