// World-space step requests for the North Reach deck. The walker is a
// free set of 13 dynamic bodies. Only joint targets control its motion.
const crew = [1,10,11,12,20,21,22,23,24,30,31,32,33,34];

function stick(p:Player, slow:number) {
  let x=cap(Number(p.held("right"))-Number(p.held("left"))+p.value("stride_x")*.001,-1,1);
  let z=cap(Number(p.held("back"))-Number(p.held("forward"))+p.value("stride_y")*.001,-1,1);
  const length=Math.hypot(x,z);
  if (length<.17) return v(0,0,0);
  const amount=cap((length-.17)/.83,0,1)*(p.held("slow")?slow:1);
  return v(x*amount/length,0,z*amount/length);
}

// Sweep an inflated shoulder and boot envelope into the next landing.
// The deck limits also work where a section of railing is open.
function free(w:World, x:number, z:number, dx:number, dz:number, distance:number) {
  let step=distance;
  if (dx) step=Math.min(step, ((dx>0?8.41:-8.41)-x)/dx);
  if (dz) step=Math.min(step, ((dz>0?5.41:-27.41)-z)/dz);
  for (const [y,cross,r] of [[.14,0,.39],[.14,.20,.35],[.14,-.20,.35],
      [.72,0,.48],[1.01,0,.66],[1.01,.31,.51],[1.01,-.31,.51],
      [1.31,0,.48],[1.31,.31,.34],[1.31,-.31,.34],[1.63,0,.26]]) {
    const start=v(x+cross*dz,y,z-cross*dx);
    const end=v(start.x+dx*(distance+r),y,start.z+dz*(distance+r));
    const hit=w.raycast(start,end,crew);
    if (hit) step=Math.min(step,hit.distance-r);
  }
  return Math.max(0,step);
}

function nextPrint(w:World, old:number[], input:Vec3, side:number, fine:boolean) {
  const magnitude=Math.hypot(input.x,input.z);
  if (magnitude===0) return {goal:old, blocked:false};
  const [x,,z,a]=old;
  const dx=input.x/magnitude, dz=input.z/magnitude;
  const desired=Math.atan2(dx,dz)-a;
  const yaw=Math.atan2(Math.sin(desired),Math.cos(desired));
  const capYaw=w.value("gait_angle");
  const delta=fine || Math.abs(yaw)<.001?0:cap(yaw,-capYaw,capYaw);
  const next=a+delta;
  // The foot on the inside of a turn must clear its planted partner.
  const along=Math.cos(yaw-.5*delta), across=Math.sin(yaw-.5*delta);
  const stride=w.value("gait_travel")*magnitude;
  const room=across*side<0?.035:.105;
  // Gather the feet through a tight turn. Accelerating to a full stride
  // while either sole still points across the route can trip the shin.
  const turnLimit=mix(w.value("gait_travel"),.11,ease((Math.abs(delta)-.08)/.22));
  const distance=Math.min(stride,turnLimit,room/Math.max(.01,Math.abs(across)),along<0?.072:1);
  const move=free(w,x,z,dx,dz,distance);
  const advance=move<.003?0:move;
  return {goal:[x+dx*advance,0,z+dz*advance,next,0], blocked:move<distance-.001};
}

function walk(w:World, input:Vec3) {
  const align=approachHandle(w,input);
  if (align) input=v(0,0,-1);
  const gait=(name:string)=>w.value("gait_"+name);
  const period=gait("period"), preview=gait("preview");
  const time=w.tick+gait("lead")-gait("ready"), phase=time/period;
  const step=Math.floor(phase), upcoming=Math.floor((time+preview)/period);
  const age=Math.floor(time+preview)-upcoming*period;
  const commit=upcoming>=0 && age===0;
  const forecast=upcoming>=0 && age<preview;
  const active=!!(input.x || input.z);
  const fine=active?(align||w.player(1).held("slow")):!!w.value("walk_fine");
  if (active) w.set("walk_fine",Number(fine));
  const queued=v(w.value("walk_queue_x"),0,w.value("walk_queue_z"));
  const history:number[][]=[];
  for (let j=0;j<11;j++) {
    history.push([w.value("step_x"+j),0,w.value("step_z"+j),w.value("step_a"+j),0]);
  }
  if (forecast) {
    const start=commit?0:1;
    const origin=history[start];
    const request=align?handleStep(w,origin):active?input:queued;
    const side=upcoming%2===0?1:-1;
    let {goal,blocked}=nextPrint(w,origin,request,side,fine);
    // After both shoes have settled, plan the next turn from their
    // observed support centre. A few centimetres of lingering forward
    // error would otherwise become a sideways shove on a quarter turn.
    const resting=history.slice(0,5).every(row=>row[0]===origin[0] && row[2]===origin[2] && row[3]===origin[3]);
    const leaving=goal[0]!==origin[0] || goal[2]!==origin[2] || goal[3]!==origin[3];
    let recentered=false;
    if (resting && leaving) {
      const centre=along(w.body(22)!.position,w.body(32)!.position,.5);
      const ox=cap(centre.x-origin[0],-.09,.09), oz=cap(centre.z-origin[2],-.09,.09);
      if (Math.hypot(ox,oz)>.018) {
        for (const row of history) { row[0]+=ox; row[2]+=oz; }
        ({goal,blocked}=nextPrint(w,origin,request,side,fine));
        recentered=true;
      }
    }
    if (commit) history.unshift(goal);
    else history[0]=goal;
    for (let j=0;j<(commit||recentered?11:1);j++) {
      w.set("step_x"+j,history[j][0]);
      w.set("step_z"+j,history[j][2]);
      w.set("step_a"+j,history[j][3]);
    }
    w.set("walk_blocked",Number(blocked));
  }
  // Bank a short tap until the next free swing starts.
  const remain=forecast && age===preview-1?v(0,0,0):active?times(input,gait("tap")):queued;
  w.set("walk_queue_x",remain.x);
  w.set("walk_queue_z",remain.z);
  // Preserve the phase and the next free side while rolling the history.
  const at=6+((step%2+2)%2);
  const route:number[][]=[];
  for (let j=0;j<at+10;j++) route.push(history[cap(upcoming-step+at+2-j,0,10)]);
  // A work pose changes only the requested arm angles. The same
  // revolute motors and finite torque limits still drive each joint.
  const propose:(world:World)=>{shoulder:number,elbow:number,arm?:number}|undefined=workPose;
  const pose=propose(w);
  const controlled:World={
    ...w, value:gait,
    motor(id,angle,speed) {
      const arm=id===53||id===54?53:id===63||id===64?63:0;
      if (arm && pose && (pose.arm===undefined || pose.arm===arm)) {
        angle=id===arm?pose.shoulder:pose.elbow;
      }
      w.motor(id,angle,speed);
    }
  };
  follow(controlled,route,0,route[0][0],undefined,undefined,at+phase-step);
}

