// All coordinates are in metres. Only internal joint goals go to the body.
function cap(a:number,lo:number,hi:number){return Math.max(lo,Math.min(hi,a));}
function ease(a:number){const u=cap(a,0,1);return u*u*u*(10-15*u+6*u*u);}
function v(x:number,y:number,z:number){return {x,y,z};}
function times(a:Vec3,r:number){return v(a.x*r,a.y*r,a.z*r);}
function sum(a:Vec3,b:Vec3){return v(a.x+b.x,a.y+b.y,a.z+b.z);}
function minus(a:Vec3,b:Vec3){return v(a.x-b.x,a.y-b.y,a.z-b.z);}
function mix(a:number,b:number,r:number){return a+(b-a)*r;}
function along(a:Vec3,b:Vec3,r:number){return sum(a,times(minus(b,a),r));}
function cross(a:Vec3,b:Vec3){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
function dot(a:Vec3,b:Vec3){return a.x*b.x+a.y*b.y+a.z*b.z;}
function qx(t:number){return {x:Math.sin(t/2),y:0,z:0,w:Math.cos(t/2)};}
function qy(t:number){return {x:0,y:Math.sin(t/2),z:0,w:Math.cos(t/2)};}
function qz(t:number){return {x:0,y:0,z:Math.sin(t/2),w:Math.cos(t/2)};}
function inv(q:Quat){return {x:-q.x,y:-q.y,z:-q.z,w:q.w};}
function mul(a:Quat,b:Quat){
  const u=sum(cross(a,b),sum(times(a,b.w),times(b,a.w)));
  return {x:u.x,y:u.y,z:u.z,w:a.w*b.w-dot(a,b)};
}
function rotate(a:Quat,b:Vec3){
  const u=times(cross(a,b),2);
  return sum(b,sum(times(u,a.w),cross(a,u)));
}
function small(a:Vec3){
  const f=1/Math.sqrt(1+dot(a,a)*.25);
  return {x:f*.5*a.x,y:f*.5*a.y,z:f*.5*a.z,w:f};
}

interface Burden {
  kg:number;
  centre:Vec3;
  velocity:Vec3;
  moment:Vec3; // upper body plus the estimated load, relative to the hips
  length:number;
  lean:number;
  shoulder:number;
  elbow:number;
}

// A controller catching a disturbance can revise the next swing and
// the waist target. The step planner still owns stance and support.
interface StepResponse {
  shift: Vec3;
  catch: (err:Vec3,dv:Vec3,face:Quat,phase:number)=>{step:Vec3,waist:number};
}

// Each footprint gives centre X, elevation, Z, heading and slope.
// The carrier and unladen walker share one balance controller.
function follow(w:World, stones:number[][], base=0, origin=0, burden?:Burden,startTick?:number, live?:number, response?:StepResponse){
  const val=(name:string)=>w.value(name);
  const ready=startTick??val("ready"), period=val("period"), N=stones.length-2;
  const width=val("width"), time=w.tick+val("lead");
  const u=live??(time-ready)/period;
  const i=cap(Math.floor(u),0,N-1), f=cap(u-i,0,1);
  function print(k:number){
    const [x,y,z,face,ramp]=stones[k+2];
    const off=(k%2===0 ? 1 : -1)*val("plant");
    const sole=v(x+off*Math.cos(face),y,z-off*Math.sin(face));
    return {sole:response?sum(sole,response.shift):sole,face,ramp};
  }
  // A live route ends in a pair of parked shoes until a new
  // command is booked. Leave weight on both through that interval.
  function parked(k:number) {
    if(live===undefined)return false;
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
  const omega=val("omega")*period/60;
  function reference(p:number){
    const start=Math.max(0,i-6), end=Math.min(N,i+7);
    let centre=support(start-1);
    for(let j=start;j<=end;j++){
      const d=p-j;
      const e=.5*Math.exp(-omega*Math.abs(d));
      centre=sum(centre,times(minus(support(j),support(j-1)),d<0?e:1-e));
    }
    return centre;
  }
  const a=print(i-2), b=print(i-1), c=print(i);
  const share=val("support");
  const phase=cap((f-share)/(1-2*share),0,1);
  const blend=ease(phase), lift=parked(i)?0:Math.sin(phase*Math.PI)**2;
  const edge=c.sole.y-a.sole.y>.12;
  // The toe of the trailing shoe starts almost against the vertical
  // face. Lift it before driving the knee over the landing.
  const behind = edge && b.sole.y-a.sole.y>.12;
  const height=edge ? ease(phase/(behind ? val("clear") : .55)) : blend;
  const rise=mix(a.sole.y,c.sole.y,height)+(edge ? val("step_lift"):val("lift"))*lift;
  const swing=along(a.sole,c.sole,behind ? ease((phase-.08)/.92) : blend);
  swing.y=rise;
  const sole={sole:swing,face:mix(a.face,c.face,blend),ramp:mix(a.ramp,c.ramp,blend)};
  const turn=.5*(b.face+mix(a.face,c.face,ease(f)));
  const ramp=-b.ramp;
  const face=qy(turn);
  const crouch=ease(time/(ready*.78))*ease((N+1.6-u)/1.5);
  const stance= u<=0 || u>=N || parked(i) ? .5 : .5+.5*ease(Math.min(f,1-f)/share);
  const ref=reference(u);
  const vel=times(minus(reference(u+.005),reference(u-.005)),6000/period);
  const pelvis=w.body(base+12)!;
  const kg=70+(burden?.kg??0);
  let com=v(0,0,0), speed=v(0,0,0);
  for(const [id,m] of [[10,22],[11,5],[12,10],[20,7.4],[21,3.4],[22,1.2],[23,2.45],[24,2.05],
                        [30,7.4],[31,3.4],[32,1.2],[33,2.45],[34,2.05]]){
    const body=w.body(base+id)!;
    com=sum(com,times(body.position,m/kg));
    speed=sum(speed,times(body.velocity,m/kg));
  }
  if(burden) {
    com=sum(com,times(burden.centre,burden.kg/kg));
    speed=sum(speed,times(burden.velocity,burden.kg/kg));
  }
  const err=minus(com,ref), dv=minus(speed,vel);
  const recovery=response?.catch(err,dv,face,phase);
  const correction=sum(times(err,val("balance")),times(dv,val("rate")));
  const lean=burden ? burden.lean : val("lean")*crouch+val("slope")*ramp;
  const q=mul(face,qx(lean));
  const up=rotate(inv(face),rotate(pelvis.rotation,v(0,1,0)));
  const rate=rotate(inv(face),pelvis.angularVelocity);
  const tilt=v(val("pitch")*(up.z-lean)+val("pitchrate")*rate.x,0,
              val("bank")*(-up.x)+val("rollrate")*rate.z);
  // Don't straighten the rear knee to lift the pelvis until the
  // leading shoe has cleared the riser and can accept the load.
  const ledge=c.sole.y-b.sole.y>.12, crossing=ledge || b.sole.y-a.sole.y>.12;
  const walkUp=ledge?f:f+1;
  const heightRef=crossing?mix(a.sole.y,c.sole.y,ease((walkUp-val("rise"))/val("duration")))
                          :.5*(b.sole.y+mix(a.sole.y,c.sole.y,ease(f)));
  if(crossing) {
    const up=ease(walkUp/.5)*ease((2-walkUp)/.62);
    correction.z-=val("climb")*up;
    ref.z+=val("rolloff")*up;
  }
  let centre=v(ref.x,.175+heightRef+(burden ? burden.length : mix(.81,val("leg"),crouch)),ref.z);
  function leg(side:number){
    const sign=2*side-1;
    const planted=(i+side)%2===0;
    const load=planted?stance:1-stance;
    const target=planted?b:sole;
    const foot=w.body(base+22+10*side)!;
    const actual=minus(foot.position,rotate(foot.rotation,v(0,.045,0)));
    const surface=mul(qx(target.ramp),qy(target.face));
    const offset=minus(actual,target.sole);
    const stanceGrip=val("follow");
    const grip=stanceGrip*(planted?1:1-lift);
    const catchPoint=sum(times(err,val("place")),times(dv,val("velocity")));
    const carry=planted||parked(i)?0:(1-grip)*ease(phase/.65);
    let dx=grip*offset.x+carry*cap(catchPoint.x,-.075,.075);
    let dz=grip*offset.z+carry*cap(catchPoint.z,-.12,.12);
    if(recovery && !planted && !parked(i)){
      dx+=(1-grip)*recovery.step.x;
      dz+=(1-grip)*recovery.step.z;
    }
    const ground=v(target.sole.x+dx,target.sole.y-dz*Math.tan(target.ramp),target.sole.z+dz);
    const ankle=sum(ground,rotate(surface,v(0,.09,0)));
    const hip=sum(centre,rotate(q,v(sign*width,-.085,0)));
    const yaw=qy(mix(turn,target.face,burden ? 1 : val("orient")));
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
    const torso=sum(times(centre,kg-24),burden ? burden.moment : rotate(q,v(0,10.972,0)));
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
    const joint=base+50+10*l.side;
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
    w.motor(joint+3,burden ? burden.shoulder : -l.sign*val("arm")*Math.cos(Math.PI*u)*walk*crouch);
    w.motor(joint+4,burden ? burden.elbow : -.23*crouch);
  }
  w.motor(base+40,recovery?.waist??0);
  return {i,f,u,N,ref};
}
