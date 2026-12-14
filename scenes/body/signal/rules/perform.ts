/// <reference path="../../helm/steer.ts" />
/// <reference path="../../clips.ts" />

// Sitting is a continuing intent. Keep only the goals, never the pose,
// so removing the bench still removes the support under the actor.
function onBench(w:World, p:Player): World {
  const hasSeat = w.value("seated") === 1;
  const hinges = [41,51,53,54,61,63,64];
  const balls = [50,52,60,62];
  const drives = (j:number) => p.value("stage_motor_"+j);
  const legs = [50,51,52,60,61,62].some(j => drives(j)!==0);
  if (legs || p.held("stage_clip_sit")) {
    const seated = p.held("stage_clip_sit") && w.touching(20,2) && w.touching(30,2)
      && hinges.every(j=>drives(j)===1) && balls.every(j=>drives(j)===2);
    if (hasSeat!==seated) w.set("seated", Number(seated));
    if (seated) {
      // Integers in millionths are exact world values, including zero.
      function save(field:string) {
        const sample = p.value("stage_motor_"+field);
        if (w.value("seat_"+field)!==sample) w.set("seat_"+field, sample);
      }
      for (const id of hinges) save(id+"_angle");
      for (const id of balls)
        for (const axis of ["x","y","z","w"]) save(id+"_"+axis);
    }
    return performing(w, p);
  }
  if (!hasSeat) return performing(w, p);

  // Later gestures can take over individual upper-body joints. An
  // instruction to the legs replaces this posture as a whole.
  function sample(id:number, field:string) { return w.value("seat_"+id+"_"+field); }
  return {
    ...w,
    motor(id, angle, speed) {
      const idle = hinges.includes(id) ? sample(id,"angle")*1e-6 : angle;
      const raw = clipHinge(p,id,idle);
      if (drives(id)===1 && (p.held("stage_clip_wave") || p.held("stage_clip_point"))) {
        // Start a standing gesture over the knees. Derive a smooth
        // rise from the upper arm channel and use the elbow excursion
        // for the wave. Counter the rotating forearm at the shoulder.
        const raised = -clipHinge(p,63,0);
        const flexion = -clipHinge(p,64,-.23)-.23;
        if (p.held("stage_clip_wave")) {
          const lift = .223*cap(raised/.23,0,1)
             +.354*cap((raised-.23)/1.07,0,1)
             +.423*cap((raised-1.30)/.872,0,1);
          const extension = lift*lift*(3-2*lift);
          const flick = (flexion-.79)*ease((raised-1.5)/.61);
          if (id===63) {
            // The shoulder is still rotating when the elbow slows at
            // the end of a stroke. Measure both hinges about the arm's
            // local axis and let the shoulder follow through.
            const arm = w.body(33)!;
            const frame = inv(arm.rotation);
            const elbow = minus(w.body(34)!.angularVelocity,arm.angularVelocity);
            const shoulder = minus(arm.angularVelocity,w.body(10)!.angularVelocity);
            const elbowRate = cap(rotate(frame,elbow).x,-12,12);
            const shoulderRate = cap(rotate(frame,shoulder).x,-12,12);
            const rise = extension + .35*(1-extension)*extension*extension*extension;
            const counter = (.439 - .035*flick)*flick
              + (.0022*extension - .0056*flick)*elbowRate
              + .0039*shoulderRate*extension;
            return w.motor(id,idle - rise + counter,speed);
          }
          if (id===64) return w.motor(id,idle - .921*extension - 1.148*flick,speed);
          if (id===41) return w.motor(id,mix(idle,raw,extension*.12),speed);
        } else {
          const reach = cap(raised/1.60,0,1);
          const weight = reach*reach*(3-2*reach);
          if (id===63) return w.motor(id,idle - .386*raised,speed);
          if (id===64) return w.motor(id,mix(idle,raw,weight),speed);
          if (id===41) return w.motor(id,mix(idle,raw,weight*.25),speed);
        }
      }
      w.motor(id,raw,speed);
    },
    ballMotor(id, rotation, rate) {
      let idle = rotation;
      if (balls.includes(id)) {
        const x=sample(id,"x"), y=sample(id,"y"), z=sample(id,"z"), q=sample(id,"w");
        const scale = 1/Math.hypot(x,y,z,q);
        idle = {x:x*scale,y:y*scale,z:z*scale,w:q*scale};
      }
      w.ballMotor(id,clipBall(p,id,idle),rate);
    }
  };
}

rule("perform", w => {
  const actor = onBench(w, w.player(1));
  actor.motor(41, 0);
  steer(actor, 1, 0);
});
