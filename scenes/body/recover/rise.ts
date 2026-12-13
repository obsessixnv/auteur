// The trigger is contact, independent of the time or magnitude of the hit.
function clip(x:number,lo:number,hi:number){return Math.max(lo,Math.min(x,hi));}
function smooth(x:number){const u=clip(x,0,1);return u*u*u*(10+u*(6*u-15));}
function mix(x:number,y:number,u:number){return x+(y-x)*smooth(u);}

// Interpolate the requested hinge angles, in radians. All twelve joints
// still experience gravity, finite motor torques and the impact.
function reach(v:(s:string)=>number, t:number) {
  function stage(k:string) {
    return [v("hip"+k),v("knee"+k),v("ankle"+k),v("shoulder"+k),v("elbow"+k),v("neck"+k)];
  }
  let now=[0,0,0,0,0,0];
  for (const id of ["1","2","3","4","5","6","7"]) {
    const duration=v("time"+id);
    const next=stage(id);
    if(t<duration)return now.map((a,i)=>mix(a,next[i],t/duration));
    t-=duration;
    now=next;
  }
  return now;
}

rule("recover",w=>{
  const v=(name:string)=>w.value(name);
  const chest=w.body(10)!;
  const down=v("down");
  if(down<0){
    if(chest.touching.includes(1) && chest.position.y<.3)w.set("down",w.tick);
    return;
  }
  const time=w.tick-down-v("pause");
  if(time<0)return;
  let [alpha,knee,ankle,shoulder,elbow,neck]=reach(v,time);
  // Once the last neutral goal has taken effect and the torso is
  // upright, arm the contact trigger again. Keep the actual body state.
  if(time>413 && chest.position.y>1.22
     && w.body(22)!.touching.includes(1) && w.body(32)!.touching.includes(1)){
    w.set("down",-1);
    return;
  }
  // As the arms unload, bring the centre of mass back over the shoes.
  // The target moves with the feet after the fall. Its derivative
  // converts the reference from metres per tick to metres per second.
  if(time>138 && time<412){
    let centre=0, speed=0;
    for(const [id,m] of [[10,22],[11,5],[12,10],[20,7.4],[21,3.4],[22,1.2],[23,2.45],[24,2.05],
                        [30,7.4],[31,3.4],[32,1.2],[33,2.45],[34,2.05]]){
      const b=w.body(id)!;
      centre+=b.position.z*m/70;
      speed+=b.velocity.z*m/70;
    }
    if(time<275){
      const foot=(w.body(22)!.position.z+w.body(32)!.position.z)/2;
      const goal=.342*Math.exp(-(time-150)/26);
      const blend=smooth((time-138)/15)*smooth((275-time)/42);
      ankle+=blend*clip((centre-foot-goal-v("bias"))*v("gain")+(speed+goal*60/26)*v("rate"),-.2,.2);
    }
    // Absorb residual sway while the weight settles on the feet.
    if(time>255){
      const damp=smooth((time-255)/32)*smooth((412-time)/50);
      ankle+=damp*clip(Math.sign(speed)*Math.max(0,Math.abs(speed)-v("dead"))*v("rock"),-.032,.032);
    }
  }
  for(const j of [50,60]){
    w.motor(j,clip(alpha,-2.28,.69));
    w.motor(j+1,clip(knee,-.06,2.45));
    w.motor(j+2,clip(ankle,-.89,.87));
    w.motor(j+3,clip(shoulder,-2.85,1.3));
    w.motor(j+4,clip(elbow,-2.4,.08));
  }
  w.motor(41,clip(neck,-.45,.55));
});
