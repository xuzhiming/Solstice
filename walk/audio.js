// The bank has six dry contacts, seven wading steps and a water landing, 600 ms each.
const slot=.6;
const note=.48;
const randomIndex=count=>Math.floor(Math.random()*count);

async function sample(name) {
  try {
    const response=await fetch('./sounds/'+name);
    if (!response.ok) throw new Error(response.statusText);
    return await response.arrayBuffer();
  } catch (error) {
    console.warn('未能加载音效',name,error);
    return null;
  }
}

export function forestAudio(button,notify) {
  const Context=window.AudioContext || window.webkitAudioContext;
  if (!Context) {
    button.hidden=true;
    return {update(){}};
  }
  const dryAndWet=sample('steps.wav?v=8');
  const brook=sample('brook.mp3');
  const swallows=sample('swallows.wav');
  let ctx,master,steps,streamGain,streamPan,calls;
  async function decode(bytes) {
    const data=await bytes;
    if (!data) return null;
    try {return await ctx.decodeAudioData(data)}
    catch (error) {console.warn('音效解码失败',error);return null}
  }
  let muted=false,foot=0,lastSplash=randomIndex(7);
  let lastRange,lastPan;
  function init() {
    ctx=new Context();
    master=ctx.createGain();
    master.gain.value=0;
    master.connect(ctx.destination);
    streamGain=ctx.createGain();
    streamGain.gain.value=0;
    streamPan=ctx.createStereoPanner();
    streamPan.connect(streamGain).connect(master);
    decode(dryAndWet).then(buffer=>{steps=buffer});
    decode(swallows).then(buffer=>{calls=buffer});
    decode(brook).then(buffer=>{
      if (!buffer) return;
      const source=ctx.createBufferSource();
      source.buffer=buffer;
      source.loop=true;
      // Both ends contain an extra half second of the same crossfaded loop.
      source.loopStart=.5;
      source.loopEnd=buffer.duration-.5;
      // Keep the light surface sounds and soften the low rush of the river recording.
      const lowShelf=ctx.createBiquadFilter();
      lowShelf.type='lowshelf';
      lowShelf.frequency.value=550;
      lowShelf.gain.value=-5;
      source.connect(lowShelf).connect(streamPan);
      source.start(0,.5);
    });
  }
  function enable() {
    if (muted || document.hidden) return;
    if (!ctx) init();
    if (ctx.state!=='running') ctx.resume().catch(()=>notify('请点击画面启用声音'));
    master.gain.setTargetAtTime(.86,ctx.currentTime,.025);
  }
  function toggle() {
    muted=!muted;
    button.setAttribute('aria-pressed',String(muted));
    button.title=muted?'开启声音 (M)':'静音 (M)';
    if (muted) {
      if (ctx) master.gain.setTargetAtTime(0,ctx.currentTime,.012);
    } else enable();
    notify(muted?'已静音':'声音已开启');
  }
  button.onclick=toggle;
  window.addEventListener('keydown',event=>{
    if (event.metaKey || event.ctrlKey || event.altKey || event.repeat) return;
    if (event.code==='KeyM') toggle();
    else if (event.target!==button) enable();
  });
  // Touch browsers may only grant audio playback on pointerup.
  function interact(event) {
    if (!button.contains(event.target) && (!ctx || ctx.state!=='running')) enable();
  }
  window.addEventListener('pointerdown',interact);
  window.addEventListener('pointerup',interact);
  document.addEventListener('visibilitychange',()=>{
    if (!ctx) return;
    if (document.hidden) ctx.suspend();
    else enable();
  });

  function contact(wet,force,landing=false) {
    if (!steps || muted || ctx.state!=='running') return;
    foot=1-foot;
    let index=foot*3+randomIndex(3);
    if (wet) {
      if (!landing) lastSplash=(lastSplash+1+randomIndex(6))%7;
      index=landing?13:6+lastSplash;
    }
    const source=ctx.createBufferSource();
    source.buffer=steps;
    source.playbackRate.value= .97+Math.random()*.08;
    const pan=ctx.createStereoPanner();
    pan.pan.value=foot ? .13 : -.13;
    const gain=ctx.createGain();
    gain.gain.value=force*(.88+.12*Math.random());
    source.connect(pan).connect(gain).connect(master);
    source.start(0,index*slot,slot);
  }

  const voices=new Set();
  let lastNote=randomIndex(10);
  function chirp(position) {
    // Ten equal-length clips. Vary the pitch slightly and avoid immediate repeats.
    lastNote=(lastNote+1+randomIndex(9))%10;
    const source=ctx.createBufferSource();
    source.buffer=calls;
    source.playbackRate.value=.92+Math.random()*.12;
    const pan=ctx.createStereoPanner();
    const gain=ctx.createGain();
    gain.gain.value=0;
    const voice={position,pan,gain,level:.15+Math.random()*.04};
    voices.add(voice);
    source.onended=()=>voices.delete(voice);
    source.connect(pan).connect(gain).connect(master);
    source.start(0,lastNote*note,note);
  }

  function update(player,camera,step,caller) {
    // Treat the brook as a long north-south source, heard from the active camera.
    if (ctx && !muted && ctx.state==='running') {
      const {x,z}=camera.position;
      const range=Math.hypot(x,z);
      const yaw=player.overview?0:player.yaw;
      const pan=-.8*x*Math.cos(yaw)/Math.max(range,1);
      if (range!==lastRange) {
        streamGain.gain.setTargetAtTime(.085/(1+(range/3)**2),ctx.currentTime,.12);
        lastRange=range;
      }
      if (pan!==lastPan) {
        streamPan.pan.setTargetAtTime(pan,ctx.currentTime,.09);
        lastPan=pan;
      }
      if (caller && calls) chirp(caller);
      // Each position is the bird's live vector. Follow it through the note
      // even if the listener turns or flies in the opposite direction.
      for (const voice of voices) {
        const p=voice.position;
        const distance=p.distanceTo(camera.position);
        const right=(p.x-x)*Math.cos(yaw)-(p.y-camera.position.y)*Math.sin(yaw);
        voice.pan.pan.setTargetAtTime(.86*right/Math.max(distance,1),ctx.currentTime,.018);
        voice.gain.gain.setTargetAtTime(voice.level/(1+(distance/8)**2),ctx.currentTime,.018);
      }
    }
    if (step) contact(step.wet,step.force,step.landing);
  }
  return {update};
}
