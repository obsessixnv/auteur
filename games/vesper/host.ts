// The procession uses the same floor heights and angle conventions as
// the pilgrim. Its physical path is already settled before these poses.
function hostRig(w:World,i:number,p:Vec3,yaw:number) {
  const first=10000+i*100, prefix="e"+i+"_"
  const root=canEuler(0,yaw), inv=canEuler(0,-yaw)
  const c=Math.cos(yaw), s=Math.sin(yaw)
  const local=(q:Vec3)=>canRot(inv,canAdd(q,p,-1))
  const previousX=w.value(prefix+"x"), previousZ=w.value(prefix+"z")
  const dx=p.x-previousX,dz=p.z-previousZ,d=Math.hypot(dx,dz)
  const priorYaw=w.value(prefix+"yaw"), turn=yaw-priorYaw
  const spin=Math.atan2(Math.sin(turn),Math.cos(turn))
  const nearby=w.tick>0 && d<.443 && Math.abs(spin)<.737 &&
               Math.abs(w.body(first)!.position.y-p.y)<3.47
  const previous=canV(previousX,w.value(prefix+"y"),previousZ)
  const unturn=canEuler(0,-priorYaw)
  const strafe=d>.0001 && nearby?(c*dx-s*dz)/d:0
  const ahead=d>.0001 && nearby?(-s*dx-c*dz)/d:1
  const pose=(id:number,at:Vec3,q:Quat)=>{
    const part=w.body(first+id)!, v=canAdd(p,canRot(root,at)), face=canMul(root,q)
    part.place(v.x,v.y,v.z)
    part.turn(face.x,face.y,face.z,face.w)
  }
  const last=(id:number)=>local(w.body(first+id)!.position)
  const angle=(id:number)=>canMul(inv,w.body(first+id)!.rotation)
  // Follow in the previous heading's frame so this tissue response
  // cannot slow the actor or pull a foot off its world-space support.
  const trail=(id:number,q:Vec3,response:number,limit:number)=>{
    if(!nearby)return q
    const a=canRot(unturn,canAdd(w.body(first+id)!.position,previous,-1))
    const b=canAdd(q,a,-1)
    return canAdd(a,b,Math.min(response,limit/Math.max(.00001,canLength(b))))
  }
  const follow=(id:number,q:Quat,response:number,limit:number)=>{
    if(!nearby)return q
    const a=angle(id)
    return pilLimit(a,pilTurn(a,q,response),limit)
  }
  // Skip per-vertex height lookups when the entire stance lies on a
  // level slab. An empty side of a bridge is never the next step down.
  const area=areas[w.value("stage")]
  let flat=false, interior=false, slope=0, origin=0
  for(const a of area.ground) {
    if(p.x<a[0]||p.z<a[1]||p.x>a[2]||p.z>a[3])continue
    interior=!a[6] && p.x-a[0]>1.17 && p.z-a[1]>1.17 &&
             a[2]-p.x>1.17 && a[3]-p.z>1.17
    slope=(a[5]-a[4])/(a[3]-a[1])
    origin=a[4]+slope*(p.z-a[1])-p.y
    flat=interior && slope===0 && Math.abs(origin)<.0001
    break
  }
  function floor(x:number,z:number){
    if(flat)return 0
    const h=interior?origin+slope*(z*c-x*s):pilFloor(area,p.x+x*c+z*s,p.z-x*s+z*c)-p.y
    return Math.abs(h)<.487?h:0
  }
  return {pose,last,angle,follow,trail,floor,flat,nearby,strafe,ahead,spin}
}
type HostRig=ReturnType<typeof hostRig>

function hostChain(r:HostRig,upper:number,lower:number,a:Vec3,wanted:Vec3,
                   pole:Vec3,first:number,second:number) {
  // A wrist that passes the shoulder line must not flip the elbow
  // through the chest. Constrain twist about the reach direction, then
  // solve again at the actual joint lengths.
  if(r.nearby) {
    const dir=canUnit(canAdd(wanted,a,-1))
    const project=(b:Vec3)=>canUnit(canAdd(b,dir,-canDot(b,dir)))
    const before=project(canRot(r.angle(upper),canV(0,-1,0)))
    const toward=project(pole)
    if(canDot(before,toward)<.952 && canDot(before,before)>.998){
      const cross=canCross(dir,before)
      const sign=canDot(cross,toward)<0?-1:1
      pole=canAdd(before,cross,sign*.321)
    }
  }
  const leg=pilLimb(a,wanted,pole,first,second)
  r.pose(upper,a,canDown(canAdd(leg.mid,a,-1)))
  r.pose(lower,leg.mid,canDown(canAdd(leg.tip,leg.mid,-1)))
  return leg
}

