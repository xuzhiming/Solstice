import * as THREE from './lib/three.module.min.js';

// Vertex rows from walk_foliage.blades, including the petiole and tip.
// Short blades also encode sedges. Only the high crowns and the instanced
// tree models use that layout for leaves in this grove.
const broad=[72,16,80,144,30,94,158,45,109,173,59,123,187,135];
const short=[72,21,85,149,37,101,165,55,119,183,135];

export function prepareLeaves(geometry,layer){
  if(layer==='outer')return;
  const p=geometry.attributes.position.array;
  const paint=geometry.attributes.paint.array;
  let pivots;
  for(let i=0;i+short.length*4<=paint.length;i+=4){
    if(paint[i+3]!==72)continue;
    const start=i/4*3;
    const x=p[start],y=p[start+1],z=p[start+2];
    const rows=paint[i+7]===16 ? broad : short;
    if(rows===short && layer!=='trees' && z<4)continue;
    // A boundary between six-metre tiles can cut through a blade. Leave
    // fragments fixed so the two copies of a seam cannot pull apart.
    if(!rows.every((code,j)=>paint[i+j*4+3]===code))continue;
    const end=start+3*rows.length;
    let intact=true;
    for(let k=start+3;k<end;k+=3){
      if(Math.abs(p[k]-x)>.49 || Math.abs(p[k+1]-y)>.49 || Math.abs(p[k+2]-z)>.49 ||
         (layer!=='trees' && (Math.floor(p[k]/6)!==Math.floor(x/6) || Math.floor(p[k+1]/6)!==Math.floor(y/6)))){
        intact=false;
        break;
      }
    }
    if(!intact)continue;
    // Local lever in 1/256 m units and a stable phase shared by the blade.
    pivots??=new Int8Array(paint.length);
    const seed=1+(Math.abs(Math.round((x*17+y*37+z*71)*512))%127);
    for(let k=start,j=i;k<end;k+=3,j+=4){
      pivots[j]=Math.round((p[k]-x)*256);
      pivots[j+1]=Math.round((p[k+1]-y)*256);
      pivots[j+2]=Math.round((p[k+2]-z)*256);
      pivots[j+3]=seed;
    }
    i+=4*(rows.length-1);
  }
  if(pivots)geometry.setAttribute('leaf',new THREE.BufferAttribute(pivots,4));
}

// Both the camera and creek reflection use the same world-space breeze.
export const leafWind=`
attribute vec4 leaf;
uniform float elapsed;
vec3 turnLeaf(vec3 v,vec3 spin){
  vec3 step1=cross(spin,v);
  return v+step1+.5*cross(spin,step1);
}
void sway(inout vec3 p,inout vec3 n,mat3 basis){
  if(leaf.w<.5)return;
  vec3 lever=basis*(leaf.xyz/256.);
  vec3 root=p-lever;
  float along=dot(root,vec3(.87,.48,.19));
  float phase=leaf.w*.04947+along*.67;
  float gust=.71+.29*sin(.68*elapsed-.54*along+.25*root.z);
  float wave=sin(1.83*elapsed-1.21*along+.36*sin(phase));
  float flutter=sin((4.1+.012*leaf.w)*elapsed+phase);
  float roll=sin(2.73*elapsed+phase-.51*root.y);
  float strength=gust*mix(.68,1.,smoothstep(.6,5.,root.z));
  vec3 spin=strength*(vec3(-.48,.87,.23)*(.137*wave+.037*flutter)
                       +vec3(.61,.33,.79)*(.066*roll+.018*flutter));
  p+=turnLeaf(lever,spin)-lever;
  n=turnLeaf(n,spin);
}
`;
