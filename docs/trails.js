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
function woodland(from,to){
  const gate=[
    [[-2.95,-3.5]],
    [[-2.52,-5.38],[-2.8,-4.39],[-2.97,-3.54]],
    [[-2.62,-8.28],[-2.44,-7.13],[-2.35,-6.1],[-2.73,-4.71],[-2.97,-3.48]]
  ];
  return [...gate[from],[-3.07,-2.21],[-3.21,-1.26],[-2.94,-.5],[-2.06,.29],[-1.67,1.88],
    [-1.93,3.17],[-1.91,4.25],[-2.21,5.68],[-1.63,7.25],[-1.66,8.52],
    [-2.73,9.08],[-4.29,8.95],[-4.91,8.22],[-4.82,6.43],
    [-4.62,4.94],[-3.86,3.72],[-2.18,3.34],[-1.52,2.1],[-1.69,.44],
    [-2.45,-1.21],[-2.98,-2.26],...gate[to].slice().reverse()];
}

// Follow the shore until the trail clears the roots of the two large trees.
// The two forks on each side pass different stands before rejoining the bank.
const woods={
  west:{
    out:[[-2.84,-9.42],[-3.8,-10.06],[-4.22,-11.07],[-5.81,-11.33],[-7.62,-11.03]],
    forks:[
      [[-8.85,-11.04],[-9.73,-11.53],[-9.84,-12.45],[-9.79,-13.22],[-9.57,-14.03],[-8.74,-14.64],[-7.72,-14.61]],
      [[-9.45,-11.05],[-10.82,-10.72],[-11.79,-9.81],[-12.91,-9.05],[-13.63,-9.64],
       [-13.27,-11.81],[-13.48,-13.56],[-13.21,-15.26],[-13.47,-16.81],[-13.35,-18.01],
       [-12.65,-18.71],[-11.46,-18.45],[-10.56,-17.31],[-9.99,-16.11],[-8.85,-15.56]]
    ],
    back:[[-6.93,-14.37],[-6.03,-13.52],[-5.24,-12.49],[-4.02,-11.97],[-2.69,-11.14],[-2.26,-10.06]]
  },
  east:{
    out:[[3.42,-8.61],[4.05,-9.51],[4.88,-9.91],[5.93,-10.13],[6.81,-10.69],[8.27,-10.6],[9.86,-11.14]],
    forks:[
      [[11.31,-10.76],[12.62,-10.5],[13.46,-11.03],[13.14,-11.98],[11.74,-12.51],[10.16,-12.49]],
      [[11.8,-11.52],[13.61,-11.63],[15.3,-12.17],[16.11,-13.09],[15.42,-14.04],
       [14.04,-15.39],[12.53,-15.76],[10.81,-15.06],[9.36,-13.83]]
    ],
    back:[[8.22,-13.33],[6.78,-12.4],[5.42,-11.65],[4.14,-11.3],[3.05,-11.41],[2.26,-11.12],[1.98,-9.96]]
  }
};
function forestLoop(bank,from,to,fork,reverse){
  const {out,forks,back}=woods[bank];
  const loop=[...out,...forks[fork],...back];
  if(reverse)loop.reverse();
  function approach(i){
    if(i===2)return [[bank==='west'?-2.45:2.42,-8.89]];
    return banks[bank][i+'2'];
  }
  return [...approach(from),...loop,...approach(to).slice().reverse()];
}

// Bend the path sideways while keeping the takeoff and landing tangents fixed.
// Sample the full curve, including between waypoints, against the collision map.
function passable(route,floor){
  for(let d=.36;d<route.length-.36;d+=.08){
    const {position:p,right:r}=route.at(d);
    const h=floor(p.x,p.y);
    if(h<0 || floor.blocked?.(p.x,p.y))return false;
    for(const sign of [-1,1]){
      const x=p.x+sign*.22*r.x,y=p.y+sign*.22*r.y,z=floor(x,y);
      if(z<-.01 || Math.abs(h-z)>.4 || floor.blocked?.(x,y))return false;
      if(floor.blocked?.(p.x+sign*.33*r.x,p.y+sign*.33*r.y))return false;
    }
  }
  return true;
}
function vary(start,middle,end,random,floor,needGrass=false){
  const points=[...start,...middle,...end];
  const shifts=middle.map(()=>random()*2-1);
  for(const scale of [1,.55,.22]){
    const bends=middle.map(([x,y],i)=>{
      const k=i+start.length;
      const [a,b]=points[k-1],[c,d]=points[k+1];
      const width=Math.abs(x)>5 ? .42 : .15;
      const offset=width*scale*shifts[i]/Math.hypot(c-a,d-b);
      return [x+(d-b)*offset,y-(c-a)*offset];
    });
    const route=path([...start,...bends,...end]);
    if(passable(route,floor) && (!needGrass || grazingSpots(route,floor).length))return route;
  }
  // The centreline is the surveyed route through narrow gaps.
  return path(points);
}