// During support the foot recedes by exactly as many metres as the
// controller gains. Release velocity continues into the free swing.
function hostStep(phase:number,stride:number,span:number) {
  const cycle=phase/(2*Math.PI), u=cycle-Math.floor(cycle+.5)
  const ratio=span/stride
  if(Math.abs(u)<=ratio)return {z:stride*u,lift:0,pitch:0,stance:true}
  const t=((u<0?u+1:u)-ratio)/(1-2*ratio)
  const h=Math.sin(t*Math.PI), f=t*(1-t)
  const z=span*(1-2*t*t*(3-2*t))+stride*(1-2*ratio)*f*(1-2*t)*Math.exp(-5*f)
  return {z,lift:h*h*(1.105-.235*t),pitch:h*h*(-1.32+1.97*t),stance:false}
}

// Local sole samples are [half width, forward depth, distance below
// the ankle]. A deterministic contact can be recovered from the prior
// world pose without an extra timer or a state value on every toe.
const hostShoe=[
  [.002,.202,.096],[.002,-.081,.096],[.06,.092,.096],[0,0,.096],[.023,.213,.042],
  [0,-.078,.096],[.059,.09,.096],[.059,.094,.096],
  [.03,.188,.096],[.05,.149,.096],[.057,.029,.096],[.043,-.027,.096],[.024,-.067,.096],
  [.005,.209,.09],[.033,.194,.09],[.059,.153,.09],[.07,.093,.09],
  [.066,.029,.09],[.051,-.031,.09],[.028,-.072,.09],[.005,-.087,.09]
]
const hostSabat=[
  [.002,.338,.168],[.002,-.156,.168],[.123,.145,.168],[0,0,.168],[.047,.352,.071],
  [.06,.313,.168],[.058,.309,.168],[.104,.245,.168],[.126,.263,.093],[.117,.036,.168],[.089,-.064,.168],[.048,-.132,.168],
  [.006,.349,.157],[.069,.323,.157],[.121,.252,.157],[.143,.148,.157],
  [.136,.034,.157],[.103,-.07,.157],[.056,-.141,.157],[.006,-.167,.157]
]
const hostPad=[
  [.018,.079,.063],[.012,-.056,.034],[.049,.058,.063],[.018,.13,.06],
  [.023,.132,.055],[.057,.115,.06],[.071,.086,.055],[.059,.043,.058],
  [.008,0,.059],[.039,.014,.049],[.058,-.026,.031],[.043,-.052,.023],[.005,-.065,.024],
  [.041,-.021,.051],[.02,-.041,.051],[.015,.042,.062],[0,-.061,.031],
  [0,.013,.059],[0,.008,.059],[0,.011106,.059],
  [.013,.127,.059],[.047,.058,.063],[.016,.074,.063],[.047,.055,.063],
  [.054,.109,.058],[.038,.106,.057],[.066,.07,.053],[.073,.077,.046],
  [.063,.0415,.042],[.059,.0692,.057],[.047,.034,.057],[.014,-.0367,.05],
  [.004,.0035,.059],[.016,.0768,.063]
]
function hostFoot(r:HostRig,id:number,sole:number[][],side:number,x:number,z:number,
                  pitch:number,turn:number,lift:number,plant:boolean,rate:number,brace=false,
                  forward?:Vec3) {
  const e=pilE, soleDepth=sole[0][2]
  let q=e(pitch,turn), held=false
  if(r.nearby){
    const from=r.last(id), old=r.angle(id)
    const length=Math.hypot(x-from.x,z-from.z)
    const oldDirection=canRot(old,canV(0,0,-1))
    const roll=Math.atan2(-oldDirection.x,-oldDirection.z)-turn
    const twist=Math.abs(Math.atan2(Math.sin(roll),Math.cos(roll)))
    const stance=plant && length<.129 && twist<.493
    const bearing=brace && length<(sole===hostPad?.19:sole===hostSabat?.592:.519) &&
                   Math.abs(from.z)<(sole===hostShoe?.569:.729) && twist<.735
    held=(stance||bearing) && side*from.x>(sole===hostSabat?.143:.072) && (!r.flat || Math.abs(oldDirection.y)<.057)
    if(held){x=from.x;z=from.z;q=old}
    else {
      const t=Math.min(1,rate/Math.max(.0001,length))
      const width=sole===hostSabat?.143:sole===hostPad?.087:.081
      x=side*Math.max(width,side*(from.x+(x-from.x)*t))
      z=from.z+(z-from.z)*t
      const travel=Math.max(length,.143*twist)
      if(travel>.003)lift=Math.max(lift,.032*canRamp(travel,.002,.023))
    }
  }
  if(forward && Math.abs(z-forward.z)<.212){
    // When the animal banks through a tight turn, the hock can also
    // pass inside the leading foot. Leave room for both sets of toes.
    const gap=.151*Math.sqrt(1-((z-forward.z)/.212)**2)
    if(Math.abs(x-forward.x)<gap){
      const outside=side*forward.x+gap, inside=side*forward.x-gap
      x=side*(inside>.09 && (outside>.394 || side*(x-forward.x)<0)?inside:outside)
      lift=Math.max(lift,.031)
      held=false
      brace=false
    }
  }
  if(!held && !r.flat){
    const c=Math.cos(turn),s=Math.sin(turn)
    const level=(u:number,v:number)=>r.floor(x+u*c-v*s,z-u*s-v*c)
    const toe=sole[0][1], heel=sole[1][1], width=sole[2][0]
    const gain=1-canRamp(lift,.027,.194)
    const grade=Math.atan2(level(0,toe)-level(0,heel),toe-heel)
    const bank=Math.atan2(level(width,.044)-level(-width,.044),width*2)
    q=e(pitch+gain*Math.max(-.49,Math.min(.49,grade)),turn,
        gain*Math.max(-.361,Math.min(.361,bank)))
  }
  if(r.nearby && !held)q=pilLimit(r.angle(id),q,.291)
  let y=soleDepth
  if(!r.flat || Math.abs(q.x)+Math.abs(q.z)>.00001){
    y=-1
    // Reuse the three rotated basis vectors across both sides of
    // every sample. Flat tiles need just the vertical component.
    const u=canRot(q,canV(1,0,0)), v=canRot(q,canV(0,-1,0)), a=canRot(q,canV(0,0,-1))
    for(const sample of sole){
      const width=sample[0], toe=sample[1], drop=sample[2]
      const up=-v.y*drop-a.y*toe, tilt=u.y*width
      if(r.flat){y=Math.max(y,up+Math.abs(tilt));continue}
      const px=x+v.x*drop+a.x*toe, pz=z+v.z*drop+a.z*toe
      const dx=u.x*width,dz=u.z*width
      y=Math.max(y,up+Math.max(r.floor(px-dx,pz-dz)+tilt,r.floor(px+dx,pz+dz)-tilt))
    }
  }
  const previous=r.nearby?r.last(id).y:-1
  if(brace&&held)lift=0
  const h=r.nearby?Math.max(y+Math.min(lift,.027),previous-.069,Math.min(y+lift,previous+.065)):y+lift
  return {foot:canV(x,h,z),q}
}

