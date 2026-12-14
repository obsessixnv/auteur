// Optional, author-side bridge from a rig clip to a rule's muscle goals.
// The caller owns balance, speed and any joints missing from the clip.
function clipHinge(p:Player, joint:number, fallback:number) {
  const key="stage_motor_"+joint;
  return p.value(key)===1 ? p.value(key+"_angle")*1e-6 : fallback;
}

function clipBall(p:Player, joint:number, fallback:Quat) {
  const key="stage_motor_"+joint;
  if (p.value(key)!==2) return fallback;
  const x=p.value(key+"_x"), y=p.value(key+"_y");
  const z=p.value(key+"_z"), w=p.value(key+"_w");
  const s=1/Math.hypot(x,y,z,w);
  return {x:x*s,y:y*s,z:z*s,w:w*s};
}

function performing(w:World, p:Player): World {
  return {
    ...w,
    motor(id, angle, speed) { w.motor(id,clipHinge(p,id,angle),speed); },
    ballMotor(id, rotation, rate) { w.ballMotor(id,clipBall(p,id,rotation),rate); }
  };
}
