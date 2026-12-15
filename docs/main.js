import * as THREE from './lib/three.module.min.js';
import {readScene,makeForest} from './forest.js?v=17';
import {minimap} from './minimap.js?v=6';
import {forestAudio} from './audio.js?v=13';
import {walker} from './motion.js?v=10';

const find = selector => document.querySelector(selector);
const canvas = find('canvas[tabindex]');
const dialog = find('dialog');
const stick = find('#stick');
const loading = find('#loading');
const view = find('#view');
const flight = find('#flight');
const altitude = find('#altitude');
let messageTimer;
function notify(text) {
  find('#notice').textContent=text;
  clearTimeout(messageTimer);
  messageTimer=setTimeout(()=>find('#notice').textContent='',1800);
}

async function start() {
  const renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:'high-performance'});
  renderer.setClearColor(0x100d11);
  let shaderFailed=false;
  renderer.debug.onShaderError=(gl,program,vertex,fragment)=>{
    shaderFailed=true;
    console.error(gl.getShaderInfoLog(vertex),gl.getShaderInfoLog(fragment),gl.getProgramInfoLog(program));
  };
  const progress=loading.querySelector('progress');
  const label=loading.querySelector('span');
  let lastMB=-1;
  function download(received,total) {
    const mb=Math.floor(received/1048576);
    if (mb===lastMB && received!==total) return;
    lastMB=mb;
    if (total>0) {
      progress.max=total;
      progress.value=received;
    }
    label.textContent=received===total?'正在准备林境…':'正在加载林境 · '+mb+' MiB';
  }
  const textures=new THREE.TextureLoader();
  const [data,reference,gravel]=await Promise.all([
    readScene(download),textures.loadAsync('./glade.webp'),textures.loadAsync('./gravel.jpg')
  ]);
  // Let the scene's initial burst of requests finish before preloading sound.
  const sound=forestAudio(find('#sound'),notify);
  const {player,tick,turn,reset,toggleFlight,footfall}=walker(data);
  const updateMap=minimap(find('#minimap'),data);
  const draw=makeForest(renderer,data,reference,gravel);
  const [west,east,south,north]=data.bounds;
  let atEdge=false, inWoods=false;
  function locationNotice() {
    const edge=Math.min(player.east-west,east-player.east,player.north-south,north-player.north);
    if (!atEdge && edge<.15) {
      atEdge=true;
      notify('已到林境边缘，转身可继续探索');
    } else if (edge>1) atEdge=false;
    if (!inWoods && player.north>15) {
      inWoods=true;
      notify('已进入远林');
    } else if (player.north<12) inWoods=false;
  }
  const held=new Set();
  const liftTouches=new Map();
  let moveSide=0,moveForward=0,drag=null,joystick=null;
  function resize() {
    const {clientWidth,clientHeight}=canvas;
    const scale=Math.min(devicePixelRatio,1.5,Math.sqrt(1900000/(clientWidth*clientHeight)));
    renderer.setSize(Math.round(clientWidth*scale),Math.round(clientHeight*scale),false);
  }
  new ResizeObserver(resize).observe(canvas);
  resize();
  function stop() {
    held.clear();
    liftTouches.clear();
    if (player.flying) player.up=0;
    moveSide=moveForward=0;
    player.speedEast=player.speedNorth=player.buffer=0;
    stick.firstElementChild.style.transform='';
    drag=joystick=null;
  }
  function overview(active) {
    if (player.overview===active) return;
    player.overview=active;
    document.body.classList.toggle('overview',active);
    view.textContent=active?'继续漫游':'原机位';
    if (active) stop();
  }
  function restart() {
    stop();
    overview(false);
    reset();
    updateFlight();
    notify('已回到溪流起点');
  }
  function updateFlight() {
    document.body.classList.toggle('flying',player.flying);
    flight.querySelector('span').textContent=player.landing?'悬停':player.flying?'降落':'飞行';
    if (!player.flying) liftTouches.clear();
  }
  function switchFlight() {
    overview(false);
    const resuming=Boolean(player.landing);
    if (!toggleFlight()) return notify('下方没有空地，请移到开阔处再降落');
    updateFlight();
    if (player.landing) notify('正在降落');
    else if (resuming) notify('已悬停');
    else notify('已起飞 · 松开升降键即可悬停');
  }
  flight.onclick=switchFlight;
  function leap() {
    overview(false);
    player.buffer=.13;
  }
  const movement=['KeyW','KeyA','KeyS','KeyD','ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Space','KeyE','KeyQ','KeyF'];
  window.addEventListener('keydown',event=>{
    if (dialog.open || event.metaKey || event.ctrlKey || event.altKey) return;
    const code=event.code;
    if (movement.includes(code)) {
      if (code==='Space' && document.activeElement.matches('button:focus-visible')) return;
      event.preventDefault();
      overview(false);
    }
    if(event.repeat) return;
    held.add(code);
    if(code==='Space' && !player.flying) leap();
    if(code==='KeyF') switchFlight();
    if(code==='KeyR') restart();
    if(code==='KeyC') overview(!player.overview);
  });
  window.addEventListener('keyup',event=>held.delete(event.code));
  window.addEventListener('blur',stop);
  document.addEventListener('visibilitychange',stop);
  canvas.onpointerdown=event=>{
    if (event.button!==0 || drag) return;
    overview(false);
    canvas.focus();
    canvas.setPointerCapture(event.pointerId);
    drag={id:event.pointerId,x:event.clientX,y:event.clientY};
  };
  canvas.onpointermove=event=>{
    if (drag?.id!==event.pointerId) return;
    turn((event.clientX-drag.x)*.005,(drag.y-event.clientY)*.005);
    drag.x=event.clientX;
    drag.y=event.clientY;
  };
  canvas.onlostpointercapture=()=>drag=null;
  function steer(event) {
    if(event.pointerId!==joystick) return;
    const rect=stick.getBoundingClientRect();
    const horizontal=event.clientX-rect.left-rect.width/2;
    const vertical=event.clientY-rect.top-rect.height/2;
    const length=Math.max(30,Math.hypot(horizontal,vertical));
    moveSide=horizontal/length;
    moveForward=-vertical/length;
    stick.firstElementChild.style.transform='translate('+moveSide*30+'px,'+(-moveForward*30)+'px)';
  }
  stick.onpointerdown=event=>{
    if(joystick!==null) return;
    overview(false);
    joystick=event.pointerId;
    stick.setPointerCapture(joystick);
    steer(event);
  };
  stick.onpointermove=steer;
  stick.onlostpointercapture=()=>{
    moveSide=moveForward=0;
    joystick=null;
    stick.firstElementChild.style.transform='';
  };
  find('#jump').onpointerdown=event=>{event.preventDefault();leap()};
  find('#jump').onclick=event=>{if(event.detail===0) leap()};
  for (const [button,direction] of [[find('#rise'),1],[find('#descend'),-1]]) {
    button.onpointerdown=event=>{
      event.preventDefault();
      button.setPointerCapture(event.pointerId);
      liftTouches.set(event.pointerId,direction);
    };
    button.onlostpointercapture=event=>liftTouches.delete(event.pointerId);
  }
  find('#reset').onclick=restart;
  view.onclick=()=>overview(!player.overview);
  find('#help').onclick=()=>{stop();dialog.showModal()};
  dialog.onclose=()=>canvas.focus();
  find('#full').hidden=!document.fullscreenEnabled;
  find('#full').onclick=async()=>{
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    } catch {notify('请使用浏览器全屏功能')}
  };
  document.querySelectorAll('nav button').forEach(button=>{
    button.addEventListener('click',()=>{if(!dialog.open)canvas.focus()});
  });
  const axis=(positive,negative)=>Number(held.has(positive))-Number(held.has(negative));
  let last=performance.now(),elapsed=0;
  function frame(time) {
    const delta=Math.min(.1,Math.max(0,(time-last)*.001));
    last=time;
    if (!dialog.open && !document.hidden) {
      elapsed+=delta;
      turn(axis('ArrowRight','ArrowLeft')*delta*1.72,axis('ArrowUp','ArrowDown')*delta*1.33);
      const steps=Math.max(1,Math.ceil(delta*120));
      const wasFlying=player.flying;
      let lift=Number(held.has('Space')||held.has('KeyE'))-Number(held.has('KeyQ'));
      for (const value of liftTouches.values()) lift+=value;
      for(let step=0;step<steps;step++) {
        tick(delta/steps,axis('KeyW','KeyS')+moveForward,axis('KeyD','KeyA')+moveSide,
             held.has('ShiftLeft')||held.has('ShiftRight'),Math.sign(lift));
      }
      if (wasFlying && !player.flying) {
        updateFlight();
        notify('已落地 · 恢复行走');
      }
      if (player.flying) {
        const label='离地 '+player.altitude.toFixed(1)+' 米';
        if (altitude.textContent!==label) altitude.textContent=label;
      }
      if (!player.overview) locationNotice();
      const step=footfall(delta);
      const {camera,caller,hoofbeat}=draw(player,elapsed,step);
      sound.update(player,camera,step,caller,hoofbeat);
      updateMap(camera,player.overview?0:player.yaw);
    }
    if(shaderFailed) throw new Error('显卡无法编译场景材质');
    requestAnimationFrame(frame);
  }
  frame(last);
  loading.remove();
  canvas.focus();
  if (matchMedia('(max-width:700px) and (pointer:fine)').matches) notify('WASD 行走 · 空格跳跃 · 拖动环顾');
}
start().catch(error=>{
  console.error(error);
  loading.querySelector('progress').remove();
  loading.querySelector('span').textContent='漫游加载失败，请使用支持 WebGL 2 的浏览器刷新重试。';
});