// A broad fist or bent knee can land on both sides of a stair riser.
function hostTile(r:HostRig,x:number,z:number,w:number,d:number) {
  if(r.flat)return 0
  return Math.max(r.floor(x,z),r.floor(x-w,z-d),r.floor(x+w,z-d),
                  r.floor(x-w,z+d),r.floor(x+w,z+d))
}

function hostReach(point:Vec3,socket:Vec3,length:number){
  const x=point.x-socket.x,z=point.z-socket.z
  return point.y-socket.y+Math.sqrt(Math.max(.037,length*length-x*x-z*z))
}

// Turn the hem away from the floor on a step or during a collapse.
function hostHang(r:HostRig,id:number,knot:Vec3,drop:number,far:number,width:number,
                  wave:number,yaw:number,roll:number,back:boolean) {
  const sign=back?-1:1
  const angle=canDrape(knot.y-.032,drop,far,wave)
  let q=r.follow(id,canEuler(sign*angle,yaw,roll),.466,.289)
  if(!r.flat || knot.y<drop+.093) {
    for(let i=0;i<2;i++) {
      let depth=0
      for(const side of [-1,0,1]){
        for(const extra of (r.flat?[0]:[0,.033,.127,back?.347:.213])){
          const tip=canAdd(knot,canRot(q,canV(width*side,-drop,-sign*(far+extra))))
          depth=Math.max(depth,r.floor(tip.x,tip.z)+.018-tip.y)
        }
      }
      if(depth<.0001)break
      q=canMul(q,canEuler(sign*Math.min(.583,.013+2.35*depth)))
    }
  }
  r.pose(id,knot,q)
  return q
}

