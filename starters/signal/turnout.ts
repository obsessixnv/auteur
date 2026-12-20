// A pair of rounded loops share a straight stem. The carriage is a dynamic
// body. Its drive supplies the next rail velocity, including curve and brake.
function railPoint(s:number,side:number,r:number,cross:number,stem:number) {
  const arc=Math.PI*r/2;
  let x=0,z=stem/2-s,heading=0;
  if(s>stem){
    s-=stem;
    z=-stem/2;
    for(let i=0;i<4;i++){
      const before=heading;
      const bend=Math.min(s,arc);
      heading+=bend/r;
      x+=r*(Math.cos(before)-Math.cos(heading));
      z-=r*(Math.sin(heading)-Math.sin(before));
      s-=bend;
      if(s<=0)break;
      const straight=Math.min(s,i%2?stem:cross);
      x+=straight*Math.sin(heading);
      z-=straight*Math.cos(heading);
      s-=straight;
      if(s<=0)break;
    }
  }
  return {x:x*side,z,angle:-heading*side};
}

// A requested direction becomes available only when the sprung arrow
// reaches it and settles. Reversing the target while it swings takes time.
function setTurnout(w:World,choice:number) {
  const pin=w.body(12)!;
  const target=-choice*w.value("throw_angle");
  w.motor(13,target);
  const a=2*Math.atan2(pin.rotation.y,pin.rotation.w);
  const aligned=Math.abs(a-target)<.05 && Math.abs(pin.angularVelocity.y)<.22;
  const ready=aligned?choice:0;
  w.set("pointer",a);
  w.set("choice",choice);
  w.set("ready",ready);
  return ready;
}

function driveToy(w:World,throttle:number,ready:number,delivered:boolean) {
  const cart=w.body(10)!;
  const r=w.value("radius"),cross=w.value("crossbar"),stem=w.value("stem");
  const width=2*r+cross;
  const loop=2*(stem+cross+Math.PI*r);
  const pad=(loop+stem)/2;
  const brake=w.value("decel");
  const v=w.value("speed"),goal=throttle>0?w.value("limit"):throttle<0?-1.25:0;
  let speed=v+Math.max(-brake/60,Math.min(brake/60,goal-v));
  let s=w.value("rail")+(speed+v)/120;
  let side=w.value("side");
  if(s<0){s=0; speed=0;}
  if(!side && s>=stem){
    if(ready)side=ready;
    else {s=stem;speed=0;}
  }
  // An undelivered light stays on the siding. The driver can back up.
  if(!delivered && s>pad+stem){s=pad+stem; speed=0;}
  if(delivered && s<pad-1){s=pad-1; speed=0;}
  let crossed=false;
  if(s>=loop){s-=loop;side=0;crossed=true;}
  if(s<=stem)side=0;
  const dest=railPoint(s,side,r,cross,stem);
  const p=cart.position,u=cart.velocity;
  cart.push((dest.x-p.x)*60-u.x,0,(dest.z-p.z)*60-u.z);
  cart.turn(0,Math.sin(dest.angle/2),0,Math.cos(dest.angle/2));
  w.set("rail",s);
  w.set("speed",speed);
  w.set("side",side);
  // Once served the cart must finish this loop before reaching the next pad.
  // On the wrap picture s already measures progress on the common stem.
  const gap=pad-s+(delivered && !crossed?loop:0);
  const stopped=Math.hypot(u.x,u.y,u.z)<.06 && throttle===0;
  const parked=stopped && Math.abs(p.y-w.value("height"))<.02 && Math.abs(p.x-width*side)<.15 && side!==0 && Math.abs(p.z)<w.value("stripe");
  const coast=speed*Math.abs(speed)/(2*brake);
  return {side,speed,parked,gap,coast,crossed};
}