function bankPath(bank,from,to,trip,random,floor,needGrass){
  const key=String(Math.min(from,to))+Math.max(from,to);
  let middle;
  if(trip==='upstream'){
    middle=woodland(from,to);
  } else if(trip){
    middle=forestLoop(bank,from,to,trip.fork,trip.reverse);
  } else {
    middle=banks[bank][key].slice();
    if(bank==='east' && key==='12' && random()<.55){
      middle=[...opening].reverse().concat([[2.01,-1.94],[1.94,-2.83],[2.23,-4.18],...middle]);
    }
    if(from>to)middle.reverse();
  }
  return vary(edge(bank,from),middle,edge(bank,to).reverse(),random,floor,needGrass);
}
export function forestFloor({heights,walls,size,origin,step}) {
  const floor=(x,y)=>{
    const u=clamp((x-origin[0])/step,0,size-1.001),v=clamp((y-origin[1])/step,0,size-1.001);
    const i=Math.floor(v)*size+Math.floor(u);
    return .001*lerp(lerp(heights[i],heights[i+1],u%1),
                     lerp(heights[i+size],heights[i+size+1],u%1),v%1);
  };
  if(walls)floor.blocked=(x,y)=>walls[Math.round((y-origin[1])/step)*size+Math.round((x-origin[0])/step)];
  return floor;
}

// Distance is the animation clock for walking. Sampling past and future points
// on the same curve lets the supporting hooves stay planted through a turn.
function path(points) {
  const curve=new CatmullRomCurve3(points.map(([x,y])=>new Vector3(x,y,0)));
  curve.arcLengthDivisions=Math.max(200,points.length*18);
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
function grazingSpots(route,floor){
  const candidates=[];
  for(let d=.67;d<route.length-.72;d+=.06){
    const {position,forward}=route.at(d);
    const nose=position.addScaledVector(forward,.57);
    if(!meadows.some(([x,y])=>Math.hypot(x-nose.x,y-nose.y)<.25))continue;
    const height=back=>floor(nose.x-back*forward.x,nose.y-back*forward.y);
    const reach=height(0)-height(.27);
    if(reach>-.055 && reach<.113 && Math.abs(height(.27)-height(.88))<.16)candidates.push(d);
  }
  return candidates;
}

export function fawnTrail(random=Math.random,floor=()=>0) {
  const range=(a,b)=>lerp(a,b,random());
  let target=Math.floor(random()*3);
  const entry=[
    [[1.07,-2.19],[1.69,-2.65],[2.47,-3.08],[2.53,-3.56]],
    opening.slice(2),
    [...opening.slice(2),[2.54,-5.83],[2.73,-6.89],[2.47,-8.13]]
  ];
  let bank='opening',route=vary(opening.slice(0,2),entry[target],edge('east',target).reverse(),random,floor),d=0;
  const firstTrip=random()<.5?2:3;
  let visits=0,nextTrip=firstTrip,deep=false,walkIn=0;
  const forks={east:Math.floor(random()*2),west:Math.floor(random()*2)};
  const flight=[.81,.73,.69];
  let wait=1.7,rest=Infinity,pace=range(.9,1.03),speed=0,bound=-1;
  let graze=false,restTime=0,air=flight[target];
  const crouch=.25,recovery=.29;
  function nextBank(){
    bank=other(bank);
    const from=target;
    visits++;
    const firstMeal=visits===1;
    target=firstMeal?(from===2?0:2):(from+1+Math.floor(random()*2))%3;
    deep=visits===nextTrip;
    let trip;
    if(deep){
      // Visit both sides early, then interleave forest trips with bank walks.
      if(visits>4 && bank==='west' && random()<.35)trip='upstream';
      else {
        trip={fork:forks[bank],reverse:random()<.5};
        forks[bank]=1-forks[bank];
      }
      nextTrip+=visits===firstTrip ? 1 : 2+Math.floor(random()*2);
    }
    route=bankPath(bank,from,target,trip,random,floor,firstMeal);
    // Walk into the trees. Open up into a canter on the way back.
    if(deep)walkIn=route.length*range(.36,.5);
    d=speed=0;
    pace=deep?range(3.05,3.59):range(.76,1.12);
    const spots=deep?[]:grazingSpots(route,floor);
    const patch=spots.length?spots[Math.floor(random()*spots.length)]:undefined;
    graze=patch!==undefined && (firstMeal || random()<.63);
    rest=graze?patch:!deep && random()<.60?route.length*range(.32,.68):Infinity;
    air=flight[target];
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
        const turn=route.at(d-.44).forward.dot(route.at(d+1.04).forward);
        const clear=smoothstep(d,walkIn,walkIn+2.4)*smoothstep(route.length-d,.65,2.65);
        cruise=lerp(1.05,pace,clear*smoothstep(turn,.12,.91));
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