function hostHound(r:HostRig,time:number,phase:number,speed:number,action:string,
                   t:number,hurt:number,down:number) {
  const v=canV, add=canAdd, turn=canEuler, rot=canRot, sin=Math.sin,cos=Math.cos
  const pi=Math.PI, run=action==="run"?canRamp(speed,.096,.76):0
  const race=run*canRamp(speed,1.31,3.8)
  const jump=action==="leap"?1:0
  const fold=jump*canRamp(t,.016,.246)*(1-canRamp(t,.246,.377))
  const fly=jump*Math.sin(pi*canRamp(t,.229,.746))
  const bite=jump*canRamp(t,.421,.577)*(1-canRamp(t,.581,.81))
  const land=jump*canRamp(t,.619,.745)*(1-canRamp(t,.766,.996))
  const alive=1-down
  const breath=.014*cos(3.43*time)*alive
  const grade=Math.atan2(r.floor(0,-.382)-r.floor(0,.382),.764)
  const fall=down && r.floor(.518,0)>r.floor(-.518,0)+.034?-down:down
  // Diagonal pairs at a trot. At pursuit speed the second foot of
  // each pair touches down a little later and the back flexes.
  const beat=cos(phase*2+.536)
  const gather=sin(phase-.73)*race
  const yaw=.079*sin(phase)*run+.187*fold-.149*gather
  const spine=r.follow(0,turn(grade*.86+.173*fly-.198*land+.22*hurt+
                   .096*run*sin(phase*2)-.112*gather,yaw,
                   .061*sin(2*time)*alive+.068*run*sin(phase)-1.12*fall),.711,.093)
  const pelvisQ=r.follow(3,canMul(spine,turn(.118*gather-.133*fly,-.223*sin(phase)*run,.064*run*beat)),.73,.131)
  const low=.133*fold+.162*land+.367*down
  const trunk=r.trail(0,v(.033*run*sin(phase)+.133*fall,
                    .713+.41*fly+.061*hurt+breath-low-run*(.033+.039*beat)+.033*gather,
                    -.016+.069*fold-.091*fly+.038*hurt),.689,.072)
  const x=trunk.x,z=trunk.z
  let y=trunk.y
  const pelvisSite=rot(spine,v(0,.011+.042*gather,.368-.036*gather))
  const feet=[]
  const fore:Vec3[]=[]
  for(let k=0;k<4;k++){
    const s=k%2?1:-1, front=k<2, lead=front?-1:1
    const delay=(k%2+Number(!front))*.5+(k%2?.324:0)*race
    const step=hostStep(phase+2*pi*delay,2.8,.408-.064*race-.058*Math.abs(r.strafe))
    const shoulder=front?rot(spine,v(.142*s,.047,-.278)):
                   add(pelvisSite,rot(pelvisQ,v(.133*s,.018,0)))
    const socket=add(v(x,0,z),shoulder)
    // When the hind paw reaches past the elbow, its wider track keeps
    // the two rows of toes from catching one another under the belly.
    const drift=step.z*run
    const pass=canRamp(-drift*r.ahead,.061,.302)
    let side=s*(front?.142:.205+.114*pass)+s*(.049*fold+.089*land+.121*down+.097*fly)
    side=s*Math.max(.089,Math.min(.381,s*(side-drift*.697*r.strafe)))
    const depth=(front?-.382:.447)+drift*r.ahead+lead*(.343*fly+.138*down+.072*fold)
    const pitch=(.927-.14*race)*step.pitch*run+lead*.157*fly
    const lift=(.097+.088*race)*step.lift*run+fly*(front?.548:.394)
    const bearing=!jump && !down && (run<.73 || Math.abs(r.strafe)>.51 || Math.abs(r.spin)>.049) &&
                  (front?-s:s)*cos(phase)>=0
    const boot=hostFoot(r,12+k,hostPad,s,side,depth,bearing?0:pitch,-s*(.138+.59*down),
                        lift,!down&&(step.stance||run===0)&&lift<.0005,.108+.111*fly,bearing,front?undefined:fore[k-2])
    const ankle=boot.foot
    if(front)fore.push(ankle)
    // High rear heels and low wrists. A pad can stay flat on the stone
    // while the whole pastern rolls over it in the support phase.
    const slant=front?.203-.997*drift*r.ahead+.434*step.lift*run-.46*fly:
                      .662-.924*drift*r.ahead-.417*fly+.251*fold+
                      1.058*Math.max(0,ankle.y-.159-.418*fly)
    const length=front?.155:.229
    const wrist=add(ankle,v(0,length*cos(slant),length*sin(slant)))
    y=Math.min(y,hostReach(wrist,socket,.688))
    feet.push({s,lead,k,socket,wrist,ankle,boot})
  }
  const body=v(x,Math.max(y,.257),z)
  const rib=(x:number,y:number,z:number)=>add(body,rot(spine,v(x,y,z)))
  const pelvis=add(body,pelvisSite)
  r.pose(0,body,spine)
  r.pose(3,pelvis,pelvisQ)
  for(const leg of feet){
    const {s,lead,k,socket,wrist,ankle,boot}=leg
    const origin=add(socket,v(0,body.y,0))
    const axis=canUnit(add(wrist,origin,-1))
    const knee=v(s*(.299+.611*down),-lead*axis.z+1.279*down-.14*fly,
                 lead*Math.min(-.153,axis.y)*1.214)
    hostChain(r,4+k,8+k,origin,wrist,knee,.354,.343)
    r.pose(18+k,wrist,canDown(add(ankle,wrist,-1)))
    r.pose(12+k,ankle,boot.q)
  }
  const curious=.128*sin(time*1.42)*alive*(1-run)*(1-jump)
  const watch=-.117+.241*fold-.073*bite+.232*hurt+.223*land+.039*sin(time*3.1)
  const face=r.follow(1,canMul(spine,turn(watch,.121*sin(time*1.61)*alive,
                       curious+.223*hurt+.35*down)),.647,.231)
  let head=rib(0,.082+.021*sin(time*2.6)*alive-.116*fold,-.531-.081*bite)
  const nose=add(head,rot(face,v(0,-.112,-.417)))
  head=add(head,v(0,Math.max(0,.023+r.floor(nose.x,nose.z)-nose.y),0))
  r.pose(1,head,face)
  const collar=canLerp(rib(0,.061,-.271),head,.55)
  r.pose(22,collar,pilTurn(spine,face,.57))
  const hinge=add(head,rot(face,v(0,-.05,-.089)))
  const open=.115+.141*run+.423*fly+.268*fold-.482*bite+.31*hurt+.146*down
  let jaw=canMul(face,turn(-Math.max(.018,open+.058*sin(3.67*time)*alive)))
  const chin=add(hinge,rot(jaw,v(0,-.084,-.293)))
  jaw=canMul(jaw,turn(Math.min(.944,Math.max(0,.014+r.floor(chin.x,chin.z)-chin.y)*3.52)))
  r.pose(2,hinge,jaw)
  const knot=add(pelvis,rot(pelvisQ,v(0,.059,.139)))
  const swish=.41*sin(2.34*time)*alive-.311*run*sin(phase)+.925*down
  const tail=r.follow(16,turn(-.021-.43*fold+.245*fly+.106*sin(phase)*run,swish),.55,.18)
  r.pose(16,knot,tail)
  const distal=add(knot,rot(tail,v(0,.031,.313)))
  r.pose(17,distal,r.follow(17,turn(.269+.244*sin(2.7*time)*alive-.396*fly,
          swish+.445*sin(2.34*time-.716)*alive+.38*down),.4,.187))
}

