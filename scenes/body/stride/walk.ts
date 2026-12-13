// The targets are hinge angles and rates. A sole still has to find
// support through the contact solver for the body to travel.
function bound(x: number, a: number, b: number) {
  return Math.max(a, Math.min(b, x));
}

function smooth(x: number) {
  const u = bound(x,0,1);
  return u*u*u*(10 + u*(-15+6*u));
}

function axisPitch(q: Quat) {
  return Math.atan2(2*(q.w*q.x + q.y*q.z), 1-2*(q.x*q.x + q.z*q.z));
}

function walk(w:World, base: number, t:number) {
  const val=(name:string)=>w.value(name);
  const get=(i:number)=>w.body(base+i)!;
  const pelvis=get(12), chest=get(10);
  const p=axisPitch(pelvis.rotation);
  const roll=2*(chest.rotation.w*chest.rotation.z - chest.rotation.x*chest.rotation.y);
  const n=val("steps"), period=val("ticks"), start=val("prepare");
  const ramp=val("ramp"), step=val("goal")/(n-ramp);
  const run=(s:number)=>s <= 0 ? 0 : s<ramp ?
      (s-ramp/Math.PI*Math.sin(Math.PI*s/ramp))/2 : s-ramp/2;
  const travel=(s:number)=>step*(s>n/2 ? n-ramp-run(n-s) : run(s));
  const footprint=(i:number)=>i<=0 ? 0 : i>=n-1 ? val("goal") : travel(i+0.5);
  const clock=(t-start)/period;
  const v=(travel(clock+0.01)-travel(clock-0.01))*30/period;
  const dz=pelvis.position.z-0.085*Math.sin(p)-travel(clock);
  let mv=22*chest.velocity.z+5*get(11).velocity.z+10*pelvis.velocity.z;
  for(let id of [20,30]) {
    mv+=7.4*get(id).velocity.z + 3.4*get(id+1).velocity.z + 1.2*get(id+2).velocity.z +
        2.45*get(id+3).velocity.z + 2.05*get(id+4).velocity.z;
  }
  const dv=mv/70 - v;
  const crouch=smooth(t/start);
  const walking=crouch*smooth(n-clock+0.6);
  const left=n-clock;
  const braking=smooth((ramp+val("early")-left)*0.63)*smooth((left+0.9)/1.4);
  const settle=smooth(1+left/val("ease"));
  // Oppose residual sway once both feet are flat. Centre-of-mass
  // velocity filters the angular shock of the recent heel strike.
  const rock=(1-settle)*bound(val("rock")*mv/70,-0.032,0.032);
  const lean=val("pitch")*walking-val("back")*braking;
  const posture=bound(val("trunk")*(p-lean)+val("trunk_rate")*pelvis.angularVelocity.x,-0.23,0.23);
  const push=smooth(t/(start*0.55))*smooth(1+val("push")-clock);
  const catchUp=bound(val("fore")*dz+val("velocity")*dv-val("drive")*push+val("brake")*braking,-0.16,0.16);
  // Under braking, balance over the feet rather than the centre of
  // the lane. Lengthen the leg on the low side of the pelvis.
  const blendStop=smooth((clock - Math.min(val("cruise"),n-ramp-1.4))/2.0);
  const a=pelvis.rotation;
  const bank=2*(a.w*a.z+a.x*a.y);
  const rate=pelvis.angularVelocity.z;
  const level=blendStop*bound(-val("level")*bank-val("damp")*rate,-0.021,0.021);
  const shift=(val("shift")*pelvis.position.x+val("lateral")*pelvis.velocity.x)*(1-blendStop)
    +blendStop*(-val("balance")*bank-val("sway")*rate+val("lean_stop")*pelvis.velocity.x);
  w.motor(base+40, bound(val("roll")*walking*Math.sin(Math.PI*(clock+val("phase"))) -0.2*roll+shift*settle,-0.4,0.4));

  for(let side=0;side<2;side++) {
    const sign=2*side-1, joint=base+50+side*10;
    const leg=20+10*side;
    const foot=get(leg+2), heel=axisPitch(foot.rotation);
    const d=foot.position.z + 0.045*Math.sin(heel) - pelvis.position.z+0.085*Math.sin(p);
    function plan(time:number) {
      const u=(time-start)/period;
      const s=bound(Math.floor(u),0,n-1);
      const swing=(s+side)%2===1;
      const phase=bound(u-s,0,1);
      const wave=Math.sin(Math.PI*phase)**2;
      const blend=smooth(time/start)*smooth(1+(n-u)/val("ease"));
      const footZ=swing ? footprint(s-1)+smooth(phase)*(footprint(s+1)-footprint(s-1)) : footprint(s);
      const support=u<0 || u>n ? 0.5 : swing ? 0 : 1;
      const lead=(time-t)/60;
      const predicted=d-(mv/70)*lead;
      const desired=footZ-travel(u);
      const target=desired+bound(val("stride")*dv+braking*(val("plant")+val("finish")*dv),-0.23,0.23)*smooth((phase-0.18)/0.42);
      const reach=bound(desired+val("tracking")*((support>0 ? predicted :
        predicted + smooth(phase/0.4)*(target-predicted))-desired),-0.42,0.42);
      const down=0.81-(0.81-val("hips"))*blend*blend+val("bounce")*wave-(swing?val("lift")*wave:0)+level*sign*blend;
      // The thigh and calf measure 41 and 40 cm between their pins.
      const knee=Math.acos(bound((down*down+reach*reach-0.41**2-0.40**2)/(2*0.41*0.4),-1,1));
      const thigh=Math.atan2(-reach,down)-Math.atan2(0.40*Math.sin(knee),0.41+0.40*Math.cos(knee));
      return [(thigh-p+support*(posture+val("brace")*push))*settle, (knee-support*val("bend")*walking)*settle,
              (-thigh-knee+support*(catchUp+val("ankle")*walking))*settle+rock,
              -sign*val("arms")*Math.cos(Math.PI*u)*walking+val("tilt")*walking];
    }
    const now=plan(t+val("lead")), next=plan(t+val("lead")+1);
    const lo=[-2.28,-0.06,-0.89,-2.85], hi=[0.69,2.45,0.87,1.3];
    for(let i=0;i<4;i++) {
      w.motor(joint+i,bound(now[i],lo[i]+0.001,hi[i]-0.001),
              bound(val("speed")*60*(next[i]-now[i]),-8,8));
    }
    w.motor(joint+4,-0.32*walking);
  }
}

rule("course", w=>{
  walk(w,0,w.tick);
  const cam=w.view(90);
  const z=w.body(12)!.position.z;
  if (cam) cam.look({x:3.35,y:1.3,z:z+1.8},{x:0,y:0.87,z});
});
