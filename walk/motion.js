export function walker({heights,walls,size,step,origin,bounds}) {
  const player = {};
  const [west,eastEdge,south,northEdge]=bounds;
  const clamp = (value,low,high) => Math.max(low,Math.min(value,high));
  const ceilingHeight=26;
  const inside=(east,north)=>east>=west && east<=eastEdge && north>=south && north<=northEdge;
  const blocked=(east,north)=>walls[Math.round((north-origin[1])/step)*size+Math.round((east-origin[0])/step)];
  let takeoffHeight=null;
  function sample(east,north) {
    const across=(east-origin[0])/step;
    const along=(north-origin[1])/step;
    const left=Math.floor(across), bottom=Math.floor(along);
    const offset=bottom*size+left;
    const horizontal=across-left, vertical=along-bottom;
    const low=heights[offset]*(1-horizontal)+heights[offset+1]*horizontal;
    const high=heights[offset+size]*(1-horizontal)+heights[offset+size+1]*horizontal;
    return ((1-vertical)*low+vertical*high)*.001;
  }
  function floor(east,north) {
    return Math.max(sample(east,north),sample(east+.105,north),sample(east-.105,north),
                    sample(east,north+.105),sample(east,north-.105));
  }
  // Share the contact timing between sound and water, including when muted.
  let stride=0,stationary=1,airtime=0;
  let previousX,previousY;
  function footfall(dt) {
    const {east,north,grounded,overview,feet}=player;
    const distance=Math.hypot(east-previousX,north-previousY);
    previousX=east;
    previousY=north;
    // Ignore resets, teleports and the static original viewpoint.
    if (!dt || overview || !Number.isFinite(distance) || distance>dt*14+.01) {
      stride=airtime=0;
      stationary=1;
      return;
    }
    if (!grounded) {
      airtime+=dt;
      stride=0;
      return;
    }
    const wet=feet<0;
    const speed=distance/dt;
    if (airtime>.12) {
      stationary=stride=airtime=0;
      return {wet,force:1,landing:true};
    }
    airtime=0;
    if (speed<.25) {
      stationary+=dt;
      return;
    }
    if (stationary>.18) stride=.82;
    stationary=0;
    stride+=distance/(.84+speed*.16);
    if (stride>=1) {
      const depth=wet ? Math.min(1,-feet/.07) : 1;
      stride-=1;
      return {wet,force:Math.min(.94,.52+speed*.08)*(.74+.26*depth),landing:false};
    }
  }
  function reset() {
    previousX=undefined;
    const ground=floor(0,-10.8);
    takeoffHeight=null;
    Object.assign(player,{east:0,north:-10.8,yaw:0,pitch:.095,feet:ground,eye:ground+1.7,
      speedEast:0,speedNorth:0,up:0,grounded:true,overview:false,buffer:0,grace:.095,
      flying:false,landing:null,altitude:0});
  }
  function move(east,north) {
    if (!inside(east,north) || blocked(east,north)) return;
    const ground=floor(east,north);
    if (ground>player.feet+(player.grounded?.34:.064)) return;
    player.east=east;
    player.north=north;
  }
  function landingSite() {
    for (let ring=0;ring<=80;ring++) {
      const samples=Math.max(1,ring*6);
      for (let index=0;index<samples;index++) {
        const angle=index*2*Math.PI/samples;
        const east=player.east+.1*ring*Math.sin(angle);
        const north=player.north+.1*ring*Math.cos(angle);
        if (!inside(east,north) || Math.hypot(east+.12,north-3)<2.45) continue;
        if (blocked(east,north) || blocked(east+.1,north) || blocked(east-.1,north)
            || blocked(east,north+.1) || blocked(east,north-.1)) continue;
        return {east,north};
      }
    }
    return null;
  }
  function toggleFlight() {
    takeoffHeight=null;
    player.speedEast=player.speedNorth=player.up=player.buffer=player.grace=0;
    if (player.flying && !player.landing) {
      player.landing=landingSite();
      return Boolean(player.landing);
    }
    if (!player.flying) takeoffHeight=player.feet+3;
    player.landing=null;
    player.flying=true;
    player.grounded=false;
    return true;
  }
  function fly(dt,lift,sprint) {
    const target=player.landing;
    if (target) {
      const remaining=Math.hypot(target.east-player.east,target.north-player.north);
      const fraction=remaining>0 ? Math.min(1,dt*4/remaining) : 1;
      player.east+=(target.east-player.east)*fraction;
      player.north+=(target.north-player.north)*fraction;
      const ground=floor(player.east,player.north);
      if (fraction===1) {
        player.feet=Math.max(ground,player.feet-dt*clamp((player.feet-ground)*3,1.4,10));
        if (player.feet===ground) {
          player.flying=false;
          player.landing=null;
          player.grounded=true;
          player.grace=.095;
        }
      }
    } else {
      player.east=clamp(player.east+player.speedEast*dt,west,eastEdge);
      player.north=clamp(player.north+player.speedNorth*dt,south,northEdge);
      if (lift || takeoffHeight!==null && player.feet>=takeoffHeight-.04) takeoffHeight=null;
      const vertical=takeoffHeight===null ? lift*(sprint?10:5.5) : Math.min(5,(takeoffHeight-player.feet)*6);
      player.up+=(vertical-player.up)*(1-Math.exp(-dt*15));
      player.feet+=player.up*dt;
    }
    let east=player.east+.12, north=player.north-3;
    const height=player.feet+1.7-4.05;
    const horizontal=Math.hypot(east,north);
    if (!target && horizontal<.7 && Math.abs(height)<2.23 && height*player.up<0) {
      east+=dt*2.5*(horizontal>.001 ? east/horizontal : Math.sin(player.yaw));
      north+=dt*2.5*(horizontal>.001 ? north/horizontal : Math.cos(player.yaw));
    }
    const radius=Math.hypot(east,north,height);
    if (radius<2.23) {
      const scale=2.23/Math.max(radius,.001);
      player.east=east*scale-.12;
      player.north=north*scale+3;
      player.feet=height*scale+4.05-1.7;
    }
    const ground=floor(player.east,player.north);
    player.feet=clamp(player.feet,ground,ceilingHeight);
    player.altitude=player.feet-ground;
    player.eye=player.feet+1.7;
  }
  function tick(dt,forward,side,sprint,lift=0) {
    if (player.overview) return;
    if (player.landing) return fly(dt,0,false);
    const speed=player.flying ? (sprint?13:6.5) : (sprint?5.4:3.1);
    const pace=speed/Math.max(1,Math.hypot(side,forward));
    const cos=Math.cos(player.yaw), sin=Math.sin(player.yaw);
    const blend=1-Math.exp(-dt*(player.flying?12:player.grounded?18:6));
    player.speedEast+=((forward*sin+side*cos)*pace-player.speedEast)*blend;
    player.speedNorth+=((forward*cos-side*sin)*pace-player.speedNorth)*blend;
    if (player.flying) return fly(dt,lift,sprint);
    if (player.buffer>0 && player.grace>0) {
      player.up=5.47;
      player.grounded=false;
      player.grace=player.buffer=0;
    }
    player.buffer=Math.max(0,player.buffer-dt);
    player.grace=Math.max(0,player.grace-dt);
    move(player.east+player.speedEast*dt,player.north);
    move(player.east,player.north+player.speedNorth*dt);
    const ground=floor(player.east,player.north);
    player.up-=14.8*dt;
    player.feet+=player.up*dt;
    const radius=Math.hypot(player.east+.12,player.north-3);
    if(radius<2.15) {
      const ceiling=4.05-Math.sqrt(2.15**2-radius**2)-1.78;
      if (player.feet>ceiling) {
        player.feet=ceiling;
        player.up=Math.min(0,player.up);
      }
    }
    if (player.feet<=ground || (player.grounded && player.feet-ground<.21)) {
      player.feet=ground;
      player.up=0;
      player.grounded=true;
      player.grace=.095;
    } else player.grounded=false;
    const target=player.feet+1.7;
    player.eye+=(target-player.eye)*(1-Math.exp(-dt*(player.grounded?19:44)));
  }
  function turn(horizontal,vertical) {
    player.yaw+=horizontal;
    player.pitch=clamp(player.pitch+vertical,-1.38,1.42);
  }
  reset();
  return {player,tick,reset,turn,toggleFlight,footfall};
}
