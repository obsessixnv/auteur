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
      w.motor(id, clipHinge(p,id,idle), speed);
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
