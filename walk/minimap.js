// Sample the same Z-up terrain and collision mask used for walking. North is up.
function terrain({heights,walls,size,origin,step,bounds},width,height) {
  const [west,east,south,north]=bounds;
  const surface=document.createElement('canvas');
  surface.width=width;
  surface.height=height;
  const ctx=surface.getContext('2d');
  const pixels=ctx.createImageData(width,height);
  for (let y=0;y<height;y++) {
    const row=Math.round((north-(y+.5)*(north-south)/height-origin[1])/step);
    for (let x=0;x<width;x++) {
      const col=Math.round((west+(x+.5)*(east-west)/width-origin[0])/step);
      const i=row*size+col;
      const z=heights[i];
      // Relief lit from the northwest, with a contour every metre.
      const slope=heights[i+2]-heights[i-2]+heights[i-2*size]-heights[i+2*size];
      const shade=Math.max(-20,Math.min(22,slope*.06))+z*.009+(z%1000<55?15:0);
      const offset=4*(y*width+x);
      const rgb=walls[i] ? [206,148,93] : z<0 ? [103,184,190] :
          [64+shade,39+shade*.74,46+shade*.45];
      pixels.data.set(rgb,offset);
      pixels.data[offset+3]=255;
    }
  }
  ctx.putImageData(pixels,0,0);
  return surface;
}

export function minimap(canvas,data) {
  const [west,east,south,north]=data.bounds;
  const scale=126/(east-west);
  const width=126,height=Math.round((north-south)*scale);
  const map=terrain(data,width*3,height*3);
  const ctx=canvas.getContext('2d');
  canvas.width=(width+30)*3;
  canvas.height=(height+30)*3;
  ctx.scale(3,3);
  ctx.translate(15,15);
  const x=e=>(e-west)*scale, y=n=>(north-n)*scale;
  const arrow=new Path2D('M0 -10 L7 7 L0 4 L-7 7 Z');
  let lastX,lastY,lastYaw,lastAngle;
  return (camera,yaw)=>{
    const px=x(camera.position.x),py=y(camera.position.y);
    const angle=Math.atan(camera.aspect*Math.tan(camera.fov*Math.PI/360));
    if (px===lastX && py===lastY && yaw===lastYaw && angle===lastAngle) return;
    lastX=px;lastY=py;lastYaw=yaw;lastAngle=angle;
    ctx.clearRect(-15,-15,width+30,height+30);
    ctx.drawImage(map,0,0,width,height);
    ctx.strokeStyle='#f7c39288';
    ctx.strokeRect(0,0,width,height);
    ctx.fillStyle='#ffda9c';
    ctx.textAlign='center';
    ctx.font='bold 10px Georgia,serif';
    ctx.fillText('N',width/2,-3);
    ctx.save();
    ctx.beginPath();
    ctx.rect(0,0,width,height);
    ctx.clip();
    ctx.translate(px,py);
    const light=ctx.createRadialGradient(0,0,3,0,0,38);
    light.addColorStop(0,'#88fffeed');
    light.addColorStop(1,'#7aefff00');
    ctx.fillStyle=light;
    ctx.beginPath();
    ctx.moveTo(0,0);
    ctx.arc(0,0,38,yaw-Math.PI/2-angle,yaw-Math.PI/2+angle);
    ctx.fill();
    ctx.restore();
    // Solstice orb, then the camera. Keep the arrow visible even at the boundary.
    ctx.save();
    ctx.beginPath();
    ctx.arc(x(-.12),y(3),4,0,Math.PI*2);
    ctx.fillStyle='#ffcc55';
    ctx.shadowColor='#ff7316';
    ctx.shadowBlur=14;
    ctx.fill();
    ctx.strokeStyle='#fff3c2';
    ctx.stroke();
    ctx.translate(px,py);
    ctx.rotate(yaw);
    ctx.shadowColor='#160f1a';
    ctx.shadowBlur=6;
    ctx.lineJoin='round';
    ctx.lineWidth=3;
    ctx.strokeStyle='#15212a';
    ctx.stroke(arrow);
    ctx.fillStyle='#f3ffff';
    ctx.fill(arrow);
    ctx.restore();
  };
}
