/// <reference path="../body/burden.ts" />

// Shared by Last Post and Two Bells Home. The game decides when the
// players lift, walk and lower. The same two rigs execute those steps.
function carryParcel(w:World, clock:number, finish:number, newest:number, past:number[]) {
  const box=w.body(4)!, val=(n:string)=>w.value(n);
  const departure=val("departure"), lane=val("lane"), ready=val("ready");
  const u=(clock-ready+val("lead"))/val("period");
  // Measure from the actual elbow pivots along the parcel's fore-aft
  // axis. The nearest upper arm needs clearance even when the box yaws.
  let nearest=1,mean=0;
  for(const id of [24,34,124,134]) {
    const arm=w.body(id)!;
    const axis=rotate(arm.rotation,v(0,1,0));
    const elbow=sum(arm.position,times(axis,.17));
    const depth=rotate(inv(box.rotation),minus(box.position,elbow)).z;
    mean+=depth*.25;
    nearest=Math.min(nearest,depth);
  }
  const span=mix(mean,nearest,.5);
  // Lower the wrists when the case rolls back. Bring them level again
  // for the handoff, then ease the upper arms clear of the parcel.
  const travel=ease((clock-205)/72)*ease((finish+135-clock)/85);
  const walking=ease((clock-ready+54)/54)*ease((finish+54-clock)/54);
  const tilt=cap(3.4*(.192-span),-.07,.15);
  // Reach over the stand as the legs bend. Take the change in elbow
  // height out of the squat so the parcel keeps descending smoothly.
  // Ease the elbows back as the stand takes the weight. Otherwise
  // they keep moving forward against the rear edge of the seated case.
  const reach=val("reach");
  const extend=.16*ease((clock-finish-30)/32)-.08*ease((clock-finish-110)/18);
  const squatDelta=.32*(Math.cos(reach+extend)-Math.cos(reach));
  const local={...w,tick:clock,value:(key:string)=>
    key==="trim" ? val(key)+travel*tilt :
    key==="reach" ? reach+(clock<ready ? -.07 : extend-.14*ease((clock-finish-118)/22)) :
    key==="squat" ? val(key)+squatDelta :
    key==="support_z" ? val(key)+travel*.018 :
    key==="lean" ? val(key)-walking*.01 :
    val(key)};
  function porter(base:number,x:number) {
    const posture=arms(local,base,x,finish);
    const s=Math.floor(u), at=6+((s%2+2)%2);
    const path:number[][]=[];
    for(let j=0;j<at+10;j++){
      const index=cap(newest-s+at+2-j,0,10);
      path.push([x,0,departure+past[index],0,0]);
    }
    // The leg nears full reach in front, on landing when going
    // forward and on push-off when stepping back.
    const advance=path[at+2][2]-path[at][2];
    const f=advance<0 ? 1-(u-s) : u-s;
    if(!advance || f<=.59) {
      follow(local,path,base,x,posture,undefined,at+u-s);
      return;
    }
    // Keep the planner's stance leg and arms. Collect the swinging leg's
    // three goals so we can soften extension without tipping the sole.
    const side=1-at%2;
    const hip=base+50+side*10, leg=base+20+side*10;
    let thighGoal=qx(0),ankleGoal=qx(0),kneeGoal=0;
    const motor=(id:number,angle:number)=>{
      if(id===hip+1)kneeGoal=angle;
      else w.motor(id,angle);
    };
    const ballMotor=(id:number,q:Quat)=>{
      if(id===hip)thighGoal=q;
      else if(id===hip+2)ankleGoal=q;
      else w.ballMotor(id,q);
    };
    follow({...local,motor,ballMotor},path,base,x,posture,undefined,at+u-s);

    // Near full extension the inverse kinematics can ask for a straight
    // knee in a single tick. Keep a little flex and blend in the actual
    // knee angle. Release both corrections as the foot takes the load.
    const thigh=w.body(leg)!,shin=w.body(leg+1)!,boot=w.body(leg+2)!;
    const knee=mul(inv(thigh.rotation),shin.rotation);
    // Either quaternion sign can represent this hinge angle.
    const angle=2*(knee.w<0 ? Math.atan2(-knee.x,-knee.w) : Math.atan2(knee.x,knee.w));
    const fade=ease((f-.59)/.13)*ease((1-f)/.085);
    const transfer=advance<0 ? .085 : .19;
    const flex=(Math.hypot(kneeGoal,.22)-kneeGoal)*ease((1-f)/transfer);
    const delta=fade*(flex+.19*(angle-kneeGoal-flex));

    // Brake the sole just above the floor, including motion from rotation.
    const sole=rotate(boot.rotation,v(0,-.045,0));
    const speed=sum(boot.velocity,cross(boot.angularVelocity,sole));
    const height=boot.position.y+sole.y;
    const brake=ease((.045-height)/.024)*fade;
    // The shorter push-off when backing up needs more damping.
    const gain=advance<0 ? 2 : 1;
    const dx=brake*cap(-speed.x*gain*.01,-.018,.018);
    const dz=brake*cap(speed.z*gain*.006,-.018,.018);
    w.ballMotor(hip,mul(mul(qz(dx),thighGoal),qx(dz-.5*delta)));
    w.motor(hip+1,cap(kneeGoal+delta,-.05,2.44));
    w.ballMotor(hip+2,mul(qx(-dz-.5*delta),mul(ankleGoal,qz(-dx))));
  }
  porter(0,-lane);
  porter(100,lane);
}
