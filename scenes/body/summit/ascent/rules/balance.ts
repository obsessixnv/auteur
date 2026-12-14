/// <reference path="../../../footwork.ts" />

// Each footprint gives centre X, elevation, Z, heading and slope.
// Include the supporting sole's toe roll and load transfer on a tall step.
function ascend(w:World, stones:number[][], origin:number, live:number, rampStart:number){
  const val=(name:string)=>w.value(name);
  const ready=val("ready"), period=val("period"), N=stones.length-2;
  const width=val("width"), time=w.tick+val("lead");
  const u=live;
  const i=cap(Math.floor(u),0,N-1), f=cap(u-i,0,1);
  function print(k:number){
    const [x,y,z,face,ramp]=stones[k+2];
    const off=(k%2===0 ? 1 : -1)*val("plant");
    return {sole:v(x+off*Math.cos(face),y,z-off*Math.sin(face)),face,ramp};
  }
  // A live route ends in a pair of parked shoes until a new
  // command is booked. Leave weight on both through that interval.
  function parked(k:number) {
    const a=stones[k],c=stones[k+2];
    return a[0]===c[0] && a[1]===c[1] && a[2]===c[2] && a[3]===c[3];
  }
  // The reference COM is the two-sided exponential average of successive
  // centres of pressure in a constant-height inverted pendulum.
  function support(k:number){
    if(k<0)return v(origin,0,stones[0][2]);
    if(k>=N)return along(print(N-2).sole,print(N-1).sole,.5);
    if(parked(k))return along(print(k-2).sole,print(k-1).sole,.5);
    return print(k-1).sole;
  }
  function closing(k:number){
    const from=stones[k+1], to=stones[k+2];
    return from[0]===to[0] && from[2]===to[2] && !parked(k);
  }
  const omega=val("omega")*period/60;
  function reference(p:number){
    const start=Math.max(0,i-6), end=Math.min(N,i+7);
    let centre=support(start-1);
    for(let j=start;j<=end;j++){
      const d=p-j+(j>0 && closing(j-1)?val("settle"):0);
      const e=.5*Math.exp(-omega*Math.abs(d));
      centre=sum(centre,times(minus(support(j),support(j-1)),d<0?e:1-e));
    }
    return centre;
  }
  const a=print(i-2), b=print(i-1), c=print(i);
  const share=val("support");
  // The last stride only closes the stance. Start sharing the load
  // earlier when stopping, keeping a full lift over the vertical face.
  const final=closing(i);
  // Crossing from the level onto the ramp needs more swing time.
  const settling=val("settle")*(a.ramp===0 && c.ramp<0 ? .5 : 1);
  const end=1-(final && c.sole.y-a.sole.y<.20 ? settling : 0);
  const phase=cap((f-share)/(end-2*share),0,1);
  const blend=ease(phase), lift=parked(i)?0:Math.sin(phase*Math.PI)**2;
  const edge=c.sole.y-a.sole.y>.20;
  // Use one transfer across two strides. Roll up onto the supporting
  // toe as the lead shoe takes the weight. Lift the rear shoe before
  // moving past the edge. Restarting from paired shoes also requires
  // an earlier lift relative to travel on the leading leg.
  const behind = edge && b.sole.y-a.sole.y>.20;
  const walkUp=behind?f+1:f;
  const weightShift=edge?ease(walkUp/.65)*ease((2-walkUp)/.67):0;
  const tip=edge?val("toe")*ease((walkUp-.86)/.27)*ease((1.65-walkUp)/.28):0;
  const height=edge ? (behind ? ease((f+.02)/val("clear")) : ease(phase/.55)) : blend;
  // Moving across a change of pitch takes a longer reach. Keep the
  // supporting knee bent until the second shoe is on the new surface.
  const transition=a.ramp!==c.ramp;
  const transfer=transition?(b.ramp===c.ramp?1+f:f):0;
  const flex=ease(transfer/.85)*ease((2-transfer)/.85);
  const clearance=edge?val("step_lift"):val("lift")+(transition?val("ramp_lift"):0);
  const rise=mix(a.sole.y,c.sole.y,height)+clearance*lift;
  const delay=behind ? .08 : edge && b.sole.z-a.sole.z<.1 ? val("tuck") : 0;
  const swing=along(a.sole,c.sole,ease((phase-delay)/(1-delay)));
  swing.y=rise;
  const sole={sole:swing,face:mix(a.face,c.face,blend),ramp:mix(a.ramp,c.ramp,blend)};
  const turn=.5*(b.face+mix(a.face,c.face,ease(f)));
  const ramp=-.5*(b.ramp+mix(a.ramp,c.ramp,ease(f)));
  const face=qy(turn);
  const crouch=ease(time/(ready*.78))*ease((N+1.6-u)/1.5);
  const stance= u<=0 || u>=N || parked(i) ? .5 : .5+.5*ease(Math.min(f,end-f)/share);
  const ref=reference(u);
  const vel=times(minus(reference(u+.005),reference(u-.005)),6000/period);
  const pelvis=w.body(12)!;
  const kg=70;
  let com=v(0,0,0), speed=v(0,0,0);
  for(const [id,m] of [[10,22],[11,5],[12,10],[20,7.4],[21,3.4],[22,1.2],[23,2.45],[24,2.05],
                        [30,7.4],[31,3.4],[32,1.2],[33,2.45],[34,2.05]]){
    const body=w.body(id)!;
    com=sum(com,times(body.position,m/kg));
    speed=sum(speed,times(body.velocity,m/kg));
  }
  const err=minus(com,ref), dv=minus(speed,vel);
  // As the trailing shoe comes alongside on level ground, dissipate
  // velocity before correcting position. Share the load for one more
  // transfer and ease out as the pair comes to rest.
  const stopped=parked(i) && parked(i+1) && closing(i-1);
  const level=b.ramp===0 && a.ramp===0 && a.sole.y===c.sole.y;
  const brake=level && (final || stopped) ? (final?ease(f/.5):1-ease((f-.65)/.35)) : 0;
  const correction=sum(times(err,val("balance")-brake*val("yield")),
                       times(dv,val("rate")+brake*val("damp")));
  const lean=val("lean")*crouch+val("slope")*ramp+val("bend")*weightShift;
  const q=mul(face,qx(lean));
  const up=rotate(inv(face),rotate(pelvis.rotation,v(0,1,0)));
  const rate=rotate(inv(face),pelvis.angularVelocity);
  const tilt=v(val("pitch")*(up.z-lean)+val("pitchrate")*rate.x,0,
              val("bank")*(-up.x)+val("rollrate")*rate.z);
  // Don't straighten the rear knee to lift the pelvis until the
  // leading shoe has cleared the riser and can accept the load.
  const heightRef=edge?mix(a.sole.y,c.sole.y,ease((walkUp-val("rise"))/val("duration")))
                      :.5*(b.sole.y+mix(a.sole.y,c.sole.y,ease(f)));
  correction.z-=val("climb")*weightShift;
  ref.z+=val("rolloff")*weightShift;
  let centre=v(ref.x,.175+heightRef-flex*val("ramp_flex")+mix(.81,val("leg"),crouch),ref.z);
  function leg(side:number){
    const sign=2*side-1;
    const planted=(i+side)%2===0;
    const load=planted?stance:1-stance;
    const plan=planted?b:sole;
    const toe=behind===planted?0:tip;
    // Rotate about the front edge of the sole, 14.3 cm from centre.
    const target={sole:sum(plan.sole,v(0,.143*Math.sin(toe),.143*(1-Math.cos(toe)))),
                  face:plan.face,ramp:plan.ramp+toe};
    const foot=w.body(22+10*side)!;
    const actual=minus(foot.position,rotate(foot.rotation,v(0,.045,0)));
    const surface=mul(qx(target.ramp),qy(target.face));
    const offset=minus(actual,target.sole);
    const stanceGrip=val("follow");
    const grip=stanceGrip*(planted?1:1-lift);
    const catchPoint=sum(times(err,val("place")),times(dv,val("velocity")));
    const carry=planted||parked(i)?0:(1-grip)*ease(phase/.65);
    const dx=grip*offset.x+carry*cap(catchPoint.x,-.075,.075);
    const travel=grip*offset.z+carry*cap(catchPoint.z,-.12,.12);
    // A landing correction toward the old level can drop the heel
    // short of the incline. Keep the uphill reach as the shoe descends.
    const descending=!planted && phase>.55;
    const landing=transition && descending && c.ramp<0;
    let dz=landing?Math.max(travel,0):travel;
    // Keep an approaching shoe from scraping the rising board. Estimate
    // the forward extent from its measured orientation and momentum.
    if(descending && c.sole.z<rampStart && foot.shape.kind==="box"){
      const axis=rotate(inv(foot.rotation),v(0,0,1));
      const half=.5*dot(foot.shape.size,v(Math.abs(axis.x),Math.abs(axis.y),Math.abs(axis.z)));
      const nose=foot.position.z+half+Math.max(foot.velocity.z,0)*2/60;
      const excess=Math.max(0,nose+.020-rampStart);
      dz-=Math.min(excess,.025);
    }

    const ground=v(target.sole.x+dx,target.sole.y-dz*Math.tan(plan.ramp),target.sole.z+dz);
    const ankle=sum(ground,rotate(surface,v(0,.09,0)));
    const hip=sum(centre,rotate(q,v(sign*width,-.085,0)));
    const yaw=qy(mix(turn,target.face,val("orient")));
    const d=rotate(inv(yaw),minus(ankle,hip));
    const knee=Math.acos(cap((dot(d,d)-.41**2-.40**2)/(.82*.40),-1,1));
    const thigh=Math.atan2(-d.z,Math.hypot(d.x,d.y))-Math.atan2(.40*Math.sin(knee),.41+.40*Math.cos(knee));
    const qt=mul(yaw,mul(qz(Math.atan2(d.x,-d.y)),qx(thigh)));
    const hinge=sum(hip,rotate(qt,v(0,-.41,0)));
    const qs=mul(qt,qx(knee));
    const mid=along(hip,hinge,.5), shin=along(hinge,ankle,.5), shoe=along(ankle,ground,.5);
    const moment=sum(sum(times(mid,7.4),times(shin,3.4)),times(shoe,1.2));
    return {side,sign,load,hip,hinge,ankle,qt,qs,knee,moment,ground,mid,shin,shoe,surface,planted};
  }
  // Shift the pelvis back from the target by the moments of the bent
  // limbs. This includes the mass of the foot currently in the air.
  for(let n=0;n<2;n++){
    const torso=sum(times(centre,kg-24),rotate(q,v(0,10.972,0)));
    const mass=sum(torso,sum(leg(0).moment,leg(1).moment));
    centre.x+=(ref.x-mass.x/kg)*1.22;
    centre.z+=(ref.z-mass.z/kg)*1.22;
  }
  centre.x+=val("track")*err.x;
  centre.z+=val("track")*err.z;
  const group=[leg(0),leg(1)];
  const pivot=along(group[0].ground,group[1].ground,group[1].load);
  // Approximate the support reaction and feed its moment forward at
  // each joint. The drives can saturate. Neither foot is pinned.
  const reaction=v((ref.x-pivot.x)/.95,1,(ref.z-pivot.z)/.95);
  for(const l of group){
    const joint=50+10*l.side;
    const contact=sum(l.ground,v(cap(correction.x,-.09,.09),0,cap(correction.z,-.12,.12)));
    const force=times(reaction,kg*9.81*l.load);
    const gravity=(r:Vec3,m:number)=>cross(r,v(0,-9.81*m,0));
    function oppose(point:Vec3,level:number){
      let moment=sum(cross(minus(contact,point),force),gravity(minus(l.shoe,point),1.2));
      if(level>0)moment=sum(moment,gravity(minus(l.shin,point),3.4));
      if(level>1)moment=sum(moment,gravity(minus(l.mid,point),7.4));
      return times(moment,-val("weight"));
    }
    const footTorque=oppose(l.ankle,0);
    const kneeTorque=rotate(inv(l.qt),oppose(l.hinge,1)).x;
    const hipTorque=oppose(l.hip,2);
    const ankle=mul(inv(l.qs),mul(small(times(footTorque,val("ankle_bias")/3000)),l.surface));
    const pelvisError=small(times(tilt,l.load));
    const hip=mul(pelvisError,mul(inv(q),mul(small(times(hipTorque,val("hip_bias")/4400)),l.qt)));
    w.ballMotor(joint,hip);
    w.motor(joint+1,cap(l.knee+val("knee_bias")*kneeTorque/4600,-.05,2.44));
    w.ballMotor(joint+2,ankle);
    const walk=Math.min(1,Math.hypot(vel.x,vel.z)*2);
    w.motor(joint+3,-l.sign*val("arm")*Math.cos(Math.PI*u)*walk*crouch);
    w.motor(joint+4,-.23*crouch);
  }
  w.motor(40,0);
  return {i,f,u,N,ref};
}
