/// <reference path="../../body/burden.ts" />

// No joint joins either worker to the parcel. The two sets of elbows
// have to arrive together and keep the load level under gravity.
function freight(w:World) {
  const box=w.body(4)!, val=(n:string)=>w.value(n);
  const a=w.player(1), b=w.player(2);
  const together=a.held("grab") && b.held("grab");
  const departure=val("departure"), lane=val("lane");
  const t=w.tick;
  let start=val("lift_at");
  if(!start && together){
    start=t+1;
    w.set("lift_at",start);
    w.soundAt("stamp",box.position,.66);
  }
  const clock=start?t-start+1:0;
  const period=val("period"), ready=val("ready"), ahead=40;
  const time=clock-ready, u=(time+val("lead"))/period;
  const stride=val("stride");
  const signed=(p:Player)=>Math.sign(Number(p.held("forward"))-Number(p.held("back"))-
      (Math.abs(p.value("throttle"))>400?p.value("throttle"):0));
  const lead=signed(a), other=signed(b);
  let stop=val("lower_at");
  if(start&&!together&&!stop) {
    // Finish any step already under way and bring the trailing boot up.
    stop=ready+Math.max(0,Math.ceil((time+ahead)/period)+1)*period;
    w.set("lower_at",stop);
  }
  const newest=Math.floor((time+ahead)/period);
  let steps=val("steps");
  const past:number[]=[];
  for(let i=0;i<11;i++)past.push(val("print"+i));
  if(newest>=0&&(time+ahead)%period===0) {
    const take=!stop && lead===other?lead:0;
    steps+=take;
    if(take) {
      w.set("steps",steps);
      w.soundAt(steps%2===0?"d":"a",box.position,.085);
    }
    past.unshift(steps*stride);
    for(let i=0;i<11;i++) if(past[i]!==val("print"+i))w.set("print"+i,past[i]);
  }
  const finish=stop||clock+2*ready;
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
  const hands=(n:number)=>w.touching(4,n+24)||w.touching(4,n+34);
  const table=w.touching(4,5)&&w.touching(4,8);
  const up=(n:number)=>w.body(n+12)!.position.y>.64 &&
        rotate(w.body(n+10)!.rotation,v(0,1,0)).y>.77;
  const held=hands(0)&&hands(100);
  if(held && !table && !w.touching(4,2) && !w.touching(4,3)) {
    w.set("supported",val("supported")+1);
    if(!val("loaded")){
      w.set("loaded",1);
      w.soundAt("bell",box.position,.76);
    }
  }
  const travelling=held && Math.abs(box.velocity.z)>.1;
  if(travelling)w.set("walked",val("walked")+1);
  const settled=table && !hands(0) && !hands(100) && Math.hypot(box.velocity.x,
    box.velocity.y,box.velocity.z)<.06;
  const rest=settled?val("landed")+1:0;
  if(rest!==val("landed"))w.set("landed",rest);
  if(!w.outcome && !val("delivered")) {
    if(box.position.y<.85||!up(0)||!up(100)||(stop && clock>stop+350 && !table)) {
      w.report("lost");
      w.sound("miss");
    } else if(stop && rest>=45 && val("supported")>=480 && val("walked")>=300 && val("order")){
      w.set("posted",val("posted")+1);
      w.set("delivered",1);
      w.sound("finish");
      for(const x of [-.65,.65])w.effect("sparks",v(x,box.position.y,box.position.z));
    }
  }
  const gap=Math.round((w.body(5)!.position.z-.44-(departure+stride*steps))/stride);
  const label=!start?"HOLD E + ENTER":stop?"LOWERING":clock<ready-ahead?
        "LIFT TOGETHER":gap===0?"LET GO OF BOTH GRIPS":gap>0?
        "W + UP   "+gap+" STEPS":"S + DOWN   "+(-gap)+" BACK";
  const action=(p:Player)=>!p.held("grab")?"OPEN":signed(p)>0?"WALK":signed(p)<0?"BACK":"HOLD";
  w.button("crew_a","1  "+action(a),{x:10,y:324,width:122,height:26});
  w.button("crew_b","2  "+action(b),{x:508,y:324,width:122,height:26});
  w.button("hint",w.outcome?"FREIGHT LOST":label,{x:136,y:324,width:368,height:26});
  w.button("title","02  PRIORITY MAIL    20 KG",{x:10,y:10,width:342,height:24});
  const f=ease((clock-20)/310), walk=ease((box.position.z-departure-.3)/4.48);
  const angle=.57+.65*f-.84*walk;
  w.view(90)!.look(v(4.2*Math.sin(angle),1.69+.66*f+.55*walk,
      box.position.z+4.2*Math.cos(angle)),v(0,1.02,box.position.z+.4));
}

rule("weather",w=>{
  if(w.value("stage")===1 && !w.tick) {
    w.music("waltz",.36);
    w.ambience("valley",.68);
  }
});

rule("freight",w=>{
  if(w.value("stage")===2)freight(w);
});
