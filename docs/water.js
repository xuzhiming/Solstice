import * as THREE from './lib/three.module.min.js';
import {leafWind} from './wind.js?v=1';

// Only the stream tiles contain both materials. Reuse their original vertices
// and index buffers so the water still lines up with the Blender depth pass.
export function streamTile(geometry, forest, water) {
  const indices=geometry.index.array, paint=geometry.attributes.paint.array;
  geometry.clearGroups();
  const wet=i=>paint[indices[i]*4+3]===3;
  let first=0, stream=wet(0);
  for (let i=3;i<indices.length;i+=3) {
    if (wet(i)===stream) continue;
    geometry.addGroup(first,i-first,Number(stream));
    first=i;
    stream=!stream;
  }
  if (!first) return new THREE.Mesh(geometry,stream?water:forest);
  geometry.addGroup(first,indices.length-first,Number(stream));
  return new THREE.Mesh(geometry,[forest,water]);
}

const captureVertex=leafWind+`
attribute vec4 paint;
varying vec3 point, tint, facing;
uniform bool survey;
void main(){
  mat4 transform=modelMatrix;
  #ifdef USE_INSTANCING
    transform*=instanceMatrix;
  #endif
  point=(transform*vec4(position,1.)).xyz;
  facing=mat3(transform)*normal;
  if(!survey)sway(point,facing,mat3(transform));
  tint=paint.rgb;
  float kind=floor(paint.a*255.+.5);
  // The survey needs the top of the stones and banks. In the mirror the
  // luminous orb is handled analytically to retain its full highlight range.
  bool skip=survey ? kind!=0. : (kind>=3. && kind<=5.);
  gl_Position=skip ? vec4(2.,2.,2.,1.) : projectionMatrix*viewMatrix*vec4(point,1.);
}`;

const captureFragment=`
varying vec3 point, tint, facing;
uniform bool survey;
void main(){
  vec3 n=normalize(facing+vec3(.00001));
  if (survey) {
    gl_FragColor=vec4(.7+point.z*2.,step(.37,tint.r),.5+.5*dot(n,normalize(vec3(-.3,.8,1.))),1.);
    return;
  }
  if(point.z<.003) discard;
  vec3 delta=sun-point;
  vec3 color=tint*vec3(.84,.67,.86)*(.72+.3*n.z);
  color+=vec3(.96,.32,.13)*max(dot(n,normalize(delta)),0.)*9./(dot(delta,delta)+4.);
  float distanceToEye=length(point-cameraPosition);
  vec3 haze=mix(vec3(.62,.25,.31),vec3(.36,.14,.23),smoothstep(1.,12.,point.z));
  gl_FragColor=vec4(mix(color,haze,smoothstep(4.,26.,distanceToEye)),1.);
}`;