function engaged(w:World) {
  // A project may omit the interaction rule and its optional state.
  try { return w.value("working")===1; }
  catch { return false; }
}

function followView(w:World,p:Player,hip:Vec3,moving:boolean) {
  const camera=w.view(90)!;
  const x=mix(w.value("walk_cam_x"),hip.x,.125);
  const z=mix(w.value("walk_cam_z"),hip.z,.125);
  w.set("walk_cam_x",x);
  w.set("walk_cam_z",z);
  const high=p.pressed("look")?1-w.value("walk_high"):w.value("walk_high");
  w.set("walk_high",high);
  // When the hands go to work, come across the shoulder to the side
  // of the control. Keep the glove, handle and desk on the same axis.
  const work=capIf(w.value("walk_work"),engaged(w),1/34);
  w.set("walk_work",work);
  const focus=ease(work);
  // Hold the opening skyline until the player takes their first step.
  const old=w.value("walk_launch");
  const launch=old>0 || moving?Math.min(1,old+1/88):0;
  if (old!==launch) w.set("walk_launch",launch);
  const opening=.70*(1-ease(launch));
  const normal=along(v(x+.68,2.12,z+3.75+opening),v(x+2.23,2.08,z+.51),focus);
  const target=along(v(x+.16,mix(1.49,1.08,ease(launch)),z-.71+opening),v(x,1.24,z-.345),focus);
  const overhead=v(x+.26,4.52,z+.68);
  const centre=v(x,1.21,z);

  // The outer rays see a post before it reaches the centre of frame.
  // Allow the camera to settle before dropping behind the worker again.
  let avoid=Math.max(0,w.value("walk_avoid")-1);
  const right=times(v(normal.z-z,0,x-normal.x),.44/Math.hypot(normal.z-z,normal.x-x));
  for (const sign of [-1,0,1]) {
    const shift=times(right,sign);
    if (w.raycast(sum(centre,shift),sum(normal,shift),crew)) { avoid=49; break; }
  }
  w.set("walk_avoid",avoid);
  let rise=capIf(w.value("walk_rise"),!!high||avoid>0,1/38);
  // A low rail can hide both boots while the shoulder stays visible.
  // Leave room for the next heel strike, then watch from just above the rail.
  if (!high && !avoid && launch>.8 && work===0 && w.raycast(v(x,.05,z+.55),normal,crew)) {
    rise=Math.max(rise,Math.min(.63,w.value("walk_rise")+1/38));
  }
  let eye=along(normal,overhead,ease(rise));
  if (w.raycast(centre,eye,crew)) {
    // When the boom crosses a corner, use the lowest clear angle.
    let low=rise, top=1;
    for (let j=0;j<5;j++) {
      const probe=(top+low)*.5;
      if (w.raycast(centre,along(normal,overhead,ease(probe)),crew)) low=probe;
      else top=probe;
    }
    rise=top;
    eye=along(normal,overhead,ease(rise));
    if (w.raycast(centre,eye,crew)) eye=v(x+.015,4.52,z+.05);
  }
  w.set("walk_rise",rise);
  // Keep the boots in view as the boom crosses the middle of its arc.
  const t=ease(rise), aim=along(target,v(x+.09,1.09,z-.53),t);
  camera.look(eye,v(aim.x,aim.y,aim.z+.40*4*t*(1-t)));
}

function capIf(value:number,enabled:boolean,change:number) {
  return cap(value+(enabled?change:-change),0,1);
}

function control(w:World) {
  const p=w.player(1);
  const request=stick(p,w.value("gait_slow")/w.value("gait_travel"));
  const hip=w.body(12)!, chest=w.body(10)!;
  const face=rotate(chest.rotation,v(0,0,1));
  const norm=Math.max(.001,Math.hypot(face.x,face.z));
  const upright=chest.position.y>1 && rotate(chest.rotation,v(0,1,0)).y>.8;
  w.set("walk_x",hip.position.x);
  w.set("walk_z",hip.position.z);
  w.set("walk_face_x",face.x/norm);
  w.set("walk_face_z",face.z/norm);
  w.set("walk_speed",Math.hypot(hip.velocity.x,hip.velocity.z));
  w.set("walk_stable",Number(upright));
  walk(w,request);
  w.motor(41,.035);
  followView(w,p,hip.position,!!(request.x || request.z));
}

control(w);
stationAudio(w);
