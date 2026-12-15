import {Matrix4,Vector3,Quaternion,Euler,MathUtils} from './lib/three.module.min.js';

const {sin,cos,PI}=Math,tau=PI*2;
const {smoothstep,lerp,clamp}=MathUtils;
const X=new Vector3(1,0,0),Z=new Vector3(0,0,1);
const Y=new Vector3(0,1,0);
const stride=.79,canterStride=1.68;
const rotation=(x,y,z)=>new Quaternion().setFromEuler(new Euler(x,y,z,'ZXY'));

// A skin transform maps a joint's bind position onto its target. These same
// matrices are used for the web mesh and baked into the Blender armature.
function place(out,origin,target,q) {
  return out.makeRotationFromQuaternion(q).setPosition(target.clone().sub(origin.clone().applyQuaternion(q)));
}
function aim(matrix,from,to,start,end) {
  const q=new Quaternion().setFromUnitVectors(to.clone().sub(from).normalize(),end.clone().sub(start).normalize());
  return place(matrix,from,start,q);
}

function legSolver(bones,fore,left) {
  const prefix=(left?'L_':'R_')+(fore?'fore_':'hind_');
  const links=['upper','lower','cannon','hoof'].map(part=>bones[prefix+part]);
  const [a,b,c,d]=links.map(j=>j.origin), foot=links[3].tip;
  const lengths=[a.distanceTo(b),b.distanceTo(c),c.distanceTo(d)];
  const [upper,lower,cannon]=lengths;
  const bend=fore?-1:1;
  const angle=b.clone().sub(a).angleTo(d.clone().sub(a));
  const phase=(left?0:.5)+(fore ? .24 : 0);

  // Hoof contacts straddle the neutral pose. During stance the sample point
  // has a constant distance along the path, including on a curved segment.
  // Canter contacts: trailing hind, diagonal pair, leading fore, suspension.
  const canterPhase=(left?.17:0)+(fore?.17:0);
  function strideTarget(state,floor,canter) {
    const length=canter?canterStride:stride;
    const stance=canter?.31:.60;
    const t=(state.d/length+1-(canter?canterPhase:phase))%1;
    const swing=clamp((t-stance)/(1-stance),0,1);
    const reach=state.d+(.5*stance-t)*length;
    function mark(s) {
      const p=state.route.at(s);
      return p.position.addScaledVector(p.forward,foot.y).addScaledVector(p.right,foot.x);
    }
    const toe=mark(reach);
    const startHeight=floor(toe.x,toe.y);
    let arcHeight=startHeight;
    if(swing>0){
      const end=mark(reach+length), progress=smoothstep(swing,0,1);
      arcHeight=lerp(startHeight,floor(end.x,end.y),progress);
      toe.lerp(end,progress);
    }
    const anchor=state.departure.clone().addScaledVector(state.forward,foot.y).addScaledVector(state.right,foot.x);
    toe.lerp(anchor,1-state.walking);
    const lift=sin(PI*swing)*state.walking;
    const x=toe.x,y=toe.y;
    // Hold the supporting hoof on the height grid. Clear small rocks mid-step.
    const clearance=canter?(fore?.149:.123):(fore?.097:.083);
    toe.z=lerp(floor(x,y),arcHeight,lift)+.001+lift*clearance;
    toe.z=Math.max(toe.z,floor(x,y)+lift*.04);
    return {toe,roll:-(canter?1.4:.89)*lift*(1-swing),lift};
  }

  function stepTarget(state,floor) {
    const mix=state.running;
    if(mix===1)return strideTarget(state,floor,true);
    const walk=strideTarget(state,floor,false);
    if(!mix)return walk;
    const run=strideTarget(state,floor,true);
    const toe=walk.toe.lerp(run.toe,mix);
    toe.z=Math.max(toe.z,floor(toe.x,toe.y)+.001);
    return {toe,roll:lerp(walk.roll,run.roll,mix),lift:lerp(walk.lift,run.lift,mix)};
  }

  function solve(body,toe,roll,flex) {
    const joint=a.clone().applyMatrix4(body);
    const pitch=new Quaternion().setFromAxisAngle(X,roll);
    const ankle=d.clone().sub(foot).applyQuaternion(pitch).add(toe);
    const axis=ankle.clone().sub(joint).normalize();
    const pole=Y.clone().addScaledVector(axis,-axis.y).normalize().multiplyScalar(bend);
    const distance=clamp(ankle.distanceTo(joint),fore ? .39 : .435,upper+lower+cannon-.003);
    // Slide the scapula/hip with the stride at maximum reach, never stretch a bone.
    joint.copy(ankle).addScaledVector(axis,-distance);
    const reach=(distance**2+upper**2-(lower+cannon-.001)**2)/(2*distance*upper);
    const opening=Math.min(angle+flex,Math.acos(clamp(reach,-1,1)));
    const knee=joint.clone().addScaledVector(axis,upper*cos(opening)).addScaledVector(pole,upper*sin(opening));
    const lowerAxis=ankle.clone().sub(knee);
    const span=lowerAxis.length();
    lowerAxis.normalize();
    const otherPole=Y.clone().addScaledVector(lowerAxis,-lowerAxis.y).normalize().multiplyScalar(-bend);
    const along=(span*span+lower*lower-cannon*cannon)/(2*span);
    const hock=knee.clone().addScaledVector(lowerAxis,along)
        .addScaledVector(otherPole,Math.sqrt(Math.max(0,lower*lower-along*along)));
    aim(links[0].matrix,a,b,joint,knee);
    aim(links[1].matrix,b,c,knee,hock);
    aim(links[2].matrix,c,d,hock,ankle);
    place(links[3].matrix,foot,toe,pitch);
  }
  return {foot,fore,left,stepTarget,solve};
}