const surface=`
varying vec3 world;
uniform sampler2D channel, gravel, reflection, reference;
uniform sampler2D moving, forestDepth, movingDepth;
uniform mat4 mirror, original;
uniform vec4 impacts[4];
uniform float overview;

// Value noise and its analytic gradient. Use the gradient as surface slope
// so that the crest, both faces of the wave and the trough reflect differently.
vec3 wave(vec2 p){
  vec2 i=floor(p), f=fract(p);
  vec2 w=f*f*f*(f*(6.*f-15.)+10.);
  vec2 dw=30.*f*f*(f-1.)*(f-1.);
  float a=hash(vec3(i,0.)), b=hash(vec3(i+vec2(1,0),0.));
  float c=hash(vec3(i+vec2(0,1),0.)), d=hash(vec3(i+1.,0.));
  float k=a-b-c+d;
  return vec3(dw*(vec2(b-a,c-a)+k*w.yx),a+(b-a)*w.x+(c-a)*w.y+k*w.x*w.y);
}

// The orthographic capture spans 8 x 128 metres, with one texel per 31 mm.
vec2 surveyUV(vec2 p){return (p-vec2(0.,5.))/vec2(8.,128.)+.5;}
float shallows(vec2 p){
  return smoothstep(.35,.78,textureLod(channel,surveyUV(p),2.25).r);
}
void main(){
  if(overview>.5){
    vec4 clip=original*vec4(world,1.);
    gl_FragColor=vec4(texture2D(reference,clip.xy/clip.w*.5+.5).rgb,1.);
    return;
  }
  vec2 p=world.xy;
  vec3 survey=textureLod(channel,surveyUV(p),0.).rgb;
  float depth=max(0.,world.z+(.7-survey.r)*.5);
  vec3 eye=normalize(cameraPosition-world);
  float dist=distance(cameraPosition,world);
  float footprint=max(length(dFdx(p)),length(dFdy(p)));
  float detail=1.-smoothstep(.008,.068,footprint);

  // Read the bank a short distance upstream. Bending the sampling domain
  // around shoals keeps the wake anchored while the crests travel south.
  float left=shallows(p+vec2(-.14,.19)), right=shallows(p+vec2(.14,.19));
  float wake=shallows(p+vec2(0.,.28));
  float bend=left-right;
  vec2 current=p+vec2(-.15*bend,-.085*wake);
  vec3 swell=wave(current*vec2(1.6,2.7)+elapsed*vec2(.067,.63));
  vec2 drift=current+vec2(.11,.095)*(swell.z-.5);
  vec3 roll=wave(drift*vec2(3.6,7.3)+elapsed*vec2(-.13,1.96));
  vec3 ripple=wave(mat2(.87,.5,-.5,.87)*(drift+vec2(.02,.23)*elapsed)*vec2(8.,14.)+roll.z*.31);
  vec3 curl=wave((p+vec2(bend*.06,.29*elapsed))*vec2(16.,25.)+ripple.z*.45);
  vec2 slope=swell.xy*vec2(.054,.083)+roll.xy*vec2(.051,.089);
  slope+=ripple.xy*vec2(.036,.06)*mix(.32,1.,detail);
  slope+=curl.xy*(.022+.036*wake)*detail;
  slope.x+=.035*bend;
  float shallowness=shallows(p);
  float bow=sin(18.*shallowness+roll.z*3.-elapsed*2.3);
  slope+=vec2(-bend,wake-shallowness)*bow*.098;
  // Footfalls launch a short wave packet. Let it drift with the current
  // and decay as it spreads, without painting a ring on the stream bed.
  for (int i=0;i<4;i++) {
    vec4 hit=impacts[i];
    float age=elapsed-hit.z;
    if (age>1.4) continue;
    vec2 radial=p-hit.xy+vec2(.03*bend,age*.22);
    float radius=length(radial);
    float front=radius-.09-age*1.05+.023*(swell.z-.5);
    float envelope=exp(-56.*front*front-1.85*age)*(1.-smoothstep(1.,1.4,age));
    slope+=radial/max(radius,.04)*cos(51.*front)*envelope*hit.w;
  }
  vec3 normal=normalize(vec3(-slope,1.));
  vec3 reflected=reflect(-eye,normal);
  vec3 bent=refract(-eye,normal,.7502);

  // Follow the refracted ray down to the stream bed. Use the local bed
  // height again at the displaced sample to keep bank edges from bleeding.
  vec2 floorPoint=p+bent.xy*depth/max(.55,-bent.z);
  vec3 floorInfo=textureLod(channel,surveyUV(floorPoint),0.).rgb;
  float path=min(depth,max(0.,(.7-floorInfo.r)*.5))/max(.55,-bent.z);
  floorPoint=p+bent.xy*path;
  vec2 uv=mat2(.96,.28,-.28,.96)*floorPoint/2.6;
  vec3 stones=texture2D(gravel,uv,.62).rgb;
  vec3 rock=vec3(.32,.24,.26)*(.51+.6*floorInfo.b+.22*(stones.r-.3));
  vec3 bed=mix(stones,rock,survey.g);
  float light=textureField(vec3(floorPoint*1.23,1.));
  float focus=1.-smoothstep(.0,.19,abs(roll.z*.73+ripple.z*.6-.69));
  vec3 sunDelta=sun-world;
  float sunDistance=length(sunDelta);
  vec3 incident=vec3(.72,.57,.63)*(.55+.85*light)+vec3(.88,.37,.11)*11./(sunDistance*sunDistance);
  vec3 transmission=exp(-vec3(4.6,2.8,2.1)*path);
  vec3 under=mix(vec3(.071,.14,.19),bed*incident*(.81+.49*focus),transmission);

  // Project a perturbed ray into the mirrored camera. Shorten its travel
  // at the shore so nearby rocks meet their reflections at the waterline.
  vec3 intercept=vec3(p,0.)+reflected*mix(.16,4.8,smoothstep(0.,.15,depth));
  vec4 clip=mirror*vec4(intercept,1.);
  vec2 screen=clip.xy/clip.w*.5+.5;
  vec4 trees=textureLod(reflection,screen,.55+1.35*(1.-detail));
  if(texture2D(movingDepth,screen).r<texture2D(forestDepth,screen).r){
    vec4 deer=textureLod(moving,screen,.55+1.35*(1.-detail));
    trees=trees*(1.-deer.a)+deer;
  }
  // Keep the sky HDR until the shallow-angle reflection is combined with
  // the floor. Clear pixels in the mirror correspond to gaps in the canopy.
  float cloud=textureField(reflected*vec3(5.,6.,10.));
  float horizon=1.-smoothstep(.04,.78,reflected.z);
  vec3 skylight=mix(vec3(.68,.72,.95),vec3(1.18,.52,.38),horizon);
  skylight*=.62+.78*smoothstep(.38,.71,cloud);
  vec3 forest=trees.rgb*vec3(1.08,1.17,1.28)+(1.-trees.a)*skylight;
  float facing=clamp(dot(eye,normal),0.,1.);
  float fresnel=.043+.12*pow(1.-facing,1.6)+.837*pow(1.-facing,5.);
  vec3 color=sqrt(mix(under*under,forest*forest,fresnel));
  vec3 toLight=sunDelta/sunDistance;
  float offset=length(cross(reflected,toLight))*sunDistance;
  float spread=.13+min(.82,footprint*2.6)+.018*sunDistance;
  float disk=1.-smoothstep(2.03-spread,2.03+spread,offset);
  float rim=smoothstep(.75,2.,offset);
  float glint=disk*(.43+.58*rim+.31*curl.z);
  vec3 amber=mix(vec3(1.,.23,.064),vec3(1.,.72,.29),rim);
  float glow=exp(-.081*offset*offset);
  color+=(amber*glint+vec3(.49,.15,.07)*glow)*sqrt(fresnel)*1.84*max(0.,dot(reflected,toLight));
  // Sparse air bubbles catch the light immediately downstream of rocks.
  vec2 foam=(p+vec2(-.06*bend+.02*(swell.z-.5),.25*elapsed-.04*wake))*32.;
  vec2 cell=floor(foam);
  vec2 center=.16+.68*vec2(hash(vec3(cell,2.)),hash(vec3(cell,7.)));
  float radius=.065+.105*hash(vec3(cell,3.));
  float edge=max(.018,footprint*16.);
  float bubble=1.-smoothstep(radius-edge,radius+edge,length(fract(foam)-center));
  float pocket=smoothstep(.51,.84,.54*roll.z+.46*ripple.z);
  float froth=bubble*pocket*wake*(1.-smoothstep(.003,.011,footprint));
  color=mix(color,vec3(.86,.81,.74),.59*froth);
  float fog=smoothstep(6.,31.+smoothstep(5.,23.,cameraPosition.z)*31.,dist);
  gl_FragColor=vec4(mix(color,vec3(.56,.22,.3),fog),1.);
}`;

