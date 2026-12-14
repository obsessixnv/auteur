/// <reference path="../../../footwork.ts" />

// Both legs take the load. Only the springs can push back against it.
function springStride(w:World,canJump=true){
  const g=(key:string)=>w.value(key);
  const p=w.player(1);
  let start=g("p1_start");
  const pelvis=w.body(12)!;
  if(canJump&&p.pressed("jump")&&(start<0||w.tick-start>130)){
    start=w.tick;
    w.set("p1_start",start);
  }
  const time=start<0?-1:w.tick-start;
  // A stationary counter-movement, then unload and gather the legs.
  const k=g("knee"), lean=g("lean");
  const prep=ease(time/g("pre"));
  const launch=cap((time-g("pre"))/g("drive"),0,1);
  const t=time-g("pre")-g("drive");
  const extend=ease(launch);
  const collect=ease(t/g("air"));
  const reach=ease((t-g("air"))/g("relax"));
  const rest=ease((t-31)/40);
  const cushion=g("cushion")*ease((t-26)/7)*ease((50-t)/15);
  // Estimate the height at the end of flight from measured momentum.
  // Reach farther when the centre is high. A lower trajectory needs
  // a deeper knee bend so the shoe meets the deck more gently.
  const adapt=g("gather")*ease((t-13)/(g("late")-13))*ease((g("late")+g("window")-t)/9);
  let mass=0, momentum=0, height=0, climb=0;
  if(adapt>0||time>=56&&time<=69){
    for(const [id,m] of [[10,22],[11,5],[12,10],[20,7.4],[21,3.4],[22,1.2],[23,2.45],[24,2.05],
                        [30,7.4],[31,3.4],[32,1.2],[33,2.45],[34,2.05]]){
      const b=w.body(id)!;
      mass+=(b.position.z-pelvis.position.z)*m;
      momentum+=b.velocity.z*m;
      height+=b.position.y*m;
      climb+=b.velocity.y*m;
    }
  }
  const remaining=(70-time)/60;
  const landing=(height+remaining*climb)/70-4.905*remaining*remaining;
  // Freeze the prediction at the end of the descent. Contact changes
  // vertical velocity abruptly and must not fire a second extension.
  const bias=time>69?g("p1_fold"):cap(g("sink")*(g("touch")-landing),-.28,.24);
  if(time===69)w.set("p1_fold",bias);
  // A low trajectory can carry the feet well ahead of the mass.
  // Read that overshoot before reaching down, and draw the legs back
  // under the body. The last part of the correction eases out on load.
  let beyond=g("p1_reach");
  if(time===64){
    const feet=.5*(w.body(22)!.position.z+w.body(32)!.position.z);
    const over=feet-(pelvis.position.z+mass/70);
    beyond=cap((over-.012)/.015,0,1.3)*ease((.988-landing)/.01);
    w.set("p1_reach",beyond);
  }
  const redirect=beyond*ease((time-64)/5)*ease((82-time)/11);
  const fold=bias*ease((time-56)/7)*ease((78-time)/8);
  // Absorb a late catch. The hips can sink while the chest is
  // already leaning back. Let the body rise more slowly in that case.
  let sag=g("p1_sag");
  if(time===76){
    sag=cap((.918-pelvis.position.y)/.022,0,1.42);
    w.set("p1_sag",sag);
  }
  const save=sag*ease((time-79)/9)*ease((112-time)/20);
  const knee=g("stay")*save+g("flexion")*redirect+fold+cushion+mix(mix(mix(k*prep,g("extend"),extend),g("tuck"),collect),g("plant"),reach)*(1-rest);
  const tilt=save*g("ahead")+redirect*g("upright")+mix(mix(mix(lean*prep,g("lunge"),extend),g("brace"),collect),g("flick"),reach)*(1-rest);
  const ahead=redirect*g("under")+mix(mix(g("shift")*prep,g("shear"),extend),g("catch"),collect)*(1-reach);
  const toe=mix(g("toe")*ease((launch-.25)/.75),0,collect);
  const s=knee/2+ahead;
  const arm=save*g("swing")+mix(g("back")*prep,g("pull"),ease((time-g("pre")+g("early"))/(g("drive")+g("early"))))*(1-reach);
  const up=rotate(pelvis.rotation,v(0,1,0));
  const balance=(g("pitch")*(up.z-tilt)+g("rate")*pelvis.angularVelocity.x)*(1-collect+reach);
  // Absorb the residual swing over the newly planted pair. These
  // are opposing ankle moments, bounded by the original 95 N m.
  const brake=ease((t-g("recover"))/10);
  const rate=pelvis.angularVelocity;
  const steady=small(v(brake*cap(g("hold")*up.z+g("damp")*rate.x,-.036,.036),0,
                       brake*cap(-g("hold")*up.x+g("damp")*rate.z,-.036,.036)));
  // In flight the joint targets cannot turn the whole character.
  // Bring the feet towards the landing point relative to the moving
  // centre of mass, allowing the knees to bend as load comes back.
  let hip=s-knee-tilt+balance;
  let ankle=toe-s;
  if(adapt>0) {
    const offset=.085*up.z + mass/70 + g("land")*momentum/70;
    const length=Math.sqrt(.41**2+.40**2+.328*Math.cos(knee));
    const leg=-Math.asin(cap(offset/length,-.8,.8))-Math.atan2(.40*Math.sin(knee),.41+.40*Math.cos(knee));
    hip=mix(hip,leg-Math.atan2(up.z,up.y)-g("rewind")*rate.x,adapt);
    ankle=mix(ankle,g("angle")-leg-knee,adapt);
  }
  for (const id of [50,60]) {
    w.ballMotor(id,qx(hip));
    w.motor(id+1,cap(knee,-.05,2.44));
    w.ballMotor(id+2,mul(steady,qx(cap(ankle+redirect*g("pivot"),-.88,.88))));
    w.motor(id+3,cap(arm,-2.8,1.28));
    w.motor(id+4,-.17*prep*(1-rest));
  }
  w.motor(40,cap(g("waist")*save,-.38,.38));
  w.motor(41,-.5*tilt);
}
