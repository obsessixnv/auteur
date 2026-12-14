/// <reference path="../../../footwork.ts" />

// A row is the point of support between two footfalls, then its heading.
// Keep only recent commitments. Future goals are a forecast from live input.
function course(w: World) {
  const who = w.player(1);
  const val = (key: string) => w.value(key);
  // A full stick naturally loses some forward component when tilted
  // sideways. Use its radial travel in the forward sector.
  const pad=cap(-who.value("throttle")/1000,0,1);
  const reach=cap(Math.hypot(pad,who.value("steer")/1000),0,1);
  // Use the outer band of the stick for a full run. Inside it, ease
  // smoothly from standing through short steps as effort increases.
  const effort=mix(pad,reach,ease(pad/.64));
  // Three cadence ranges. Between double support and a running
  // stride, lengthening a step just a little can leave neither
  // a planted shoe nor enough time to land. Keep short strides
  // continuous and ease into the maximum walking stride.
  const walkEnd=val("walk_gate"), jogEnd=val("jog_gate");
  const width=walkEnd-val("walk_max");
  const start=walkEnd-2*width;
  const walk=effort-width*cap((effort-start)/(2*width),0,1)**2;
  const gate=effort<=walkEnd ? walk :
             effort<=jogEnd ? mix(val("quick_min"),val("quick_max"),(effort-walkEnd)/(jogEnd-walkEnd)) :
             Math.max(effort,mix(val("run_min"),.64,cap((effort-jogEnd)/(.64-jogEnd),0,1)));
  const requestedDrive=who.held("forward")?1:ease(gate/val("full"));
  const bearing = cap(Number(who.held("left"))-Number(who.held("right"))-
                    who.value("steer")/1000,-1,1);
  function request(key:string,amount:number,max:number){
    const value=val(key);
    const next=value+cap(amount-value,-max,max);
    if(next!==value)w.set(key,next);
    return next;
  }
  const period = val("period");
  const live = (w.tick + val("lead") - val("ready"))/period;
  // One period is a single step. Each leg swings once in two periods.
  const n = Math.floor(live), f = live-n;
  const commit = f*period < 1;
  // Finish the loaded stride on release. Once the next stride starts,
  // keep shortening the remaining ones. Steering and any renewed
  // forward request can revise the forecast on every tick.
  const coast=requestedDrive===0 && val("launched")!==0 && !commit && !val("braking");
  // A new stride during braking can pull the pelvis sideways as
  // load transfers between the shoes. Keep the request until the
  // swing foot passes under the hips. Once drive has fallen to zero
  // both shoes can support a new start earlier in the stride.
  const loading=val("launched") && val("braking") &&
                (f>.45 || (f<.4 && val("drive")>0));
  const queued=val("pending");
  const pending=loading ? requestedDrive||queued : 0;
  if(pending!==queued)w.set("pending",pending);
  const throttle=coast?val("drive"):loading?0:requestedDrive||queued;
  const braking=Number(throttle===0);
  if(braking!==val("braking"))w.set("braking",braking);
  const slowing=throttle<val("drive");
  // Forecast a falling throttle over the following steps. Each step
  // becomes a commitment only when its swing starts.
  const release=val("brake")/(period*val("travel"));
  const pace=request("drive",throttle,slowing?val("release")*release:val("slew"));
  const steer=request("turn",bearing,val("yaw_slew"));
  let distance = val("last");
  const points: number[][] = [];
  for (let j=7;j>=0;j--) points.push([val("p1_x"+j),val("p1_z"+j),val("p1_a"+j)]);
  const advance = (remaining=0) => {
    const [x,z,a]=points[points.length-1];
    const requested=slowing?Math.max(throttle,pace-val("predict_stop")*release*remaining):pace;
    distance += cap(requested*val("travel")-distance,-val("brake"),val("accel"));
    const turn = steer*val("angle")*Math.min(1,distance/val("travel")*2);
    points.push([x+distance*Math.sin(a+turn/2),z+distance*Math.cos(a+turn/2),a+turn]);
  };
  if (commit && n>=0) {
    advance();
    points.shift();
    w.set("last",distance);
    for(let j=0;j<8;j++){
      w.set("p1_x"+j,points[7-j][0]);
      w.set("p1_z"+j,points[7-j][1]);
      w.set("p1_a"+j,points[7-j][2]);
    }
  }
  for(let j=1;j<=7;j++){
    if(n+j<0)points.push(points[points.length-1]);
    else advance((j-f)*period);
  }
  return {points,n,f};
}

