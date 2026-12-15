import {forestBirds,loadSwallow} from './birds.js?v=13';
import {loadFawn,makeFawn,grazingPatches} from './fawn.js?v=4';
import {grassMotion} from './grass.js?v=2';
import {makeStream,streamTile} from './water.js?v=14';
import {prepareLeaves,leafWind} from './wind.js?v=1';
import * as THREE from './lib/three.module.min.js';

export async function readScene(onProgress) {
  const [response,swallow,fawn] = await Promise.all([fetch('./grove.bin.gz?v=13'),loadSwallow(),loadFawn()]);
  if (!response.ok) throw new Error('场景数据未找到');
  const total=Number(response.headers.get('content-length'));
  let received=0;
  const stream=response.body.pipeThrough(new TransformStream({
    transform(chunk,controller) {
      received+=chunk.byteLength;
      onProgress(received,total);
      controller.enqueue(chunk);
    }
  }));
  const bytes = new Uint8Array(await new Response(stream.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
  const end = bytes.indexOf(10);
  const meta = JSON.parse(new TextDecoder().decode(bytes.subarray(0,end)));
  const buffer = bytes.buffer.slice(end+1);
  let offset = 0;
  function take(Type, count) {
    const values = new Type(buffer, offset, count);
    offset += values.byteLength;
    return values;
  }
  const tiles = meta.chunks.map(([count, length, layer, placements]) => {
    const geometry = new THREE.BufferGeometry();
    const points = Float32Array.from(take(Int16Array,count*3), value => value/512);
    geometry.setAttribute('position',new THREE.BufferAttribute(points,3));
    geometry.setAttribute('normal',new THREE.BufferAttribute(take(Int8Array,count*3),3,true));
    geometry.setAttribute('paint',new THREE.BufferAttribute(take(Uint8Array,count*4),4,true));
    offset = (offset+3) & ~3;
    geometry.setIndex(new THREE.BufferAttribute(take(count<65536?Uint16Array:Uint32Array,length),1));
    prepareLeaves(geometry,layer);
    geometry.computeBoundingSphere();
    return {geometry,layer,placements};
  });
  const heights = take(Int16Array,meta.size**2);
  const walls = take(Uint8Array,meta.size**2);
  if (offset !== buffer.byteLength) throw new Error('场景数据长度不匹配');
  return {tiles,heights,walls,swallow,fawn,...meta};
}

const vertex = leafWind+`
attribute vec4 paint;
varying vec4 pigment;
varying vec2 blade;
varying vec3 world;
varying vec3 facing;
void main() {
  pigment = paint;
  float code = floor(paint.w*255.+.5)-8.;
  blade = vec2(0.,-1.);
  if (code>=0.) {
    blade = vec2(floor(code/64.)-1.,mod(code,64.)/63.);
    pigment.w = 2./255.;
  }
  mat4 transform = modelMatrix;
  #ifdef USE_INSTANCING
    transform *= instanceMatrix;
  #endif
  world = (transform * vec4(position,1.)).xyz;
  facing = mat3(transform)*normal;
  if (abs(paint.w*255.-5.) < .1) {
    world.xy += .12 * vec2(sin(elapsed*.6+position.x*7.),cos(elapsed*.43+position.y*5.));
    world.z += .15 * sin(position.z*3.+elapsed*.9);
  }
  // Project the original plate and grain in rest space so they move with
  // the blade instead of sliding across it or flickering at depth edges.
  vec3 bent=world;
  sway(bent,facing,mat3(transform));
  gl_Position = projectionMatrix * viewMatrix * vec4(bent,1.);
}`;

const shared = `
uniform float elapsed;
const vec3 sun = vec3(-.12,3.,4.05);
float hash(vec3 point) {
  point = fract(point*.1031);
  point += dot(point,point.yzx+33.33);
  return fract((point.x+point.y)*point.z);
}
float noise3(vec3 point) {
  vec3 cell=floor(point), blend=fract(point);
  blend=blend*blend*(3.-2.*blend);
  vec3 side=vec3(1.,0.,0.);
  return mix(mix(mix(hash(cell),hash(cell+side.xyz),blend.x),
                 mix(hash(cell+side.yxz),hash(cell+side.xyz+side.yxz),blend.x),blend.y),
             mix(mix(hash(cell+side.zyx),hash(cell+side.zyx+side.xyz),blend.x),
                 mix(hash(cell+side.zyx+side.yxz),hash(cell+1.),blend.x),blend.y),blend.z);
}
float textureField(vec3 point) {
  return .54*noise3(point)+.29*noise3(point*2.21)+.17*noise3(point*5.43);
}
vec3 sky(vec3 ray) {
  vec3 dusk=mix(vec3(.77,.315,.337),vec3(.17,.062,.167),smoothstep(.01,.87,ray.z));
  float sunward=pow(max(0.,dot(ray,normalize(vec3(-.7,.77,.33)))),15.);
  return dusk + vec3(.49,.27,.088)*sunward + .113*(textureField(ray*5.)-.51);
}
`;

const fragment = shared+`
varying vec4 pigment;
varying vec2 blade;
varying vec3 world;
varying vec3 facing;
uniform sampler2D reference;
uniform sampler2D depths;
uniform mat4 original;
uniform float overview;
uniform vec4 fawnShadow;
uniform vec2 fawnAxis;
uniform vec3 hooves[4];

vec3 corona(vec3 normal,vec3 eye) {
  vec3 field=world-sun;
  float cloud=textureField(field*2.2+vec3(0,0,elapsed*.024));
  float rim=pow(1.-clamp(dot(normal,eye),0.,1.),3.);
  float ridge=textureField(field*4.7+cloud*1.45);
  float crest=smoothstep(.12,1.,normal.z);
  float island=smoothstep(.33,.95,dot(normal,normalize(vec3(.61,-.83,.15))));
  float gold=smoothstep(.655,.73,ridge+.19*crest+.108*island+.105*rim);
  vec3 red=mix(vec3(.72,.032,.102),vec3(1.25,.24,.049),cloud+.14*normal.z);
  return red+vec3(.52,.34,.064)*crest+vec3(.6,.52,.18)*rim+vec3(.76,.82,.52)*gold;
}

void main(){
  vec3 eye=normalize(cameraPosition-world);
  vec3 normal=normalize(facing+vec3(.00001));
  if (dot(normal,eye)<0.) normal=-normal;
  float kind=floor(pigment.w*255.+.5);
  float distanceToEye=distance(cameraPosition,world);
  vec3 toward=sun-world;
  float toSun=length(toward);
  float light=dot(normal,normalize(toward));
  float rim=pow(1.-clamp(dot(normal,eye),0.,1.),2.);
  vec3 base=pigment.rgb;
  float coarse=textureField(world*1.8);
  float grain=textureField(world*(kind==1.?vec3(22.,22.,2.1):vec3(11.,11.,11.))+coarse*2.4);
  float speck=hash(floor(world*183.));
  vec3 tint=vec3(1.03,.83,.97);
  float up=normal.z*.5+.5;
  float shade=.41+.32*up+.26*max(light,0.);
  float bark=kind==1.?1.18:.69;
  base*=clamp(1.+(coarse-.53)*1.21+(grain-.51)*bark+(speck-.5)*.14,.3,1.9);
  vec3 color=shade*base*tint;
  float lamp=12./(toSun*toSun+3.);
  float dapple=smoothstep(.39,.73,textureField(world*vec3(.89,.74,1.4)));
  vec3 ember=vec3(1.,.29,.07);
  color+=ember*lamp*(.081+.63*max(light,0.)+rim*.44)*(.24+1.28*dapple);
  float gaps=pow(dapple,4.)*(.2+.8*up);
  color+=vec3(.62,.182,.031)*gaps*(.24+.8*lamp);
  if (kind==2.) {
    color+=base*vec3(.43,.11,.054)*dapple;
    color+=ember*(.036+.5*lamp)*dapple;
    if (blade.y>=0.) {
      float edge=abs(blade.x);
      float midrib=1.-smoothstep(.008,.046,edge);
      float fork=fract(blade.y*7.-edge*(.87+.48*blade.y));
      float veins=(1.-smoothstep(.01,.065,abs(fork-.5)))*(1.-edge);
      float detail=(1.-smoothstep(.65,3.7,distanceToEye))*(1.-blade.y*.62);
      color+=vec3(.21,.125,.035)*(midrib+.42*veins)*detail;
      color+=base*vec3(.36,.19,.08)*max(-light,0.)*(.24+dapple);
    }
  }
  if (kind==0. && abs(world.x)<2.6) {
    float wet=1.-smoothstep(.015,.122,world.z+.05*(grain-.5));
    color*=1.-.26*wet;
    color+=vec3(.13,.071,.043)*wet*rim*max(light,0.);
  }
  if (kind==4.) color=corona(normal,eye);
  float aerial=smoothstep(5.,23.,cameraPosition.z);
  float fog=smoothstep(5.,29.+aerial*31.,distanceToEye+coarse*1.8);
  float high=smoothstep(1.,10.,world.z);
  vec3 mist=mix(vec3(.59,.222,.302),vec3(.39,.125,.213),high);
  mist+=.082*(coarse-.5)+vec3(.24,.12,.07)*high*dapple;
  if (kind!=4.) color=mix(color,mist,fog*.96);
  color=mix(color,sky(-eye),smoothstep(23.+aerial*10.,40.+aerial*12.,distanceToEye));
  vec3 source=sun-cameraPosition;
  float along=dot(source,-eye);
  float radius=length(source+eye*along);
  float glow=smoothstep(-5.,.1,distanceToEye-along)*step(0.,along);
  color+=vec3(.5,.165,.044)*glow*exp(-.092*radius*radius);
  if(kind==5.) color=vec3(1.,.59,.19)*(.89+.18*sin(elapsed*2.+world.y*13.));
  vec4 clip=original*vec4(world,1.);
  vec3 projected=clip.xyz/clip.w*.5+.5;
  if(clip.w>0. && all(greaterThan(projected.xy,vec2(0.))) && all(lessThan(projected.xy,vec2(1.)))) {
    float diff=abs(texture2D(depths,projected.xy).r-projected.z)*clip.w*clip.w/.1;
    vec2 border=min(projected.xy,1.-projected.xy);
    float weight=(1.-smoothstep(.015,.095,diff))*smoothstep(0.,.045,min(border.x,border.y));
    float nearFade=smoothstep(1.4,5.,distanceToEye);
    float viewFade=smoothstep(.18,.98,dot(eye,normalize(vec3(0.,-22.,3.6)-world)));
    viewFade*=(1.-aerial)*(1.-smoothstep(5.,14.,length(cameraPosition.xy-vec2(0.,-7.))));
    float amount=.68;
    if(kind==4.) amount=.84;
    if(kind==5.) amount=0.;
    color=mix(color,texture2D(reference,projected.xy).rgb,weight*mix(amount*nearFade*viewFade,.98,overview));
  }
  // Shade the actual bank and leaf litter, including the projected plate.
  vec3 delta=world-fawnShadow.xyz;
  if(kind<=2. && dot(delta,delta)<1.35 && abs(delta.z)<.44) {
    float along=dot(delta.xy,fawnAxis);
    float across=dot(delta.xy,vec2(fawnAxis.y,-fawnAxis.x));
    float shadow=.42*exp(-6.*along*along-24.*across*across-3.*fawnShadow.w);
    for(int i=0;i<4;i++){
      vec3 gap=world-hooves[i];
      shadow+=.56*exp(-126.*dot(gap,gap));
    }
    color*=1.-min(.78,shadow)*(1.-fog);
  }
  gl_FragColor=vec4(color,1.);
}`;

function distantTree(source) {
  const reduced = new THREE.BufferGeometry();
  for (const [name,attribute] of Object.entries(source.attributes)) reduced.setAttribute(name,attribute);
  const paint=source.attributes.paint.array;
  const indices=source.index.array;
  const coarse=[];
  for (let offset=0;offset<indices.length;offset+=3) {
    if (paint[indices[offset]*4+3]<8) coarse.push(indices[offset],indices[offset+1],indices[offset+2]);
  }
  for (let root=0;root<paint.length/4;root++) {
    if (paint[root*4+3]!==72) continue;
    let tip=root+1;
    while (tip<paint.length/4 && paint[tip*4+3]!==135) tip++;
    if (tip>=paint.length/4) throw new Error('树叶网格缺少叶尖');
    coarse.push(root,root+3,root+1, root+1,root+3,tip-3,
                root+3,tip-1,tip-3, tip-3,tip-1,tip);
    root=tip;
  }
  reduced.setIndex(coarse);
  reduced.boundingSphere=source.boundingSphere;
  return reduced;
}

export function makeForest(renderer, data, reference, gravel) {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(62,1,.045,75);
  camera.up.set(0,0,1);
  const glade = new THREE.PerspectiveCamera(THREE.MathUtils.radToDeg(2*Math.atan(Math.tan(data.fov/2)*3/7)),7/3,.1,75);
  glade.position.fromArray(data.camera);
  glade.up.copy(camera.up);
  glade.lookAt(0,0,3.6);
  glade.updateMatrixWorld();
  const target = new THREE.WebGLRenderTarget(2240,960);
  target.depthTexture = new THREE.DepthTexture(2240,960);
  const uniforms = {
    fawnShadow:{value:new THREE.Vector4()}, fawnAxis:{value:new THREE.Vector2()},
    hooves:{value:Array.from({length:4},()=>new THREE.Vector3())},
    reference:{value:reference}, depths:{value:target.depthTexture}, elapsed:{value:0}, overview:{value:0},
    original:{value:new THREE.Matrix4().multiplyMatrices(glade.projectionMatrix,glade.matrixWorldInverse)}
  };
  const shader = new THREE.ShaderMaterial({vertexShader:vertex,fragmentShader:fragment,uniforms,side:THREE.DoubleSide});
  shader.defaultAttributeValues.leaf=[0,0,0,0];
  const stream=makeStream(shared,uniforms,gravel);
  const outskirts = new THREE.Group();
  for (const {geometry,layer,placements} of data.tiles) {
    if (layer==='original') scene.add(streamTile(geometry,shader,stream.material));
    if (layer==='outer') outskirts.add(streamTile(geometry,shader,stream.material));
    if (layer!=='trees') continue;
    const distant=distantTree(geometry);
    const clusters = new Map();
    for (const [east,north,height,angle,scale] of placements) {
      const key=Math.floor(east/14)+Math.floor(north/14)*64;
      if (!clusters.has(key)) clusters.set(key,[]);
      const matrix=new THREE.Matrix4().makeRotationZ(angle);
      matrix.scale(new THREE.Vector3(scale,scale,scale)).setPosition(east,north,height);
      clusters.get(key).push(matrix);
    }
    for (const matrices of clusters.values()) {
      const trees=new THREE.InstancedMesh(geometry,shader,matrices.length);
      trees.userData={close:geometry,distant};
      matrices.forEach((matrix,index)=>trees.setMatrixAt(index,matrix));
      trees.computeBoundingSphere();
      outskirts.add(trees);
    }
  }
  const depthPass = new THREE.MeshBasicMaterial({side:THREE.DoubleSide});
  scene.overrideMaterial=depthPass;
  renderer.setRenderTarget(target);
  renderer.render(scene,glade);
  renderer.setRenderTarget(null);
  scene.overrideMaterial=null;
  depthPass.dispose();
  const dome = new THREE.Mesh(new THREE.SphereGeometry(62,24,16),new THREE.ShaderMaterial({
    side:THREE.BackSide, depthWrite:false, uniforms,
    vertexShader:`varying vec3 ray;
    void main(){ray=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader: shared+`varying vec3 ray;
    void main(){gl_FragColor=vec4(sky(normalize(ray)),1.);}`
  }));
  const bed = new THREE.Mesh(new THREE.PlaneGeometry(180,180),new THREE.ShaderMaterial({
    vertexShader:`varying vec3 point;
    void main(){point=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader: shared+`varying vec3 point;
    void main(){
      vec3 ray=point-cameraPosition;
      vec3 color=mix(vec3(.12,.042,.067),vec3(.59,.222,.302),smoothstep(3.,23.,length(ray)));
      gl_FragColor=vec4(mix(color,sky(normalize(ray)),smoothstep(23.,40.,length(ray))),1.);
    }`
  }));
  bed.position.z=-.36;
  const meadow=grazingPatches(data,shader);
  scene.add(meadow);
  const grass=grassMotion();
  const dirty=new Set();
  function registerGrass(geometry,paint){
    const position=geometry.attributes.position;
    grass.register(position.array,paint,(start,count)=>{
      // Coalesce edits, retaining any unuploaded range of an offscreen tile.
      const range=position.updateRanges[0];
      if(range){
        const end=Math.max(start+count,range.start+range.count);
        range.start=Math.min(start,range.start);
        range.count=end-range.start;
      }else position.addUpdateRange(start,count);
      dirty.add(position);
    });
  }
  registerGrass(meadow.geometry);
  for(const {geometry,layer} of data.tiles){
    if(layer!=='trees')registerGrass(geometry,geometry.attributes.paint.array);
  }
  const regions = [...scene.children,...outskirts.children];
  scene.add(outskirts,bed,dome);
  for (const region of regions) region.layers.enable(1);
  stream.survey(renderer,scene);
  const fawn=makeFawn(data,shared,uniforms);
  scene.add(fawn.mesh);
  const birds=forestBirds(data);
  scene.add(birds.flock);
  const frame={camera,caller:null,hoofbeat:null};
  let last=0;
  return (player,elapsed,step) => {
    const overview=player.overview;
    const width=renderer.domElement.width, height=renderer.domElement.height;
    const aspect=overview ? glade.aspect : width/height;
    if(overview) {
      const frameWidth=Math.min(width,height*aspect);
      const frameHeight=frameWidth/aspect;
      renderer.setViewport((width-frameWidth)/2,(height-frameHeight)/2,frameWidth,frameHeight);
    } else renderer.setViewport(0,0,width,height);
    camera.position.set(player.east,player.north,player.eye);
    if(overview) camera.position.copy(glade.position);
    camera.aspect=aspect;
    camera.fov=overview ? glade.fov :
        THREE.MathUtils.clamp(76-14*(aspect-1),50,86);
    camera.updateProjectionMatrix();
    const yaw=overview?0:player.yaw;
    const pitch=overview?0:player.pitch;
    camera.lookAt(camera.position.x+Math.sin(yaw),camera.position.y+Math.cos(yaw),camera.position.z+Math.tan(pitch));
    dome.position.copy(camera.position);
    outskirts.visible=!overview;
    const range=40+12*THREE.MathUtils.smoothstep(camera.position.z,5,23);
    for (const region of regions) {
      const sphere=region.boundingSphere ?? region.geometry.boundingSphere;
      const distance=sphere.distanceToPoint(camera.position);
      region.visible=overview || distance<range;
      if (region.isInstancedMesh) {
        region.geometry=distance>10 ? region.userData.distant : region.userData.close;
      }
    }
    uniforms.overview.value=overview?1:0;
    uniforms.elapsed.value=elapsed;
    if (step?.wet) stream.splash(player,step,elapsed);
    const movement=fawn.update(elapsed,overview?null:camera.position);
    frame.hoofbeat=movement.hoofbeat;
    grass.update(elapsed-last,movement,player);
    last=elapsed;
    for(const attribute of dirty)attribute.needsUpdate=true;
    dirty.clear();
    if (!overview) stream.update(renderer,scene,camera);
    frame.caller=birds.update(camera,elapsed,player);
    renderer.render(scene,camera);
    return frame;
  };
}
