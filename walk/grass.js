// Deterministic clumps of arched blades. Bake these same triangles into the
// woodland in Blender, independent of the fawn's random route.
export function meadowGrass(patches,floor) {
  let seed=3840;
  const random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  const positions=[],colors=[],indices=[],patchesEnd=[];
  for(const [x,y] of patches){
    for(let i=0;i<82;i++){
      const angle=random()*Math.PI*2,r=.61*random()**.67;
      const u=x+r*Math.cos(angle),v=y+r*Math.sin(angle);
      const base=floor(u,v);
      if(base<.068 || Math.abs(floor(u+.055,v)-floor(u-.055,v))>.081 ||
         Math.abs(floor(u,v+.055)-floor(u,v-.055))>.081)continue;
      const size=(.13+.11*random())*(1-.75*r);
      const hue=random();
      const count=6+Math.floor(6*random());
      for(let j=0;j<count;j++){
        const a=angle+2.4*j,dx=Math.cos(a),dy=Math.sin(a);
        const width=.004+.011*random(),lean=size*(.18+.79*random());
        const h=size*(.56+.47*random());
        const start=positions.length/3;
        function vertex(t,side){
          const along=.013+lean*t*t,across=width*side;
          positions.push(u+dx*along-dy*across,v+dy*along+dx*across,
                         base-.026+h*t+.36*lean*Math.sin(Math.PI*t));
          const shade=.43+.71*t;
          colors.push((86+66*hue)*shade,(117+39*hue)*shade,(39+14*hue)*shade,2);
        }
        vertex(0,0);
        vertex(.28,-1);vertex(.28,1);
        vertex(.71,-.57);vertex(.71,.57);
        vertex(1,0);
        for(const k of [0,1,2,2,1,3,2,3,4,4,3,5])indices.push(start+k);
      }
    }
    patchesEnd.push(positions.length/3);
  }
  return {positions,colors,indices,patchesEnd};
}

// Only touch blades in half-metre cells around a hoof, muzzle or grounded
// player. Keep a damped spring alive briefly after each blade is released.
const meadow=[0,.28,.28,.71,.71,1];
const sedge=[0,.2,.2,.2,.46,.46,.46,.74,.74,.74,1];
// Root, three rows and tip from walk_foliage.blades(grass=True). Ignore
// leaves, litter and partial blades cut by a boundary between terrain tiles.
const sedgeCodes=[72,21,85,149,37,101,165,55,119,183,135];
export function grassMotion(){
  const cells=new Map(),moving=new Set();
  const key=(x,y)=>x+512*y;
  function register(positions,paint,changed){
    const profile=paint?sedge:meadow;
    const n=profile.length;
    for(let i=0;i+n<=positions.length/3;){
      if(paint && (paint[i*4+3]!==72 || !sedgeCodes.every((code,j)=>paint[(i+j)*4+3]===code))){
        i++;
        continue;
      }
      const start=i*3,end=start+(n-1)*3;
      i+=n;
      const x=positions[start],y=positions[start+1],z=positions[start+2];
      const dx=positions[end]-x,dy=positions[end+1]-y,h=positions[end+2]-z;
      const span=Math.hypot(dx,dy);
      if(h<.035 || h>.78 || span<.001)continue;
      const u=x+.35*dx,v=y+.35*dy;
      const id=key(Math.floor(2*u),Math.floor(2*v));
      if(!cells.has(id))cells.set(id,[]);
      cells.get(id).push({positions,profile,changed,start,u,v,z,h,dx:dx/span,dy:dy/span});
    }
  }
  function press(x,y,z,radius,force,mouth=false){
    for(let i=Math.floor((x-radius)*2);i<=Math.floor((x+radius)*2);i++){
      for(let j=Math.floor((y-radius)*2);j<=Math.floor((y+radius)*2);j++){
        const cell=cells.get(key(i,j));
        if(!cell)continue;
        for(const blade of cell){
          const height=z-blade.z;
          if(height<-.08 || height>blade.h+.06)continue;
          const r2=((x-blade.u)**2+(y-blade.v)**2)/(radius*radius);
          if(r2>=1)continue;
          const depth=mouth?(blade.h+.06-height)/.125:(.158-height)/.105;
          const load=force*(1-r2)**2*Math.min(1,depth);
          if(load<.005)continue;
          if(!moving.has(blade)){
            const {positions,start,profile}=blade;
            blade.rest=positions.slice(start,start+profile.length*3);
            blade.bend=blade.velocity=blade.load=0;
            moving.add(blade);
          }
          blade.load=Math.max(blade.load,load);
        }
      }
    }
  }
  return {register,update(dt,pose,player){
    for(const p of pose.feet)press(p.x,p.y,p.z,.206,1);
    const m=pose.muzzle;
    if(m)press(m.x,m.y,m.z,.245,.82*pose.grazing,true);
    if(player?.grounded && !player.overview && !player.flying){
      press(player.east,player.north,player.feet,.32,1);
    }
    const steps=Math.max(1,Math.ceil(Math.min(dt,.15)*120)),h=Math.min(dt,.15)/steps;
    for(const blade of moving){
      const {positions,start,profile,rest,dx,dy}=blade;
      for(let k=0;k<steps;k++){
        blade.velocity+=h*(760*(blade.load-blade.bend)-26*blade.velocity);
        blade.bend+=h*blade.velocity;
      }
      if(!blade.load && Math.abs(blade.bend)+Math.abs(blade.velocity)*.03<.002){
        moving.delete(blade);
        blade.rest=null;
        positions.set(rest,start);
        blade.changed(start,profile.length*3);
        continue;
      }
      blade.load=0;
      // Rotate along the blade's own outward lean. The base stays pinned,
      // the tip yields furthest and springs back without stretching.
      for(let j=1;j<profile.length;j++){
        const q=3*j,angle=.34*blade.bend*profile[j];
        const c=Math.cos(angle),s=Math.sin(angle);
        const reach=(rest[q]-rest[0])*dx+(rest[q+1]-rest[1])*dy;
        const rise=rest[q+2]-rest[2];
        const out=reach*(c-1)+rise*s;
        positions[start+q]=rest[q]+out*dx;
        positions[start+q+1]=rest[q+1]+out*dy;
        positions[start+q+2]=rest[2]+Math.max(Math.min(rise,rise*.19),rise*c-reach*s);
      }
      blade.changed(start,profile.length*3);
    }
  }};
}