rule("run",w=>{
  const val=(name:string)=>w.value(name);
  const {points,n,f}=course(w);
  const period=val("period");
  const mark=(j:number)=>points[7+j];
  const distance=(j:number)=>Math.hypot(mark(j)[0]-mark(j-1)[0],mark(j)[1]-mark(j-1)[1]);
  const parked=(j:number)=>distance(j)+distance(j-1)<1e-6;
  function support(j:number){
    const [x,z,a]=mark(j-1);
    const offset=parked(j)?0:((j+n)%2===0?-1:1)*(val("sole")-val("inward"));
    return v(x+offset*Math.cos(a),0,z-offset*Math.sin(a));
  }

  // Constant-height balance reference, smoothed on either side of each
  // transfer. Use the derivative of the same reference for steering.
  const omega=val("omega")*period/60;
  let ref=support(-5),vel=v(0,0,0);
  for(let j=-4;j<=7;j++){
    const d=f-j, e=.5*Math.exp(-omega*Math.abs(d));
    const delta=minus(support(j),support(j-1));
    ref=sum(ref,times(delta,d<0?e:1-e));
    vel=sum(vel,times(delta,e*val("omega")));
  }
  const pace=cap(Math.hypot(vel.x,vel.z)*period/(60*val("travel")),0,1);
  const run=ease((pace-.18)/.77);

  // Ease from running to short walking steps as the stride contracts.
  const decel=ease((distance(-1)-distance(1))/.25);
  const reducing=val("launched")&&distance(1)<=distance(0)+1e-6&&distance(0)<=distance(-1)+1e-6;
  const crouch=ease((w.tick+val("lead"))/(val("ready")*.8));
  const yaw=mix(mark(-1)[2],mark(0)[2],f);
  const face=qy(yaw);
  const settling=reducing?cap(val("early")*decel+ease((.89-pace)/val("window")),0,1):0;
  const walk=mix(settling,val("walk"),val("stage_lag"));
  w.set("walk",walk);
  const lean=mix(.02,val("lean"),run)*crouch+val("stop_lean")*decel;
  const q=mul(face,qx(lean));
  const pelvis=w.body(12)!;
  let com=v(0,0,0),speed=v(0,0,0),upper=v(0,0,0);
  for(const [id,m] of [[10,22],[11,5],[12,10],[20,7.4],[21,3.4],[22,1.2],[23,2.45],[24,2.05],
                        [30,7.4],[31,3.4],[32,1.2],[33,2.45],[34,2.05]]){
    const body=w.body(id)!;
    com=sum(com,times(body.position,m/70));
    speed=sum(speed,times(body.velocity,m/70));
    if(id===10||id===11||id%10>2)upper=sum(upper,times(minus(body.position,pelvis.position),m));
  }

  // Finish over the actual contact patch after the last stride.
  if(!parked(0)&&val("launched")===0)w.set("launched",1);
  const closing=parked(0)&&val("launched")?ease((.32-pace)/.32):0;
  const midpoint=along(w.body(22)!.position,w.body(32)!.position,.5);
  ref.x=mix(ref.x,midpoint.x,closing*val("home"));
  ref.z=mix(ref.z,midpoint.z,closing*val("home"));
  const err=minus(com,ref),dv=minus(speed,vel);

  // A low-pass velocity error steers the landing. The separate lateral
  // component keeps a turn from narrowing the next step too much.
  const forwardAxis=rotate(face,v(0,0,1));
  const brake=cap(val("stopoffset")*decel+val("stoprate")*dot(dv,forwardAxis)*decel,-.1,.14);
  const acrossAxis=rotate(face,v(1,0,0));
  const lateral=mix(val("lateral"),dot(dv,acrossAxis),val("smoothing"));
  const residual=mix(val("residual"),dot(dv,forwardAxis),val("smoothing"));
  w.set("lateral",lateral);
  w.set("residual",residual);
  const advance=cap(val("speedplace")*residual+val("posplace")*dot(err,forwardAxis),-.09,.09);
  const crossError=dot(err,acrossAxis);
  const swayCatch=cap(val("speedcross")*lateral+val("poscross")*crossError,-.07,.07);
  const capture=cap(crossError+val("hold_time")*lateral,-.11,.11);
  const additional=walk*val("catch")*capture;
  const next=sum(times(forwardAxis,advance*(1-walk*val("short"))),
                 times(acrossAxis,swayCatch*(1-walk*val("narrow"))+additional));
  // As the last planned step ends, use stronger velocity damping and
  // a gentler pull toward the middle of the stance.
  const correction=sum(times(err,mix(val("balance"),val("rest_balance"),closing)),
                       times(dv,mix(val("rate"),val("rest_rate"),closing)));
  const travel=sum(times(err,val("place")),times(dv,val("velocity")));

  const sway=sum(times(err,val("crossplace")),times(dv,val("crossvel")));
  const catchPoint=sum(travel,times(acrossAxis,run*dot(acrossAxis,sway)));

  const up=rotate(inv(face),rotate(pelvis.rotation,v(0,1,0)));
  const rate=rotate(inv(face),pelvis.angularVelocity);
  const forward=rotate(inv(face),rotate(pelvis.rotation,v(0,0,1)));
  const turnRate=(mark(0)[2]-mark(-1)[2])*60/period;
  const heading=(1-walk*val("unwind"))*(val("heading")*forward.x+val("yawrate")*(rate.y-turnRate));
  const tilt=v(mix(val("pitch"),val("stop_pitch"),walk)*(up.z-lean)+mix(val("pitchrate"),val("stop_pitch_rate"),walk)*rate.x,heading,
              mix(val("bank"),val("stop_bank"),walk)*(-up.x)+mix(val("rollrate"),.025,walk)*rate.z);
  const wave=Math.sin(Math.PI*f)**2;
  const height=mix(.81,val("leg"),crouch)+run*(val("bounce")*(1-wave)-val("dip"));
  const refVy=-Math.PI*val("bounce")*run*60/period*Math.sin(2*Math.PI*f);
  const relief=cap(val("damp")*(speed.y-refVy*.66)+val("sag")*(pelvis.position.y-.175-height),-.02,.02);

  // Fold both knees as the support leg unloads.
  const tuck=run*val("tuck")*((1+Math.cos(Math.PI*2*(f-val("takeoff"))))*.5)**val("span");
  let centre=v(ref.x,.175+height-tuck,ref.z);
  function leg(side:number){
    const sign=2*side-1;
    const planted=(n+side)%2===0;
    const share=mix(-.106,-val("flight"),run)+walk*val("support");

    // At a run the old leg starts lifting before the other touches.
    // Continue its swing through the handoff so the toes do not snap.
    const swing=planted ? (f<.5?-1:1):0;
    const phase=cap((f-swing-share)/(1-2*share),0,1);
    const inset=cap((phase-run*val("inset"))/(1-2*run*val("inset")),0,1);
    const reach=inset*inset*(3-2*inset);
    // Ease the foot toward touchdown early to slow it before contact.
    const arrival=run*ease((phase-.66)/.18);
    const r=mix(reach,1,arrival*val("extend"));
    const transfer=parked(0)?.5:.5+.5*ease(Math.min(f,1-f)/.14);
    const soften=(planted?transfer:1-transfer)*run*relief;
    const lift=parked(swing)?0:Math.sin(Math.PI*phase)**2;
    const a=mark(swing-2),b=mark(swing);
    const angle=mix(a[2],b[2],r);
    const yaw=qy(angle);
    const toe=val("toe")*run*Math.sin(2*Math.PI*phase)*ease((1-phase)/.45);
    const surface=mul(yaw,qx(toe));
    const pressure=run*val("bias");
    const goal=sum(v(mix(a[0],b[0],r),val("lift")*lift+soften,mix(a[1],b[1],r)),
                   rotate(yaw,v(sign*(val("sole")+(run*val("spread")+walk*val("room"))*lift),0,-pressure)));
    const foot=w.body(22+10*side)!;
    const actual=minus(foot.position,rotate(foot.rotation,v(0,.045,0)));
    const transit=parked(swing)?0:ease((phase-.025)/.17)*ease((1-phase-.025)/.17);
    const grip=mix(mix(val("follow"),.70,walk),val("hold"),closing)*(1-lift)*mix(1,val("swinggrip"),transit);

    // Do not drop a foot placement correction abruptly halfway
    // through the support interval.
    const transition=ease((1.44-f+swing)/val("settle"));
    const carry=parked(swing)?0:(1-grip)*ease(phase/.65)*transition;
    const dx=grip*(actual.x-goal.x)+carry*cap(catchPoint.x,-.075,.075);
    const dz=grip*(actual.z-goal.z)+carry*cap(catchPoint.z,-.12,.12);
    const plan=sum(sum(goal,v(dx,0,dz)),rotate(yaw,v(0,0,brake*carry)));
    const landing=parked(swing)?0:ease((phase-.22)/.42)*transition;
    const across=times(acrossAxis,walk*val("tread")*Math.max(0,sign*capture)*sign);
    const requested=sum(plan,times(sum(next,across),landing));
    const other=w.body(32-10*side)!;
    const axis=rotate(yaw,v(sign,0,0));
    const turn=mul(pelvis.rotation,inv(q));
    const predicted=sum(pelvis.position,rotate(turn,minus(requested,centre)));
    const clearance=dot(axis,minus(predicted,other.position));

    // A turn can put the trailing toe directly behind the planted heel.
    // Open the hip early if the pelvis lags the requested heading.
    const peeling=ease((phase-.02)/.13)*ease((.49-phase)/.21);
    const headingGap=cap(sign*forward.x-val("threshold"),0,.24);
    const returning=sign*(crossError-val("anticipate")*lateral);
    const recovery=cap(returning-val("drift"),0,.08);
    const clearanceStep=cap(val("clearance")*headingGap+val("redirect")*recovery,0,.083);
    const room=run*(val("avoid")*lift*cap(.20-clearance,0,.12)+peeling*clearanceStep)
       +walk*lift*val("widen")*cap(.19-clearance,0,.08);
    const ground=sum(requested,times(axis,room));
    const ankle=sum(ground,rotate(surface,v(0,.09,0)));
    const hip=sum(centre,rotate(q,v(sign*.108,-.085,0)));
    const d=rotate(inv(yaw),minus(ankle,hip));

    // Two-segment inverse kinematics. Keep a little knee flexion at full
    // reach so a missed landing does not demand an instant straight leg.
    const bend=(.81**2-dot(d,d))/(.82*.40);
    const soft=run*val("soft");
    const rounded=.5*(bend+soft+Math.hypot(bend-soft,soft));
    const knee=Math.acos(cap(1-rounded,-1,1));
    const thigh=Math.atan2(-d.z,Math.hypot(d.x,d.y))-Math.atan2(.40*Math.sin(knee),.41+.40*Math.cos(knee));
    const qt=mul(yaw,mul(qz(Math.atan2(d.x,-d.y)),qx(thigh)));
    const hinge=sum(hip,rotate(qt,v(0,-.41,0)));
    const qs=mul(qt,qx(knee));
    const mid=along(hip,hinge,.5), shin=along(hinge,ankle,.5), shoe=along(ankle,ground,.5);
    const moment=sum(sum(times(mid,7.4),times(shin,3.4)),times(shoe,1.2));
    const transferTime=Math.min(f,1-f);
    const stance=parked(0)?.5:.5+.5*ease(transferTime/.08);
    const estimated=planted?val("reaction")*ease(transferTime/.16):0;
    const load=mix(planted?stance:1-stance,estimated,run);
    const cop=sum(ground,rotate(yaw,v(-sign*val("inward"),0,pressure)));
    return {side,sign,load,hip,hinge,ankle,qt,qs,knee,moment,cop,mid,shin,shoe,surface,transit};
  }

  // Offset the pelvis by the moments of the limbs about the desired COM.
  for(let k=0;k<2;k++){
    const torso=sum(times(centre,46),along(rotate(q,v(0,10.972,0)),upper,run*val("upper")));
    const mass=sum(torso,sum(leg(0).moment,leg(1).moment));
    centre.x+=(ref.x-mass.x/70)*1.22;
    centre.z+=(ref.z-mass.z/70)*1.22;
  }
  // As the foot targets settle, solve around the measured centre of mass.
  const track=mix(mix(val("track"),val("stop_track"),walk),1,closing);
  centre.x+=track*err.x;
  centre.z+=track*err.z;
  const group=[leg(0),leg(1)];

  // Estimate the moment of ground reaction about the ankle, knee and
  // hip. This only biases the angle requests to the capped joint motors.
  const pivot=along(group[0].cop,group[1].cop,group[1].load/(group[0].load+group[1].load||1));
  const reaction=v((ref.x-pivot.x)/.95,1,(ref.z-pivot.z)/.95);
  for(const l of group){
    const joint=50+10*l.side;
    const contact=sum(l.cop,v(cap(correction.x,-.09,.09),0,cap(correction.z,-.12,.12)));
    const force=times(reaction,70*9.81*l.load);
    const gravity=(r:Vec3,m:number)=>cross(r,v(0,-9.81*m,0));
    function oppose(point:Vec3,level:number){
      let moment=sum(cross(minus(contact,point),force),gravity(minus(l.shoe,point),1.2));
      if(level>0)moment=sum(moment,gravity(minus(l.shin,point),3.4));
      if(level>1)moment=sum(moment,gravity(minus(l.mid,point),7.4));
      return times(moment,-1);
    }
    const footTorque=oppose(l.ankle,0);
    const kneeTorque=rotate(inv(l.qt),oppose(l.hinge,1)).x;
    const hipTorque=oppose(l.hip,2);
    // The measured shin pitch predicts the sole angle at contact.
    const shin=w.body(21+10*l.side)!;
    const projected=mul(small(times(shin.angularVelocity,.009)),shin.rotation);
    const keep=mul(projected,inv(l.qs));
    const local=rotate(inv(face),keep);
    const flat=small(rotate(face,times(v(local.x*val("solepitch"),0,0),-2*Math.sign(keep.w)*l.load*run)));
    const ankle=mul(inv(l.qs),mul(flat,mul(small(times(footTorque,mix(val("ankle_bias"),1.09,walk)/3000)),l.surface)));
    const aim=mul(inv(pelvis.rotation),q);
    const swingError=v(aim.x*mix(val("aim"),val("stop_aim"),walk),
                       aim.y*val("orient"),
                       aim.z*mix(val("level"),val("stop_level"),walk));
    const counter=times(swingError,Math.sign(aim.w));
    const contactWeight=w.touching(22+10*l.side,1)?1:0;
    const measured=mix(l.load,contactWeight,run*val("sense"));
    const pelvisError=mul(small(times(tilt,measured)),
      small(times(counter,parked(0)?0:2*l.transit)));
    const hip=mul(pelvisError,mul(inv(q),mul(small(times(hipTorque,mix(val("hip_bias"),.89,walk)/4400)),l.qt)));
    w.ballMotor(joint,hip);
    w.motor(joint+1,cap(l.knee+mix(val("knee_bias"),1.01,walk)*kneeTorque/4600,-.05,2.44));
    w.ballMotor(joint+2,ankle);
    w.motor(joint+3,-l.sign*val("arm")*Math.cos(Math.PI*(n+f+val("phase")))*pace);
    w.motor(joint+4,-.23*crouch-val("elbow")*pace);
  }
  w.motor(40,cap(run*(-val("waist")*up.x+val("waistrate")*rate.z),-.35,.35));

  const camera=w.view(90);
  if(camera){
    const p=pelvis.position;
    const focus=sum(v(p.x,camera.target.y,p.z),times(forwardAxis,.28));
    const target=along(camera.target,focus,.14);
    const boom=rotate(qy((mark(0)[2]-mark(-1)[2])/period),minus(camera.position,camera.target));
    camera.look(sum(target,boom),target);
  }
});
