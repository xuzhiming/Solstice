import * as THREE from './lib/three.module.min.js';
import {animateFawn} from './gait.js?v=4';
import {meadowGrass} from './grass.js?v=2';
import {forestFloor,fawnTrail,meadows} from './trails.js?v=3';

// Same Z-up axes as the grove. The Blender exporter splits UV seams and stores
// the four strongest normalized bone weights for each vertex.
export async function loadFawn() {
  const [response,coat]=await Promise.all([
    fetch('./fawn.bin?v=2'), new THREE.TextureLoader().loadAsync('./fawn.webp?v=1')
  ]);
  if(!response.ok)throw new Error('无法加载小鹿模型');
  const bytes=new Uint8Array(await new Response(response.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
  const separator=bytes.indexOf(10);
  const {joints,count,indices}=JSON.parse(new TextDecoder().decode(bytes.subarray(0,separator)));
  const buffer=bytes.buffer.slice(separator+1);
  let offset=0;
  function take(Type,n) {
    const result=new Type(buffer,offset,n);
    offset+=result.byteLength;
    return result;
  }
  const geometry=new THREE.BufferGeometry();
  geometry.setAttribute('position',new THREE.BufferAttribute(Float32Array.from(take(Int16Array,count*3),v=>v*.0001),3));
  geometry.setAttribute('uv',new THREE.BufferAttribute(take(Uint16Array,count*2),2,true));
  geometry.setIndex(new THREE.BufferAttribute(take(Uint16Array,indices),1));
  geometry.setAttribute('normal',new THREE.BufferAttribute(take(Int8Array,count*3),3,true));
  geometry.setAttribute('bone',new THREE.BufferAttribute(take(Uint8Array,count*4),4));
  geometry.setAttribute('influence',new THREE.BufferAttribute(take(Uint8Array,count*4),4,true));
  if(offset!==buffer.byteLength) throw new Error('小鹿网格长度不匹配');
  geometry.boundingSphere=new THREE.Sphere(new THREE.Vector3(0,0,.78),1.55);
  coat.anisotropy=4;
  return {geometry,coat,joints};
}

const vertex=`
attribute vec4 bone, influence;
uniform mat4 pose[JOINTS];
varying vec2 tex;
varying vec3 point, surface;
void main() {
  ivec4 id=ivec4(bone);
  mat4 skin=pose[id.x]*influence.x+pose[id.y]*influence.y+
            pose[id.z]*influence.z+pose[id.w]*influence.w;
  vec4 p=modelMatrix*skin*vec4(position,1.);
  point=p.xyz;
  tex=uv;
  surface=mat3(modelMatrix)*mat3(skin)*normal;
  gl_Position=projectionMatrix*viewMatrix*p;
}`;

// Match the existing display-space forest shader. Keep the pale muzzle,
// flank spots and dark eyelids readable in the red light beneath the canopy.
const fragment=`
varying vec2 tex;
varying vec3 point, surface;
uniform sampler2D coat;
void main(){
  vec3 n=normalize(surface),v=normalize(cameraPosition-point);
  vec3 light=sun-point;
  float sunward=max(0.,dot(n,normalize(light)));
  float lamp=clamp(21./(dot(light,light)+3.),.16,1.);
  float skyward=max(0.,dot(n,normalize(vec3(-.48,-.52,1.))));
  float rim=pow(1.-abs(dot(n,v)),3.);
  float dapple=smoothstep(.23,.78,textureField(point*vec3(.91,.77,1.25)));
  vec3 fur=texture2D(coat,tex).rgb;
  vec3 indirect=vec3(.48,.34,.43)+vec3(.31,.26,.25)*(.5+.5*n.z);
  vec3 key=vec3(.33,.25,.16)*skyward*(.5+.72*dapple);
  vec3 color=fur*(indirect+key+vec3(1.,.50,.18)*sunward*lamp);
  color+=vec3(1.,.48,.25)*(.045*skyward+.47*rim*(.28+sunward+lamp));
  float dist=distance(cameraPosition,point);
  float fog=smoothstep(4.,29.+31.*smoothstep(5.,23.,cameraPosition.z),dist);
  color=mix(color,vec3(.59,.222,.302),fog*.94);
  gl_FragColor=vec4(color,1.);
}`;

export function grazingPatches(data,shader) {
  const {positions,colors,indices}=meadowGrass(meadows,forestFloor(data));
  const geometry=new THREE.BufferGeometry();
  geometry.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
  geometry.setAttribute('paint',new THREE.Uint8BufferAttribute(colors,4,true));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return new THREE.Mesh(geometry,shader);
}

export function makeFawn(data,shared,uniforms) {
  const {geometry,coat,joints}=data.fawn;
  const matrices=joints.map(()=>new THREE.Matrix4());
  const material=new THREE.ShaderMaterial({
    uniforms:{pose:{value:matrices},coat:{value:coat}},
    defines:{JOINTS:joints.length},vertexShader:vertex,fragmentShader:shared+fragment
  });
  const mesh=new THREE.Mesh(geometry,material);
  mesh.name='Sika fawn';
  mesh.layers.enable(2);
  const floor=forestFloor(data);
  const pose=animateFawn(joints,matrices,floor);
  const travel=fawnTrail(Math.random,floor);
  let last=0;
  function update(time,observer) {
    const dt=Math.max(0,time-last);
    const state=travel(dt,observer);
    last=time;
    const movement=pose(state,time,observer,dt);
    const {feet,ground,lift}=movement;
    mesh.rotation.z=state.angle;
    mesh.position.copy(state.position);
    mesh.position.z=ground;
    uniforms.fawnShadow.value.set(mesh.position.x,mesh.position.y,ground,lift);
    uniforms.fawnAxis.value.copy(state.forward);
    feet.forEach((foot,i)=>uniforms.hooves.value[i].copy(foot));
    return movement;
  }
  return {mesh,update};
}