export function animateFawn(joints,matrices,floor) {
  const bones={};
  joints.forEach(([name,start,end],i)=>{
    bones[name]={matrix:matrices[i],origin:new Vector3(...start),tip:new Vector3(...end)};
  });
  const legs=[true,false].flatMap(fore=>[true,false].map(left=>legSolver(bones,fore,left)));
  function rotate(name,parent,x,y,z) {
    const {matrix,origin}=bones[name];
    place(matrix,origin,origin,rotation(x,y,z)).premultiply(bones[parent].matrix);
  }
  function levels(pos,state) {
    const height=(along,side)=>floor(pos.x+along*state.forward.x+side*state.right.x,
                                    pos.y+along*state.forward.y+side*state.right.y);
    function pad(d){
      return (height(d,-.09)+height(d,.09)+height(d+.09,0)+height(d-.09,0))*.25;
    }
    return [pad(.295),pad(-.30)];
  }
  let look=0,base,slope,airborne=false;
  return (state,time,observer,dt=1/30)=>{
    const {leap:u,compress,walking,position,angle,running,grazing}=state;
    const walk=walking*(1-running),canter=state.d/canterStride*tau;
    const air=sin(PI*u),beat=state.d/stride*tau;
    const onGround=levels(state.departure,state);
    const arrival=u>0?levels(state.landing,state):onGround;
    const front=lerp(onGround[0],arrival[0],u),back=lerp(onGround[1],arrival[1],u);
    const follow=1-Math.exp(-dt*14);
    const h=(front+back)*.5, grade=clamp(Math.atan2(front-back,.6),-.33,.33);
    base=lerp(base??h,h,follow);
    slope=lerp(slope??grade,grade,follow);
    const ground=base;
    const lift=.5*9.81*state.air**2*u*(1-u);
    const bob=.014*cos(2*beat-.4)*walk+.004*sin(2.56*time)+.044*cos(canter+1.04)*running;
    // Graze with the front hooves planted. Shift the shoulders over the
    // forelegs and follow the height of the grass just ahead of the chest.
    const nibble=.5+.5*sin(5.8*time+.8*sin(3.45*time));
    const feedHeight=grazing?floor(position.x+.57*state.forward.x,position.y+.57*state.forward.y):0;
    const drop=grazing*clamp(.071+front-feedHeight-.026*nibble,0,.116);
    const center=bones.spine.origin.clone();
    center.y=0;
    const shift=new Vector3(.017*sin(beat)*walk,.036*grazing,lift-.089*compress+bob-.007-.019*walking-.51*drop);
    const pitch=slope*(1-air)+.285*sin(tau*u)+.022*sin(beat*2)*walk+.066*sin(canter)*running-1.6*drop;
    const body=place(bones.spine.matrix,center,center.clone().add(shift),
        rotation(pitch,.033*cos(beat)*walk,.027*sin(beat)*walk));

    // Listen during rests and occasionally dip the muzzle between steps.
    const rest=(1-walking)*(1-air);
    let gaze=.25*sin(.97*time)+.14*sin(1.84*time);
    if(observer){
      const delta=observer.clone().sub(position);
      const yaw=Math.atan2(-delta.dot(state.right),delta.dot(state.forward));
      const interest=(1-smoothstep(delta.length(),3,11))*(1-smoothstep(Math.abs(yaw),1.5,2.6));
      gaze=lerp(gaze,clamp(yaw,-.88,.88),interest);
    }
    look=lerp(look,gaze*(.25+.75*rest),1-Math.exp(-dt*4));
    const dip=rest*.52*smoothstep(-cos(1.46*time),.0,.95);
    const sweep=.19*sin(1.51*time)+.05*sin(3.17*time);
    const neck=.052*cos(beat*2+.7)*walk-.16*air-.57*dip-.35*pitch-running*(.25+.07*sin(canter));
    const head=-.10*air-.48*dip+.043*sin(time*2.2)-.38*pitch;
    // The poll opens as the neck folds down, keeping the nose below the eyes.
    const flex=lerp(neck,-2.19-pitch+.085*nibble,grazing),turn=lerp(.46*look,sweep,grazing);
    rotate('withers','spine',.46*flex,0,.5*turn);
    rotate('neck','spine',flex,0,turn);
    // Stretch forward from the shoulder as the head descends.
    const baseNeck=bones.neck.matrix;
    baseNeck.setPosition(new Vector3().setFromMatrixPosition(baseNeck)
        .addScaledVector(new Vector3(0,.119,.024),grazing));
    rotate('head','neck',lerp(head,.84+.041*sin(time*9.7),grazing),
           .045*sin(time*1.86),lerp(.54*look,.06*sin(time*2.5),grazing));
    let muzzle=null;
    if(grazing>0){
      // A lateral nibble can reach a higher tussock than the centre sample.
      const nose=new Vector3(0,.719,.936).applyMatrix4(bones.head.matrix);
      const at=position.clone().addScaledVector(state.right,nose.x).addScaledVector(state.forward,nose.y);
      const raise=grazing*Math.max(0,floor(at.x,at.y)+.044-ground-nose.z);
      for(const joint of [bones.neck,bones.head])joint.matrix.elements[14]+=raise;
      muzzle=at;
      muzzle.z=ground+nose.z+raise;
    }
    for(const [s,side] of [[-1,'L'],[1,'R']]){
      const flick=smoothstep(cos(time*2.08+s*2.34),.917,1);
      rotate(side+'_ear','head',.22*flick+.26*air,s*(.12*flick+.04*sin(4*time)),s*.43*flick);
    }
    rotate('tail','spine',-.13-.55*air-.18*sin(beat)*walk-.14*running,.095*sin(4.4*time),.25*sin(6*time));
    const feet=[];
    const flying=u>0 && u<1;
    const landing=airborne && u===1;
    airborne=flying;
    let strike=null,contacts=0;
    for(const leg of legs){
      const step=leg.stepTarget(state,floor);
      const toe=step.toe.clone().sub(state.departure);
      toe.z-=ground;
      toe.applyAxisAngle(Z,-angle);
      if(u>0){
        const at=position.clone().addScaledVector(state.right,leg.foot.x).addScaledVector(state.forward,leg.foot.y);
        const land=at.clone().sub(position).add(state.landing);
        const stagger=leg.left ? .045 : -.045;
        const reach=leg.fore ? -.15+.56*smoothstep(u,.49,.88) : -.39+.51*smoothstep(u,.45,.98);
        toe.set(leg.foot.x,leg.foot.y+(reach+stagger)*air,
                lerp(step.toe.z,floor(land.x,land.y)+.001,u)-ground+lift+air*(leg.fore ? .197-.151*smoothstep(u,.45,.78) : .047-.08*cos(PI*u)));
        step.roll=-(leg.fore?1.48-1.23*smoothstep(u,.48,.81):.85)*air;
      }
      leg.solve(body,toe,step.roll,.23*compress+.17*air+.14*step.lift+.19*drop);
      const world=position.clone().addScaledVector(state.right,toe.x).addScaledVector(state.forward,toe.y);
      world.z=toe.z+ground;
      feet.push(world);
      // Arm each hoof only after a real swing. Two thresholds prevent a
      // second hit when the walk and canter overlap during acceleration.
      if(flying || walking<.12)leg.raised=false;
      else if(step.lift>.24)leg.raised=true;
      else if(leg.raised && step.lift<.055){
        leg.raised=false;
        contacts++;
        if(!strike)strike=world.clone();
        else strike.lerp(world,1/contacts);
      }
    }
    // The diagonal pair in a canter shares one beat. Give a jump a single
    // heavier impact centred between the forefeet on the opposite bank.
    if(landing)strike=feet[0].clone().lerp(feet[1],.5);
    const force=landing?1.36:lerp(.67,1,running)*(.6+.4*walking)*(contacts>1?1.12:1);
    const hoofbeat=strike?{position:strike,force,running,landing}:null;
    return {feet,ground,lift,hoofbeat,muzzle,grazing};
  };
}