function host(w:World,i:number,kind:string,p:Vec3,yaw:number,time:number,phase:number,
              speed:number,action:string,t:number,flash:number):void {
  // A motionless figure beyond the next stretch of road has only a
  // fraction of a pixel of breathing motion each tick. Stagger those
  // poses, always updating movement, gestures and close figures.
  if(w.tick>9 && speed<.001 && !flash && (action==="idle"||action==="fade"&&t===1)){
    const key="e"+i+"_"
    if(p.x===w.value(key+"x") && p.z===w.value(key+"z") && yaw===w.value(key+"yaw")){
      if(action==="fade" && w.value(key+"age")>96)return
      const d=Math.hypot(w.value("x")-p.x,w.value("z")-p.z)
      if(d>28 && (Math.round(time*60)+i)%(d>54?4:2))return
    }
  }
  const r=hostRig(w,i,p,yaw), pose=r.pose
  const v=canV,add=canAdd,rot=canRot,turn=canEuler,mul=canMul
  const sin=Math.sin,cos=Math.cos,pi=Math.PI,clock=time+1.379*i
  const ramp=(a:number,b:number)=>canRamp(t,a,b)
  const hold=(a:number,b:number,c:number,d:number)=>ramp(a,b)*(1-ramp(c,d))
  const down=action==="fade"?ramp(.038,.849):0
  const alive=1-down
  const hurt=action==="hurt"?hold(0,.331,.369,1):.144*flash*alive
  if(kind==="hound"){
    hostHound(r,clock,phase,speed,action,t,hurt,down)
    return
  }

  const heavy=kind==="beadle",singer=kind==="singer"
  const run=action==="run"?canRamp(speed,.096,.76):0
  const wind=action==="sweep"?hold(.006,.251,.299,heavy?.565:.532):0
  const sweep=action==="sweep"?hold(.315,heavy?.52:.497,.705,.994):0
  const cross=action==="sweep"?ramp(heavy?.394:.377,heavy?.737:.69):0
  const lift=action==="slam"?hold(.016,.403,.468,.636):0
  const smash=action==="slam"?hold(.462,.637,.739,.993):0
  const rain=action==="rain"?hold(.009,.584,.711,.973):0
  const release=action==="rain"?hold(.563,.673,.726,.891):0
  const beat=sin(clock*(heavy?1.536:2.13))*alive,sway=sin(clock*1.331)*alive
  const crosswalk=canRamp(Math.abs(r.strafe),.371,.894)*run
  const step=run*pilBlend(sin(phase),sin(phase*3),crosswalk)
  const weight=run*pilBlend(cos(phase),cos(phase*3),crosswalk)
  const recoil=down*(1-down)*4
  // The final note throws the Votary off the pilgrim's line. Keep the
  // stance fixed while the exposed side of the chest recoils first.
  const recoilSide=!heavy && !singer && action==="fade"?hold(0,.084,.268,.632):0
  const irregular=(!r.flat && (down>0||smash>0))?
                      canRamp(hostTile(r,0,0,.597,.918),.016,.138):0
  const crouch=(heavy?.074:.052)*run*(.46+.54*cos(2*phase-.51))+
                .099*wind+(heavy?.472:.071)*smash+(heavy?.143:.109)*sweep
  let hip=v(-(heavy?.081:.051)*weight+.052*hurt+.054*down-.041*wind+.054*sweep-.081*recoilSide,
              (heavy?1.165:.883)+.009*beat-crouch-down*(heavy?.819:.553)+
              irregular*(.294*smash+(heavy?.18:.164)*down),
              .007+.077*wind+.037*hurt-.105*smash+.115*recoilSide)
  const feet=[]
  if(!singer){
    const width=heavy?.238:.11
    const site=r.trail(10,add(hip,v(-width,0,0)),.478,.051)
    hip=add(site,v(width,0,0))
    const grade=Math.atan2(r.floor(0,-.409)-r.floor(0,.409),.818)
    const span=(heavy?.558:.417)*(1-.37*Math.abs(grade)-.302*Math.abs(r.strafe))
    for(let side=0;side<2;side++){
      const s=side?1:-1
      const forward=hostStep(phase+side*pi,heavy?2.4:1.8,span)
      // Three short shuffles occupy one full stride. The legs can
      // clear one another even while the gaze stays on the pilgrim.
      const lateral=crosswalk>0?hostStep(phase*3+side*pi,heavy?.8:.6,heavy?.194:.146):forward
      const stride=run*pilBlend(forward.z,lateral.z,crosswalk)
      const lift=run*pilBlend(forward.lift,.476*lateral.lift,crosswalk)
      // Widen for a toll. Step through the leading foot as the right
      // shoulder crosses the altar at the contact frame.
      const offset=(heavy?.281:.134)+.066*wind+.156*smash+.11*down+.113*crosswalk
      const x=s*Math.max(heavy?.155:.084,offset-s*stride*r.strafe)
      const z=stride*r.ahead+s*(.036*(1-run)+.152*wind-.203*sweep+.101*smash+
                         (heavy?.133:.092)*r.strafe*run)+.326*down
      const yaw=-s*(.112+.178*down+.113*wind+.117*smash)-.416*run*r.strafe
      const pitch=pilBlend(forward.pitch,.191*lateral.pitch,crosswalk)*run+.221*down
      const raise=(heavy?.221:.131)*lift
      // The trailing foot resists until the reach has passed its
      // midpoint. Transfer to the advancing foot before contact.
      const plant=run===0||(crosswalk<.5?forward:lateral).stance
      const lead=action==="sweep"?(t<(heavy?.532:.504)?0:1):
                 action==="slam"?(t<.593?1:0):
                 down?(down<.55?1:0):
                 run?(weight>0?0:1):(Math.floor(clock*6)&1)
      const bearing=side===lead
      const boot=hostFoot(r,8+side,heavy?hostSabat:hostShoe,s,x,z,bearing?0:pitch,yaw,
                          raise,plant,heavy?.104:.094,bearing)
      const socket=v(hip.x+s*width,side?(heavy?.034:.024)*weight:0,hip.z+side*.079*stride)
      hip=v(hip.x,Math.min(hip.y,hostReach(boot.foot,socket,heavy?1.177:.892)),hip.z)
      feet.push({s,side,boot,socket})
    }
  }
  const pitch=(heavy?-.079:singer?-.047:-.243)-.104*run+.023*beat-.154*sweep+
              .214*lift-.594*smash+.116*rain+.338*hurt+(singer?-.54:.916)*down+.406*recoilSide
  const twist=.083*sway+.179*step-.782*wind+1.21*sweep*(2*cross-1)+.188*hurt+.471*recoilSide
  const roll=.033*sway+.061*weight-.18*hurt+.188*down+.121*wind-.174*sweep+.448*recoilSide
  const spine=r.follow(0,turn(pitch,twist,roll),sweep+smash>.05?.878:.521,.157+.121*sweep)
  // Rotate about the waist to keep the throat, collar, harness and
  // tassets joined when a deep gesture tips the whole torso forward.
  const trunk=singer?v(.084*sway,1.782+.088*beat+.187*rain-.979*down,
                        .039-.156*run+.063*hurt):
        add(hip,add(rot(spine,v(0,heavy?.469:.297,0)),
              v(.031*sway-.072*wind+.061*sweep*(1-2*cross)-.064*recoilSide,
                (heavy?.077:.053)+.067*lift+.031*hurt+.082*down,
                .016-.039*run-.048*sweep-.079*smash+.029*hurt+.087*down)))
  const chest=r.trail(0,trunk,.503+.357*smash+.271*sweep,heavy?.087:.068)
  const rib=(x:number,y:number,z:number)=>add(chest,rot(spine,v(x,y,z)))
  const head=heavy?rib(0,.462,-.119):singer?rib(0,.545,-.047):rib(0,.421,-.106)
  const cant=(singer?-.175:heavy?-.054:.126)+.165*rain+.329*release+.192*wind-
              .373*hurt-.554*down+.036*beat+.214*recoil+.153*smash+.187*recoilSide
  const face=r.follow(1,mul(spine,turn(cant,-.737*twist+.086*sway,
                 .086*beat+.246*hurt+.109*sweep)),.538,.214)
  pose(0,chest,spine)
  pose(1,head,face)

  const relic=rib(0,-.014+.009*beat,-.338)
  if(heavy){
    pose(14,rib(0,.137,.338),r.follow(14,mul(spine,turn(1.11,0,clock*.673+wind*.745+lift*.974)),.71,.211))
    pose(15,add(head,rot(face,v(0,.213,.042))),
         r.follow(15,mul(face,turn(.081,clock*.468-.976*wind-1.36*lift)),.72,.218))
  }else if(singer){
    for(let k=0;k<6;k++){
      const angle=k*pi/3, wave=.081*sin(clock*1.693+.818*k)*alive
      const knot=rib(.167*sin(angle),-.443,-.137*cos(angle))
      hostHang(r,8+k,knot,1.158,.183,.182,.091+wave-.164*run*cos(angle)+.269*rain,
                -angle+.073*sway,.076*beat,false)
    }
    pose(18,add(head,rot(face,v(0,.012,.163))),
         r.follow(18,mul(face,turn(0,0,.163*clock+1.027*rain)),.53,.168))
  }else{
    pose(14,relic,mul(spine,turn(.026*beat,0,.071*sway)))
    const open=.056+.217*wind+.344*sweep+.041*beat+.065*run+.316*hurt+.27*down+.341*recoilSide
    pose(17,add(head,rot(face,v(0,-.064,-.112))),mul(face,turn(-open)))
    const trail=.047+.12*run+.108*weight*weight+.136*sweep+.029*sway
    hostHang(r,18,add(hip,v(0,.057,.032)),.759,.034,.411,trail,.163*twist,.048*step,true)
  }

  for(const leg of feet){
    const {s,side,boot,socket}=leg
    const origin=add(socket,v(0,hip.y,0))
    let knee=v(s*(.226+(.591-.312*irregular)*down)+.383*run*r.strafe,
               .15+(.87+.972*irregular)*down,-1.28+.491*down)
    if(!heavy && irregular && down){
      // A folded shin settles along a step instead of through its nose.
      const {x,z}=boot.foot
      const uphill=v(r.floor(x+.177,z)-r.floor(x-.177,z),0,
                     r.floor(x,z+.177)-r.floor(x,z-.177))
      knee=add(knee,uphill,-7.3*down*irregular)
    }
    const chain=hostChain(r,10+side,12+side,origin,boot.foot,knee,
                          heavy?.602:.457,heavy?.581:.441)
    pose(8+side,boot.foot,boot.q)
    const knot=add(hip,v(s*(heavy?.217:.118),heavy?.019:.049,heavy?-.259:-.187))
    const wave=sin(clock*2.53+side*2.3)*alive
    const kneeSweep=Math.atan2(Math.max(0,knot.z-chain.mid.z+(heavy?.234:.132)),
                               Math.max(.121,knot.y-chain.mid.y))
    const bow=.07+.051*wave+.091*run+.887*kneeSweep
    const turnHem=-s*(heavy?.332:.296)+.214*twist, rollHem=s*(.064+.058*wave)
    if(heavy){
      hostHang(r,18+side,knot,.799,.097,.252,bow,turnHem,rollHem,false)
    }else{
      // The upper fold rests on a moving knee. Below the braid a
      // second weight swings from it and settles almost vertically.
      const cloth=hostHang(r,15+side,knot,.403,.034,.18,bow,turnHem,rollHem,false)
      const hem=add(knot,rot(cloth,v(0,-.3455,-.046)))
      const fold=.078*wave+.133*run+.071*s*step+.047*recoilSide+.168*bow
      hostHang(r,19+side,hem,.457,.037,.164,fold,turnHem+.048*wave,rollHem*.53,false)
    }
  }
  for(let side=0;side<2;side++){
    const s=side?1:-1, wave=sin(clock*2.816+side*2.2)*alive
    const shoulder=rib(s*(heavy?.553:singer?.281:.237),heavy?.187:singer?.232:.212,.016)
    if(heavy){
      pose(16+side,shoulder,mul(spine,turn(.081*wave-.224*lift,.171*wave,
                                    s*(.226+.232*lift+.094*wind))))
    }else if(singer){
      const knot=add(head,rot(face,v(s*.141,.204,.089)))
      hostHang(r,14+side,knot,1.637,.296,.149,.173+.272*run+.077*wave+.154*rain,
               s*.448,s*(.143+.034*wave+.217*rain),true)
    }

    // One arm guards the relic. The other crosses the target at mid-sweep.
    let palm=heavy?v(s*.746,.912+.076*wave,-.492-.392*s*step):
             singer?v(s*(.673+.048*beat),1.348+.133*wave,-.227-.111*run):
             add(relic,rot(spine,v(s*.186,-.144+.006*wave,-.042)))
    const aim=(target:Vec3,k:number)=>{palm=canLerp(palm,target,k)}
    if(side===1){
      const arc=1.504-3.008*cross
      const reach=heavy?1.794:1.169
      aim(v(reach*.784,heavy?1.93:1.588,.463),wind)
      aim(v(reach*sin(arc),heavy?1.134:1.037,-reach*cos(arc)-.156),sweep)
    }else if(heavy){
      aim(v(-.511,1.57,-.876),wind)
      aim(v(-1.156,1.71,.688),sweep)
      palm=v(palm.x,palm.y,palm.z-2.541*sweep*(1-sweep))
    }
    if(heavy){
      aim(v(s*.547,2.939,-.474),Math.min(1,lift+smash))
      if(smash)aim(v(s*.491,.242+hostTile(r,s*.491,-1.134,.237,.239),-1.134),smash)
      palm=v(palm.x,palm.y,palm.z-4.047*lift*(1-lift))
    }
    if(singer){
      aim(v(s*.609,2.982+.051*wave,-.388),rain)
      aim(v(s*.908,2.586,-.803),release)
      palm=v(palm.x,palm.y,palm.z-2.21*rain*(1-rain))
    }
    if(recoilSide)aim(v(s*.565-.181,1.396-.321*s,.137),recoilSide)
    aim(v(s*(heavy?1.136:.778),heavy?1.37:singer?1.45:1.049,singer?-.048:-.212),hurt)
    palm=v(palm.x,palm.y,palm.z-.587*hurt*(1-hurt))
    const lowZ=-.351-.145*side, lowX=s*(heavy?.936:.513)
    if(down)aim(v(lowX,Math.max(0,hostTile(r,lowX,lowZ,heavy?.243:.283,.274))+
                      (heavy?.249:.129),lowZ),down)
    const force=Math.max(smash,sweep,release)
    palm=r.trail(2+side,palm,.543+.409*force,(heavy?.186:.119)+.137*force)
    if(!r.flat && (down>.321||smash>.436)){
      const plane=hostTile(r,palm.x,palm.z,heavy?.239:.26,.258)
      palm=v(palm.x,Math.max(palm.y,plane+(heavy?.244:.113)),palm.z)
    }
    const pitch=heavy?.184+.217*wave+1.594*lift+.42*sweep:
                singer?.384+.236*wave+2.331*rain-.377*release:
                2.339+.064*wave-.976*wind-1.087*sweep
    const flat=1-(1-down)**2*(1-smash)**2
    const clasp=(heavy||singer)?0:(1-hurt)*(1-down)*(1-recoilSide)*
                (side===1?1-Math.max(wind,sweep):1)
    const reach=turn(pitch*(1-flat)+(heavy?0:pi*.5)*flat,
                     -s*(heavy?.131:singer?.361:.719),s*(singer?.47+.354*rain:.095)*(1-flat))
    const grasp=clasp?pilTurn(reach,mul(spine,turn(2.437+.014*wave,.31*s,-.139*s)),clasp):reach
    const hand=r.follow(2+side,grasp,.719,.321)
    const socket=rot(hand,v(0,heavy?.138:.045,0))
    const pole=v(s*(heavy?1.15:.92),singer?.079:-.483,1.177)
    const arm=hostChain(r,4+side,6+side,shoulder,add(palm,socket),pole,
                        heavy?.673:singer?.493:.408,heavy?.719:singer?.548:.405)
    pose(2+side,add(arm.tip,socket,-1),hand)
    if(singer){
      hostHang(r,16+side,arm.mid,.759,.093,.132,.193+.143*wave+.237*rain,
               s*.394,s*.193,true)
    }
  }
}
