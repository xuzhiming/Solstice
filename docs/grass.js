// Deterministic clumps of arched blades. Bake these same triangles into the
// woodland in Blender, independent of the fawn's random route.
export function meadowGrass(patches,floor) {
  let seed=3840;
  const random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  const positions=[],colors=[],indices=[];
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
  }
  return {positions,colors,indices};
}