export function makeStream(shared, uniforms, gravel) {
  gravel.wrapS=gravel.wrapT=THREE.RepeatWrapping;
  gravel.anisotropy=4;
  const options={generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter};
  const channel=new THREE.WebGLRenderTarget(256,4096,options);
  const reflection=new THREE.WebGLRenderTarget(512,384,options);
  const moving=new THREE.WebGLRenderTarget(512,384,options);
  for(const target of [reflection,moving]) target.depthTexture=new THREE.DepthTexture(512,384);
  const impacts=Array.from({length:4},()=>new THREE.Vector4(0,0,-2,0));
  let foot=0;
  function splash(player,step,time) {
    const offset=step.landing ? 0 : (foot%2===0 ? .1 : -.1);
    impacts[foot].set(player.east+offset*Math.cos(player.yaw),
      player.north-offset*Math.sin(player.yaw),time,step.landing ? .39 : .29*step.force);
    foot=(foot+1)%impacts.length;
  }
  const mirror=new THREE.Matrix4();
  const capture=new THREE.ShaderMaterial({
    vertexShader:captureVertex,fragmentShader:shared+captureFragment,
    uniforms:{survey:{value:false},elapsed:uniforms.elapsed},side:THREE.DoubleSide
  });
  capture.defaultAttributeValues.leaf=[0,0,0,0];
  const material=new THREE.ShaderMaterial({
    vertexShader:`varying vec3 world;
      void main(){
        world=position;
        gl_Position=projectionMatrix*viewMatrix*vec4(world,1.);
      }`,
    fragmentShader:shared+surface,side:THREE.DoubleSide,
    uniforms:{...uniforms,mirror:{value:mirror},channel:{value:channel.texture},
      reflection:{value:reflection.texture},gravel:{value:gravel},impacts:{value:impacts},
      moving:{value:moving.texture},movingDepth:{value:moving.depthTexture},forestDepth:{value:reflection.depthTexture}}
  });
  const clear=new THREE.Color();
  function renderMap(renderer,scene,camera,target,survey) {
    camera.layers.set(target===moving?2:1);
    capture.uniforms.survey.value=survey;
    scene.overrideMaterial=target===moving?null:capture;
    renderer.getClearColor(clear);
    const alpha=renderer.getClearAlpha();
    renderer.setRenderTarget(target);
    renderer.setClearColor(0,0);
    renderer.render(scene,camera);
    renderer.setRenderTarget(null);
    renderer.setClearColor(clear,alpha);
    scene.overrideMaterial=null;
  }
  function survey(renderer,scene) {
    const top=new THREE.OrthographicCamera(-4,4,64,-64,.01,2.);
    top.position.set(0,5,1);
    renderMap(renderer,scene,top,channel,true);
  }
  const reflected=new THREE.PerspectiveCamera();
  reflected.up.set(0,0,1);
  const direction=new THREE.Vector3();
  const view=new THREE.Matrix4();
  const last=new THREE.Matrix4();
  let mirroredAt=-Infinity;
  const frustum=new THREE.Frustum();
  const strip=new THREE.Box3(new THREE.Vector3(-3.3,-52,-.06),new THREE.Vector3(3.3,62,.06));
  function update(renderer,scene,camera) {
    camera.updateMatrixWorld();
    view.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
    if (!frustum.setFromProjectionMatrix(view).intersectsBox(strip)) return;
    // Wind is subtle in the low-resolution mirror. Refresh it at 6 Hz at
    // rest, keeping the full rate for camera motion and the separate deer.
    if (!last.equals(view) || uniforms.elapsed.value-mirroredAt>=1/6) {
      mirroredAt=uniforms.elapsed.value;
      last.copy(view);
      reflected.position.copy(camera.position);
      reflected.position.z*=-1;
      camera.getWorldDirection(direction);
      direction.z*=-1;
      reflected.lookAt(direction.add(reflected.position));
      reflected.fov=camera.fov;
      reflected.zoom=.78;
      reflected.aspect=camera.aspect;
      reflected.far=29+camera.position.z;
      reflected.updateProjectionMatrix();
      renderMap(renderer,scene,reflected,reflection,false);
      mirror.multiplyMatrices(reflected.projectionMatrix,reflected.matrixWorldInverse);
    }
    renderMap(renderer,scene,reflected,moving,false);
  }
  return {material,survey,update,splash};
}
