// The procession uses the same floor heights and angle conventions as
// the pilgrim. Its physical path is already settled before these poses.
function hostRig(w:World,i:number,p:Vec3,yaw:number,rest=false,wide=false) {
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
  const margin=rest?2.83:wide?2.21:1.17
  let flat=false, interior=false, slope=0, origin=0
  for(const a of area.ground) {
    if(p.x<a[0]||p.z<a[1]||p.x>a[2]||p.z>a[3])continue
    interior=!a[6] && p.x-a[0]>margin && p.z-a[1]>margin &&
             a[2]-p.x>margin && a[3]-p.z>margin
    slope=(a[5]-a[4])/(a[3]-a[1])
    origin=a[4]+slope*(p.z-a[1])-p.y
    flat=interior && slope===0 && Math.abs(origin)<.0001
    break
  }
  function floor(x:number,z:number){
    if(flat)return 0
    const h=interior?origin+slope*(z*c-x*s):pilFloor(area,p.x+x*c+z*s,p.z-x*s+z*c)-p.y
    return Math.abs(h)<(rest?.974:.487)?h:0
  }
  // Cover both edges of a sample where a rigid shell spans a tread.
  function shelf(x:number,z:number,width:number){
    const y=floor(x,z)
    if(flat||interior)return y
    const a=width*s,b=width*c
    return Math.max(y,floor(x-a,z+b),floor(x+a,z-b))
  }
  // Lay a large shell along the flight, including the first and last
  // treads where a single endpoint can belong to the landing.
  function bank(weight:number){
    const grade=interior?slope:(floor(-s*.829,c*.829)-floor(s*.829,-c*.829))/1.658
    const a=weight*.5*Math.atan(grade), k=Math.sin(a)
    return {x:-c*k,y:0,z:-s*k,w:Math.cos(a)}
  }
  return {pose,last,angle,follow,trail,floor,shelf,bank,flat,nearby,strafe,ahead,spin}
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
  [.066,.029,.09],[.051,-.031,.09],[.028,-.072,.09],[.005,-.087,.09],
  [.041,.191,.048],[.062,.157,.057],[.071,.112,.059],[.069,.093,.09]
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
    const stance=plant && length<(sole===hostPad?.037+.063*canRamp(Math.abs(r.spin),.043,.114):.129) && twist<.493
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
      if(sole===hostPad&&length>.002)lift=Math.max(lift,.012)
      if(travel>.003)lift=Math.max(lift,.032*canRamp(travel,.002,.023))
    }
  }
  if(forward && Math.abs(z-forward.z)<.212){
    // When the animal banks through a tight turn, the hock can also
    // pass inside the leading foot. Leave room for both sets of toes.
    const gap=.151*Math.sqrt(1-((z-forward.z)/.212)**2)
    if(Math.abs(x-forward.x)<gap){
      // Preserve the side on which a folded hind paw passed the
      // wrist. Compare both routes and a short step behind the wrist
      // in world space so a bank cannot swap them twice in one stride.
      const last=r.nearby?r.last(id):canV(x,0,z)
      let best=1e3,footX=x,footZ=z
      function around(a:number,b:number) {
        if(side*a<.087)return
        const score=(a-x)**2+(b-z)**2+1.67*((a-last.x)**2+(b-last.z)**2)
        if(score<best){best=score;footX=a;footZ=b}
      }
      around(forward.x+side*gap,z)
      around(forward.x-side*gap,z)
      around(x,forward.z+.212*Math.sqrt(1-((x-forward.x)/.151)**2))
      x=footX;z=footZ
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
      // A sharp stair nose can pass between the sole samples and
      // catch the outer welt. Include both edges of that strip.
      if(sole===hostShoe)
        y=Math.max(y,up+Math.max(r.shelf(px-dx,pz-dz,.008)+tilt,r.shelf(px+dx,pz+dz,.008)-tilt))
      else
        y=Math.max(y,up+Math.max(r.floor(px-dx,pz-dz)+tilt,r.floor(px+dx,pz+dz)-tilt))
    }
  }
  const previous=r.nearby?r.last(id).y:-1
  // At a high riser let a planted toe unfold vertically first. The
  // previous world-space tread is safe until the paw is over the lip.
  if(sole===hostPad&&!r.flat&&r.nearby&&!held&&y>previous+.092&&rate<.139){
    const from=r.last(id)
    if(side*from.x>.078&&Math.abs(from.z)<.67&&
       (!forward||Math.hypot(forward.x-from.x,forward.z-from.z)>.193))
      return {foot:canV(from.x,previous+.088,from.z),q:r.angle(id)}
  }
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
                  wave:number,yaw:number,roll:number,back:boolean,bias?:number[]) {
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
  // The deep corners of the split train can straddle two treads.
  // Check the actual outer hem after rotating the central fold.
  if(bias&&!r.flat&&hostBed(r,knot,q,bias)+.008>knot.y){
    let lo=0,hi=1.338
    for(let i=0;i<7;i++){
      const m=(lo+hi)*.5
      if(hostBed(r,knot,canMul(q,canEuler(sign*m)),bias)+.008>knot.y)lo=m
      else hi=m
    }
    q=canMul(q,canEuler(sign*hi))
  }
  r.pose(id,knot,q)
  return q
}

// A slow paw cycle covers half the distance of a running one. Both
// phases come from distance travelled, so neither clock can drift.
function hostCanter(phase:number,fast:boolean,fore:boolean,s:number,trot:number) {
  const centre=fast?(fore?.038:.534)+s*(fore?.069:.074):
        (s>0?.5:0)-(fore?0:.25+.25*trot)
  const cycle=phase*(fast?1:2)/(2*Math.PI)-centre
  const u=cycle-Math.floor(cycle+.5)
  const stride=fast?2.8:1.4
  const span=fast?fore?.321:.318:.358-.069*trot
  const duty=span/stride
  if(Math.abs(u)<=duty)return {z:u*stride,lift:0,pitch:0,curl:0}
  const t=((u<0?u+1:u)-duty)/(1-2*duty)
  const a=t*(1-t), h=Math.sin(Math.PI*t)
  const early=Math.sin(2*Math.PI*t)
  const release=stride*(1-2*duty)*a*(1-2*t)*Math.exp(-a*(fast?2.07:4.7))
  const z=span*(1-2*t*t*(3-2*t))+release+(fast?.093:.043)*early*h
  const curl=h*h*(1+.443*early)
  const lift=fast?(fore?.241:.179):.092+.048*trot
  const pitch=h*h*((fore?-1.553:-1.314)+t*1.873-.476*early)*(fast?1:.571)
  return {z,lift:lift*curl,pitch,curl}
}

function hostHound(r:HostRig,time:number,phase:number,speed:number,action:string,
                   t:number,hurt:number,lead:number) {
  const v=canV,add=canAdd,rot=canRot,turn=canEuler,mul=canMul,blend=pilBlend
  const pi=Math.PI,sin=Math.sin,cos=Math.cos,gate=canRamp
  const pulse=(a:number,b:number,c:number)=>gate(t,a,b)*(1-gate(t,b,c))
  const move=action==="run"?gate(speed,.087,.73):0
  const trot=gate(speed,1.02,1.971)
  const rush=gate(speed,2.13,3.54)*gate(r.ahead,.34,.86)*(1-gate(Math.abs(r.spin),.056,.103))
  const race=move*rush,walk=move-race
  const jump=action==="leap"?1:0
  const draw=jump*pulse(.006,.197,.318)
  const vault=jump*gate(t,.204,.378)*(1-gate(t,.483,.715))
  const flight=jump*Math.sin(pi*gate(t,.218,.728))
  const snap=jump*gate(t,.456,.571)*(1-gate(t,.584,.796))
  const land=jump*pulse(.594,.736,.916)
  const rear=jump*pulse(.209,.334,.527)
  const lag=jump*pulse(.58,.68,.855)
  const recover=jump*pulse(.75,.828,.983)
  const rest=1-Math.max(move,jump,hurt)
  const sniff=rest*Math.max(0,cos(.972*time))**6
  const breath=.013*sin(time*3.4+.24*sin(time))
  const grade=Math.atan2(r.floor(0,-.382)-r.floor(0,.382),.764)
  const steering=Math.max(-1,Math.min(1,r.spin*7.9))
  const bound=phase, pace=2*phase
  const collect=-cos(bound+.942)*race
  const foreBeat=race*cos(2*bound-.424)
  const walking=walk*cos(pace)
  const shift=.033*walking+.029*lead*race*sin(bound)+.031*lead*draw
  const bank=.117*steering+.074*walking+.057*lead*race*sin(bound-.762)
  const steer=-.122*steering-.073*walk*sin(pace+.296)+.091*race*lead*sin(bound)
  // The chest takes the first landing. Its momentum carries through
  // the shoulders while the hindquarters finish gathering for push-off.
  const pitch=grade*.846+.039*walk*sin(2*pace-.57)-.169*race*cos(bound-.02)
               +.052*race*sin(2*bound-.524)-.108*draw+.258*rear-.258*lag
               -.129*land+.041*recover+.194*hurt-.067*sniff
  const spine=r.follow(0,turn(pitch,steer+.106*lead*draw+.118*lead*hurt,
          bank-.049*rest*sin(time*1.74)+lead*(.123*rear-.143*lag+.139*hurt)),.734,.118)
  const curl=.206*collect-.067*race*sin(bound)-.281*rear+.213*lag+.229*draw
  const pelvisQ=r.follow(3,mul(spine,turn(curl,
      .16*walk*sin(pace)-.223*race*lead*sin(bound+.387)+.168*steering,
      -.094*walking-.121*race*lead*cos(bound)-lead*.17*lag)),.627,.113)
  const forward=race*(-.057*cos(bound+.741)-.018*sin(bound*2-.526))
              -.019*walk*sin(2*pace)+.126*draw-.127*vault-.082*snap
  const h=.713+breath-.024*move-(.023+.019*trot)*walk*cos(2*pace+.284)
          -.054*foreBeat-.023*race*cos(bound-.441)-.047*sniff
          +.354*flight-.188*draw-.136*land+.087*recover+.057*hurt
  const trunk=r.trail(0,v(shift+.031*steering+.026*rest*sin(time*1.126),h,
                       -.016+forward+.037*hurt-.032*sniff),.743,.083)
  const {x,z}=trunk
  let y=trunk.y
  const pelvisSite=rot(spine,v(0,.011+.036*collect-.074*draw+.081*lag,
                            .368-.067*collect+.039*vault-.046*draw))
  const feet=[]
  const fore:Vec3[]=[]
  for(let k=0;k<4;k++){
    const s=k%2?1:-1, front=k<2, sign=front?-1:1, closer=s===lead
    const slow=hostCanter(phase,false,front,s,trot)
    const fast=hostCanter(phase,true,front,s*lead,trot)
    const drift=move*blend(slow.z,fast.z,rush)
    const curl=move*blend(slow.curl,fast.curl,rush)
    const swing=drift*r.ahead
    const reach=gate(-swing,.053,.29)
    const shoulder=front?rot(spine,v(.142*s,.047+.011*curl,-.278+.136*swing)):
        add(pelvisSite,rot(pelvisQ,v(.133*s,.018+.009*curl,.123*swing)))
    const socket=add(v(x,0,z),shoulder)
    // The forepaws leave on successive beats. The last hind toe is
    // still pushing when the jaw rises. The first paw catches the
    // dive, then its partner, then the hind feet under the pelvis.
    const liftOff=front?(closer?.194:.149):(closer?.279:.251)
    const touch=front?(closer?.686:.641):(closer?.807:.746)
    const loft=jump*gate(t,liftOff,liftOff+(front?.232:.204))*
                          (1-gate(t,touch-(front?.194:.238),touch))
    const pull=jump*pulse(liftOff,liftOff+.149,touch)
    const gather=jump*pulse(.537,.687,.886)
    const depth=front?-.371-(closer?.032:-.021)-(.111+(closer?.047:0))*draw
                     +.108*pull-(closer?.429:.288)*flight-.067*land:
                      .393+(closer?.023:-.016)-.121*draw+.087*pull
                        +(closer?.302:.361)*vault-.369*gather+.121*recover
    // A wide hind track passes outside the folded wrist under the ribs.
    const lateral=front?.145+.029*curl:.173+.096*reach+.062*gather
    const width=lateral+.043*draw+.091*land+.063*flight
    let side=s*Math.max(.092,Math.min(.391,width-s*drift*.711*r.strafe))
    let point=depth+swing, steerFoot=0
    // Predict the support point at mid-stride along the turn. Advance
    // it on the tangent arc in the animal's frame so a planted paw
    // can remain fixed in the world when the chest banks over it.
    if(move>.91&&Math.abs(r.spin)>.004&&r.ahead>.71){
      const theta=-60*r.spin*swing/speed
      steerFoot=Math.max(-.321,Math.min(.321,theta))
      const half=.5*steerFoot, dz=swing*(1-half*half/6)
      const mid=half+.5*r.spin
      const x=side*cos(steerFoot)+depth*sin(steerFoot)+dz*sin(mid)
      point=depth*cos(steerFoot)-side*sin(steerFoot)+dz*cos(mid)
      side=s*Math.max(.089,Math.min(.407,s*x))
    }
    const tilt=move*blend(slow.pitch,fast.pitch,rush)
           +(front?-.84*pull+.315*flight:-.714*pull+.183*flight)-.081*sniff
    const lift=move*blend(slow.lift,fast.lift,rush)+
             loft*(front?.478+.093*pull-.068*snap:.337+.114*pull+.127*gather)
    const brace=!jump && (move<.65||Math.abs(r.strafe)>.51) &&
                 (front?-s:s)*cos(pace)>=0
    const rate=.079+.024*race+.036*jump+.046*flight+.091*vault+
               .039*move*gate(Math.abs(r.spin),.026,.111)
    const boot=hostFoot(r,12+k,hostPad,s,side,point,brace?0:tilt,
                         steerFoot-s*(.113+.059*curl),lift,lift<.0005,
                         rate,brace,front?undefined:fore[k-2])
    const ankle=boot.foot
    if(front)fore.push(ankle)
    const length=front?.155:.229
    // The heel lifts first. Fore wrists fold forwards and high rear
    // hocks fold backwards over the free toe during recovery.
    let slant=front?.159-1.026*swing-.827*curl-.481*pull+.383*flight:
                   .634-1.08*swing+.344*curl-.603*flight+.257*draw+.476*gather
    if(r.nearby){
      const old=rot(r.angle(18+k),v(0,1,0))
      const a=Math.atan2(old.z,old.y)
      slant=a+Math.max(-.221,Math.min(.221,slant-a))
    }
    // A long push should first open the ankle, then lower the body.
    // The projected reach of the two upper links gives the limiting
    // ankle angle while the toes are still fixed to the stone.
    const dx=socket.x-ankle.x,dz=socket.z-ankle.z,dy=trunk.y+socket.y-ankle.y
    const d=Math.max(.001,Math.hypot(dy,dz))
    const limit=(d*d+dx*dx+length*length-.682*.682)/(2*d*length)
    const centre=Math.atan2(dz,dy)
    const span=Math.acos(Math.max(-1,Math.min(1,limit)))
    slant=Math.max(centre-span,Math.min(centre+span,slant))
    slant=Math.max(-1.22,Math.min(1.37,slant))
    // A heel can catch on the next step even when all four toes clear.
    // Bring it closer to the standing paw until the metacarpal clears.
    if(!r.flat&&Math.abs(slant)>.186){
      for(let j=0;j<4;j++){
        let clipped=false
        const rise=cos(slant),reach=sin(slant)
        for(const portion of [.276,.504,.731,.98]){
          const d=length*portion
          if(r.shelf(ankle.x,ankle.z+d*reach,.037)+.043>ankle.y+d*rise){
            clipped=true
            break
          }
        }
        if(!clipped)break
        slant*=.641
      }
    }
    const wrist=add(ankle,v(0,length*cos(slant),length*sin(slant)))
    y=Math.min(y,hostReach(wrist,socket,.688))
    feet.push({s,sign,k,socket,wrist,ankle,boot,curl})
  }
  const body=v(x,Math.max(y,.257),z)
  const rib=(x:number,y:number,z:number)=>add(body,rot(spine,v(x,y,z)))
  const pelvis=add(body,pelvisSite)
  r.pose(0,body,spine)
  r.pose(3,pelvis,pelvisQ)
  for(const leg of feet){
    const {s,sign,k,socket,wrist,ankle,boot,curl}=leg
    const origin=add(socket,v(0,body.y,0))
    const axis=canUnit(add(wrist,origin,-1))
    const knee=v(s*(.228+.172*curl+.197*land),-sign*axis.z-.137*flight,
                 sign*Math.min(-.153,axis.y)*1.214)
    hostChain(r,4+k,8+k,origin,wrist,knee,.354,.343)
    r.pose(18+k,wrist,canDown(add(ankle,wrist,-1)))
    r.pose(12+k,ankle,boot.q)
  }

  // Keep the muzzle trained on the mark while the back rises and
  // falls. The gaze leads the animal into a turn.
  const watch=-.121+.231*draw+.148*rear-.126*snap+.211*hurt+.121*land
              -.292*sniff+.025*sin(3.127*time)+.037*race*sin(bound-.911)
  const curious=.127*sin(time*1.37)*rest
  const face=r.follow(1,turn(.719*grade+watch,.28*steering+.119*rest*sin(1.663*time)+
              lead*(.098*draw-.11*snap+.135*hurt),curious+.228*hurt+.061*land),.719,.14)
  let head=rib(0,.082+.021*sin(time*2.6)-.129*draw-.097*sniff-.333*move*pitch,
                     -.531-.091*snap-.043*sniff+.055*draw+.058*collect)
  head=v(head.x,blend(head.y,.78+.051*sin(bound-.371)+.536*grade,.661*move),head.z)
  head=r.trail(1,head,.739,.126)
  const nose=add(head,rot(face,v(0,-.112,-.417)))
  head=add(head,v(0,Math.max(0,.027+r.floor(nose.x,nose.z)-nose.y),0))
  r.pose(1,head,face)
  const collar=canLerp(rib(0,.061,-.271),head,.55)
  r.pose(22,collar,pilTurn(spine,face,.57))
  const hinge=add(head,rot(face,v(0,-.05,-.089)))
  const pant=.147+.071*sin(3.76*time)+.107*race*sin(2*phase+.202)
  const gasp=.281*draw+.684*flight-.809*snap+.124*lag+.301*hurt
  let jaw=mul(face,turn(-Math.max(.018,pant+.145*move+gasp-.109*sniff)))
  const chin=add(hinge,rot(jaw,v(0,-.084,-.293)))
  jaw=mul(jaw,turn(Math.min(.944,Math.max(0,.014+r.floor(chin.x,chin.z)-chin.y)*3.52)))
  r.pose(2,hinge,jaw)

  const knot=add(pelvis,rot(pelvisQ,v(0,.059,.139)))
  const swing=.391*rest*sin(2.28*time)-.312*walk*sin(pace-.113)
             -.389*lead*race*sin(bound-.55)-.419*steering+lead*(.421*draw-.318*flight)
  const lift=.119+.143*rest+.206*sniff-.467*draw-.264*rear+.197*flight
             -.283*land+.112*walk*sin(pace)+.271*race*sin(bound-.661)
  const tail=r.follow(16,turn(lift,swing),.413,.141)
  r.pose(16,knot,tail)
  const distal=add(knot,rot(tail,v(0,.031,.313)))
  const tip=r.follow(17,turn(.186+.211*rest*sin(2.77*time)+.519*race*sin(bound-1.417)
                         -.481*flight+.266*lag-.418*land,
          swing+.416*sin(2.34*time-.716)*rest-.361*lead*race*sin(bound-1.231)),.31,.155)
  r.pose(17,distal,tip)
}

// Support points in millimetres. These are extrema of the actual
// painted models measured in successive directions around a sphere.
// Sampling the wedges separately keeps an edge of a tread from
// lifting an entire costume. The hands on the right are mirrored.
const hostContact={
  pilgrim:[
    420,41,3,-402,294,-67,-162,-483,206,0,-468,-166,23,462,-219,50,209,270,
    263,-489,43,-127,70,-346,309,338,85,-253,-482,-3,-322,116,205,127,70,-346,
    364,273,-134,-256,365,117,288,-24,240,164,-468,217,-275,342,-196,-137,-5,297,
    302,18,-214,204,-489,-86,43,463,-12,-302,18,-214,-165,-494,-124,-386,295,75,
    0,-494,258,-406,97,61,406,246,4,-316,302,168,-97,464,-111,342,259,139,
    37,347,180,-420,115,-31,-208,-473,183,204,321,-236,-317,367,-122,280,363,-126,
    93,-4,304,-97,372,-263,369,94,152,-390,113,125,91,126,-349,410,1,46,
    232,-470,136,276,243,190,-310,283,-198,-153,216,254,-344,345,49,352,325,-18,
    382,269,71,-98,124,-349,271,353,-167,-258,-473,52,111,-470,-141,214,307,170,
    31,359,-274,59,461,-196,324,328,-140,76,304,215,251,-496,4,188,343,145,
    207,364,-207,-202,-496,-81,-57,-496,244,-356,347,-80,-135,290,213,60,464,-26,
    405,4,-25,57,-486,251,-201,-180,-5,91,-180,-122,48,-228,159,0,71,-157,
    232,-271,12,0,-481,47,-100,-292,-161,-135,-297,162,140,-41,119,-241,49,-34,
    240,123,16,234,-62,-52,-89,326,38,-245,-61,159,-114,224,-157,-147,-61,-142,
    161,184,-130,-86,-118,125,-234,224,5,0,41,173,153,324,-28,157,111,160,
    -208,-340,-57,161,-322,-120,-151,60,142,144,-344,132,368,126,-120,154,14,-212,
    -197,117,-226,-335,157,-140,-189,378,-49,-42,-104,274,33,-317,-187,39,222,-267,
    0,-371,210,162,-180,112,269,202,-196,-83,105,246,-207,217,138,161,-96,250,
    -182,272,-251],
  hood:[
    307,117,50,-194,-304,196,-248,315,108,-16,-62,-237,211,-262,210,19,432,120,
    -273,-103,-52,273,-103,-52,-39,185,271,75,138,-208,29,-243,-139,264,289,84,
    80,-275,289,-101,117,-190,-326,127,65,-82,-268,289,-187,-244,-24,217,-236,30,
    -42,179,-189,124,-54,-194,-264,301,71,-88,-229,-127,-151,-226,267,0,432,87,
    -40,80,-233,147,-210,-103,253,298,108,-118,-53,-197,53,-144,-199,-319,145,32,
    -8,432,130,248,303,66,-67,-256,-103,3,7,-245,-38,235,257,147,-218,262,
    49,-218,-161,-52,-143,-200,-268,297,99,301,130,75,299,137,32,-13,-216,297,
    92,120,-209,298,-15,-15,98,388,127,-226,-223,29,-243,319,71,-206,-222,-33,
    -1,67,-242,207,-268,201,-198,-296,203,236,-211,27],
  writ_l:[
    132,-65,-58,-59,-275,-103,-34,54,21,70,-157,2,59,-246,-103,-78,-157,1,
    52,31,27,0,54,-35,-17,-292,-74,-64,19,-10,0,-6,47,-18,-299,-102,
    113,-3,-20,-84,-220,-30,84,-199,-30,104,-100,-91,0,54,39,39,54,2,
    -54,-12,30,-84,-81,-7,99,0,-40,-34,54,-16,25,-278,-75],
  writ_r:[
    157,-50,-58,-104,-117,-28,0,45,60,54,-185,-35,-24,44,-56,-27,-126,-96,
    -70,43,10,-53,-144,17,60,-157,17,70,47,-10,-83,-93,-84,-54,-171,-37,
    61,47,30,52,-150,-81,24,46,-56,0,-29,60,-98,-131,-54,-46,44,46],
  relic:[
    141,0,-41,-18,273,-17,-100,-149,41,50,-201,-81,-130,40,-85,42,0,120,
    28,-209,42,-107,52,75,27,48,-129,-96,-146,-84,116,118,40,96,146,-87,
    129,-81,42,-31,145,90,-33,198,-91,-50,-201,-81,-37,-102,106,133,0,-87,
    -139,0,42,30,261,-17,-100,149,40,127,-77,-86,-96,146,-84,70,102,91,
    -54,-197,34,70,-102,91,-42,0,120,0,267,-45,79,-176,32,-127,-77,-86,
    -46,48,-125,-4,-62,-126,137,41,35,24,193,57,110,0,77,33,198,-88,
    96,-146,-87,-129,81,31,0,-215,-31,127,80,-79,0,102,111,-77,-52,100],
  shoe:[
    72,-53,-112,-23,65,54,0,-96,80,-58,-90,-152,16,-23,-208,60,60,-17,
    29,-96,-187,-60,64,-17,48,54,43,-65,-90,-29,65,-90,-29,0,-90,-207,
    -42,-42,-190,-50,22,45,-27,-90,71,27,-90,71,0,50,69,0,62,-66,
    58,-90,-152,42,-41,-190,-61,-47,-156,-16,-26,-208,-33,-90,-193,51,65,-42,
    43,65,37,-72,-53,-112,-57,61,11,13,8,-136,-49,-4,-56,44,-27,38,
    0,-96,0,49,-1,-56,-48,-45,31,0,-33,79,-39,-9,-126,0,3,-87,
    -59,-96,-92,59,-96,-92,56,17,13,49,-79,30,-43,-96,27],
  thurible:[
    156,-204,-3,-154,-115,3,-2,-350,0,8,21,0,-3,-204,-156,3,-204,156,
    111,-115,-108,111,-115,108,-111,-224,108,-111,-224,-108,-111,-115,-108,-105,-115,112,
    111,-224,108,111,-224,-108,0,-115,-155,-154,-224,3,0,-115,155,154,-115,3,
    37,-272,-100,112,-268,-2,2,-268,112,-21,15,0,-44,-272,-97,0,-224,-155,
    0,-224,155,154,-224,-3,-100,-272,-37,100,-272,37,-37,-272,100,97,-272,-44,
    -97,-272,44,44,-272,97,-77,-268,81,-2,-268,-112,21,15,0,-111,-115,108,
    81,-268,77,-7,17,7,-8,21,0,-81,-268,-77,77,-268,-81,-83,-218,124,
    0,-122,0,7,-248,-1,64,-181,38,-68,-186,25,-2,-60,-70,2,-60,70,
    26,-184,-70,-69,-61,-4,69,-61,4,-32,-151,89,-52,-163,-81,98,-161,-43,
    -118,-167,-48,66,-79,-66,49,-167,117,-66,-79,66,-36,-292,-34,-34,-292,36,
    -47,-96,-103,47,-96,103,47,-127,-107,-106,-95,-45,106,-95,45,-106,-125,45,
    -41,-226,-49,126,-184,50,36,-292,34,0,-226,65,-126,-184,50,51,-207,-123,
    34,-292,-36,56,-226,-32,-8,-45,0,-50,-213,-117,115,-104,-42,127,-210,-53,
    -91,-170,94,92,-170,-98,-46,-104,116,-41,-104,-49,41,-104,49,-21,-156,-124,
    -64,-182,-31,0,-125,-84,93,-170,89,-38,-193,119,52,-218,125,-125,-218,-52,
    -127,-162,2,21,-158,76,-22,-104,61,24,-89,-29,127,-162,-2,-83,-125,-15,
    83,-125,15,30,-40,-30,30,-40,30,2,-162,127,-108,-161,-94,-112,-232,22,
    115,-228,23,56,-226,32,34,-229,-83,-33,-89,19,-54,-205,65,-37,-241,7,
    -105,-85,8,-98,-228,65,98,-228,65,108,-81,-2,-51,-60,-48,2,-95,98,
    61,-151,-73,6,-82,-107,98,-131,69,-72,-133,-111,-20,-231,103,22,-156,-129,
    -78,-81,-75,78,-81,75,0,-308,-15],
  maniple:[
    68,0,1,-32,-572,-91,-137,-122,73,60,-274,62,-54,0,78,59,-449,-78,
    -64,0,14,-95,-461,-91,-10,-386,56,54,0,62,16,-555,-104,-137,-171,2,
    24,-506,-115,-72,-390,23,-25,0,-9,-43,-546,-110,-72,-535,-92,-99,-39,71,
    -33,-164,88,-126,-205,66,68,-1,49,-67,3,66,-106,-82,84,-124,-113,9,
    53,-163,73,-137,-228,-8,-88,-485,-99,-118,-164,80,-10,-531,-59,-137,-164,70,
    -123,-80,73,33,-338,-41,-45,-285,33,0,-114,3,10,-228,-18,-33,-396,-69,
    -106,-337,-38,-13,-82,78,-62,-171,-15,56,-171,-3],
  lattice:[
    383,333,54,-239,-563,13,-381,354,14,239,-563,81,138,156,-207,0,-563,245,
    83,-563,-139,0,437,148,-220,159,-189,0,437,-66,-156,-563,199,365,362,-28,
    -83,-563,-139,-371,301,84,156,-563,199,210,-563,-52,-338,353,-64,277,198,-155,
    -239,-563,81,-156,-563,-105,-324,206,-102,310,-106,-44,346,266,98,210,-563,146,
    -71,437,94,-283,181,-153,239,-563,13,-210,-563,146,83,-563,233,305,330,-86,
    -210,-563,-52,-83,-563,233,156,-563,-105,0,-563,-151,71,437,94,-135,169,-200,
    -311,-108,-39,-53,437,-41],
  veil:[
    247,-481,117,-160,305,4,-231,-517,114,130,198,-209,91,185,220,-112,-71,-248,
    78,-374,-150,165,302,4,-92,180,222,-118,221,-202,0,-316,229,-227,-139,-99,
    112,-71,-248,227,-139,-99,-78,-374,-150,-191,127,115,-63,286,125,231,-517,113,
    207,115,71,-37,325,-34,-215,164,-23,-247,-374,117,0,327,44,157,191,153,
    215,163,-24,0,192,-229,117,221,-202,-176,67,-176,0,175,236,-180,191,111,
    -247,-481,117,177,12,-182,-132,186,-210,-144,-269,-150,111,247,138,53,327,-17,
    236,-206,-69,247,-374,117],
  psalm_l:[
    132,-65,-58,-111,-274,-85,-34,54,21,111,-245,-85,0,-105,28,52,31,27,
    0,54,-35,-32,-291,-56,109,-195,-26,-109,-216,-26,-64,19,-10,104,-100,-91,
    113,-3,-20,-36,-299,-85,0,-6,47,0,54,39],
  gate:[
    635,269,-21,-454,-615,16,-590,321,148,454,-615,16,-220,-155,-440,118,112,471,
    0,-615,378,-443,304,-264,0,-615,-346,253,266,-341,117,321,428,539,269,278,
    385,-293,-315,-327,48,425,321,-615,272,154,412,-151,-321,-615,-240,-321,-615,272,
    -334,321,375,321,-615,-240,202,-152,-439,450,216,-283,341,42,423,454,301,-256,
    -451,-189,-261,-539,269,-164,-635,269,135,-271,412,68,230,412,144,-207,109,-410,
    500,321,276,-54,412,-183,590,321,8,153,-402,-408,54,412,235,-253,266,-341,
    -153,-402,-408,-461,178,-278,219,109,-410,-360,269,388,-230,412,-92,-385,-293,-315,
    264,-382,-374,-264,-382,-374,-207,-592,326,504,112,289,126,269,448,-154,412,203],
  visor:[
    264,161,0,-178,-234,83,-260,269,11,100,-76,-257,159,-234,127,0,213,237,
    39,256,-209,-116,-76,-257,118,352,60,-48,-234,212,0,-234,-146,247,-88,-121,
    -251,-93,-94,185,201,170,253,275,-1,-131,190,-208,-185,188,170,162,-215,-117,
    -162,-215,-117,-118,352,63,185,201,-170,-253,93,-122,48,-234,212,-152,254,-149,
    115,121,-241,-255,144,63,126,-202,-172,-130,-234,165,-122,-194,-182,184,-234,36,
    240,109,-141,-68,150,235,-126,106,-245,229,160,122,68,155,235,215,-139,58,
    0,273,192,-114,213,208],
  crown:[
    190,246,0,-186,186,-1,20,0,25,-130,370,0,130,370,-1,-7,0,-31,
    185,186,-2,-188,276,0,-29,0,14,167,294,18,167,294,-18,-175,273,-18,
    -175,228,18,32,0,0,0,351,-18,178,301,0,-154,313,18,-7,0,31,
    -1,362,15,20,0,-25,167,207,18],
  fist:[
    221,16,-171,-182,74,132,-166,-239,-69,95,-198,145,-167,45,-236,123,74,196,
    188,-228,-69,106,184,-33,-95,-198,145,154,-101,-227,-106,184,-33,-44,74,230,
    154,45,-244,-168,-149,-194,23,184,106,209,74,51,-214,21,-199,-190,-125,74,
    174,-116,112,183,121,-131,-196,111,-118,0,184,-108,-96,146,147,42,-116,207,
    142,146,98,-202,-210,-70,-163,146,36,197,-92,-209,-118,-116,173,-154,-101,-227,
    -197,-93,-209,34,146,174,33,-198,172,182,74,132,44,74,230,-209,74,51],
  sabat:[
    146,-93,-179,-48,114,106,-120,-157,-251,0,-168,155,31,-40,-347,124,105,-22,
    59,-168,-312,-124,112,-22,-135,-157,-34,55,92,120,102,-157,69,-85,-75,-315,
    0,-157,-347,142,-157,-148,-55,-157,140,0,108,-110,-99,81,83,85,-72,-315,
    99,95,83,120,-157,-251,55,-157,140,-146,-93,-178,-68,-157,-322,-31,-46,-346,
    104,113,-68,89,114,74,-142,-157,-148,0,88,134,0,-138,165,-124,-82,-256,
    135,-157,-34],
  carillon:[
    376,-297,0,-229,216,16,-338,-301,-163,-84,-300,366,0,-25,-358,148,289,19,
    76,-324,-342,-51,216,247,-338,-301,163,234,-298,294,-6,307,-132,294,-297,-234,
    -39,348,76,-163,-300,-338,143,216,201,164,188,-178,-175,188,-171,245,188,0,
    -179,216,164,-376,-302,0,338,-297,163,-234,-301,294,84,-299,366,163,-298,-338,
    60,348,17,0,-299,-376,-51,216,-215,-56,348,4,206,216,119,-76,-324,342,
    213,-324,274,51,216,247,27,348,83,332,-324,-78,-233,-289,-292,338,-297,-163,
    -213,-324,-274,206,216,-87,51,216,-215,213,-324,-274,-341,-324,0,-267,-324,219],
  ribs:[
    246,78,-234,-41,24,427,-154,-167,-283,-20,370,-75,-16,143,-485,81,-278,-201,
    95,188,391,-245,87,-245,0,-190,-429,-122,-219,-37,-96,219,266,148,-163,16,
    -27,-295,-251,83,69,-479,39,14,427,-79,68,-485,173,-93,-331,-51,-254,-6,
    195,200,-134,-188,-107,11,-96,158,344,197,-135,-218,51,-254,-15,69,156,-427,
    -195,200,-134,-167,-96,-338,-197,-135,-218,-9,-8,428,31,-256,-333,144,15,216,
    2,375,-57,-115,-250,-193,214,160,-216,-28,80,428,48,133,-482,3,205,361,
    67,14,-485,-150,129,-356,-30,-23,-485,-11,-256,-347,-231,83,-114,27,-295,-251,
    -232,150,-187,-48,133,-482,152,-167,-286,22,156,48,-63,-95,199,0,222,-235,
    191,54,4,-150,74,138,95,226,189,0,-108,38,-127,187,9,-6,83,241,
    52,222,-89,167,-5,-139,179,47,-359,-163,52,1,150,117,126,-161,-7,-190,
    -7,289,51,68,-92,164,101,146,-296,-11,39,-370,-73,201,127,-77,249,-108,
    132,-184,-111,-33,182,-352,-13,-214,-119,96,86,314,-106,-149,95,113,-37,35,
    -115,160,-241,-86,-28,99,117,120,-77,-117,54,277,-174,-93,-108,64,-90,-422,
    -141,12,-368,152,-8,-253,15,-6,316,183,-73,-48,-114,117,-77,96,168,-177,
    130,192,4],
  snout:[
    227,200,96,-15,-55,-435,-224,225,177,14,-51,117,59,-149,-336,-59,-149,-336,
    223,235,174,-22,176,-119,193,280,121,0,40,-391,-156,-6,-16,-161,129,-127,
    41,-27,-420,156,-6,-16,-164,-15,-117,-51,-34,117,164,-15,-117,-233,202,115,
    -41,-16,-414,18,-27,143,161,129,-127,15,-56,-435,70,-66,18,61,-24,117,
    31,160,57,0,-61,-173,47,81,-222,-113,189,23,35,48,-75,-68,15,-271,
    -51,-81,-54,153,108,48,59,-23,-295,-203,99,36,-79,82,-50,-80,91,84,
    77,172,-55,-59,77,-171],
  jaw:[
    141,-43,35,-21,-60,-304,-141,-50,52,-107,64,15,107,64,15,36,9,-262,
    36,-83,-275,-36,9,-261,120,-85,-20,94,38,55,-120,-85,-20,136,-58,55,
    -94,38,55,21,-60,-304],
  pelvis:[
    209,10,-25,-159,38,203,-73,51,-249,125,-112,202,2,225,-4,-181,-88,69,
    124,115,183,-173,169,-29,53,98,-249,-117,-111,213,162,187,-13,44,-104,-24,
    37,13,-249,-209,10,-25,173,13,198,-2,153,173,181,-88,69,-107,207,-80,
    -76,73,52,0,-2,191,-66,-39,-102,76,73,52,21,190,-143,117,86,-102,
    -38,-97,81,73,-39,94,-108,92,-102,-116,140,139,81,-26,-102,-110,-19,119,
    164,59,107],
  collar:[
    244,-96,181,-158,119,-95,0,-341,-90,-190,-156,234,-88,233,229,73,56,-209,
    214,138,189,86,-262,232,29,203,-97,-239,60,200,-188,-129,-50,-82,17,-209,
    194,-39,-86,175,90,-91,228,82,232,127,212,202,0,113,-209,-234,-116,187,
    218,-151,223,-72,-255,186,-61,198,-105,179,-141,-58,19,-55,-209,78,-4,-209],
  pad:[
    69,-26,-62,-53,1,29,-55,-55,-112,21,-27,60,0,45,-25,55,-55,-112,
    0,39,39,-60,18,-62,20,20,-86,-34,-49,17,53,1,29,64,14,-58,
    -21,-27,60,58,-56,-46,-37,39,7,-18,-40,-124,37,39,7,-70,-25,-68,
    -58,-56,-46,14,-49,37,-53,-27,29,53,-27,29,-21,1,60,18,-54,-124,
    21,1,60,59,-25,-103,-28,0,-101,-59,-25,-103,-48,-63,-59,-14,21,-84,
    17,-23,-118,35,38,-39,30,39,24,-30,39,24],
  switch:[
    40,-3,23,-2,40,356,-41,-3,26,0,15,-29,-25,-25,184,29,-16,235,
    -5,-28,-4,-30,2,286,25,7,317,-1,36,2,14,50,309,-14,50,309,
    -20,-2,-19,20,-2,-19,26,-28,131,13,29,-11,0,20,77,-36,-14,127,
    0,33,243,1,19,158,-5,-34,60,-24,-15,235,34,-13,181,38,-12,77,
    -38,-11,78,-9,21,197,17,8,115,0,-2,36,28,-5,279],
  stole:[
    155,-540,-47,-126,-1081,-300,-116,0,11,116,0,53,148,-988,-248,-148,-671,-54,
    51,-1133,-295,-204,-969,-237,-1,-1121,-226,64,0,-14,-119,-272,35,133,-273,38,
    45,-1007,-303,-32,0,-25,-188,-896,-171,32,-1089,-312,121,-136,57,-123,-408,21,
    21,-1134,-296,119,-1038,-247,144,-408,3,0,0,41],
  caul:[
    136,-772,145,-1,-1584,381,-102,0,10,102,0,51,-178,-1432,367,130,-1451,356,
    -109,-1544,312,47,-1596,317,55,0,-8,56,-962,137,9,-1454,394,-28,0,-20,
    130,-960,175,-102,-1346,255,18,-1597,315,-168,-1298,310,47,-1146,179,103,-1501,358,
    127,-1305,283,-83,0,21,10,-1494,396,-55,-963,154,97,0,56,-137,-1395,372],
  pennant:[
    121,-343,64,16,-739,68,-91,0,9,-159,-573,116,91,0,49,116,-593,106,
    -1,-726,132,-98,-686,66,49,0,-4,9,-596,145,44,-737,73,-25,0,-16,
    -96,-258,88,42,-502,27,117,-496,67,10,-636,147,92,-643,107,103,-173,70],
  train:[
    467,-674,40,-243,0,107,-448,-735,192,257,0,100,33,-617,439,322,-757,309,
    -466,-636,40,0,1,229,-122,-746,395,447,-681,192,446,-747,142,-299,-728,344,
    221,-648,393,-237,0,61,-117,0,216,236,0,61,188,0,182,-429,-664,224,
    -436,-742,167,-171,-557,370,115,-756,369,-319,-743,321,0,-620,442,453,-718,173,
    431,-580,174,-446,-548,52,-397,-555,218,-155,-714,397,-96,1,224,-274,-587,320,
    -238,0,118,-176,-663,394,-420,-587,198,253,0,111,88,-744,383,244,-632,371],
  fringe:[
    200,24,25,-127,-448,-62,-187,28,13,153,-366,-80,-185,-233,-114,-94,25,-34,
    9,-398,-117,130,26,-18,-43,26,45,-1,-425,-108,14,-278,-116,-199,-181,-72,
    62,-365,-45,-169,-335,-86,168,26,37,178,-179,-43,194,-101,-10,-160,26,-8,
    -196,-215,-92,3,-369,-122,-196,-148,-68,-189,-236,-111,159,-292,-73,-183,26,17],
  tatters:[
    200,-317,-20,-142,1,69,-192,-374,-55,142,1,58,90,0,-13,200,-381,-38,
    54,-363,-90,-73,0,-4,-46,-377,-15,-97,-380,-90,125,-365,-78,-163,-363,-75,
    180,-191,19,-170,-191,17,167,-378,-25],
  tabard:[
    207,-361,-13,-170,-722,-230,-155,0,15,155,1,60,62,-774,-226,-200,-447,-8,
    -273,-609,-146,198,-628,-159,86,0,-29,-161,-182,50,-43,0,-39,61,-648,-233,
    180,-183,53,160,-679,-157,-254,-582,-97,43,-730,-243,-166,-273,45,-129,0,31,
    28,-775,-223],
}

// Sample a prop in its own local frame. Most of the time the whole
// prop lies over one stone. On the stairs each point sees its own tread.
function hostBed(r:HostRig,p:Vec3,q:Quat,samples:number[],mirror=1) {
  const x=canRot(q,canV(mirror*.001,0,0))
  const y=canRot(q,canV(0,.001,0))
  const z=canRot(q,canV(0,0,.001))
  const c=hostContact
  const gap=samples===c.thurible?.057:
            samples===c.sabat||samples===c.gate||samples===c.carillon||samples===c.snout?.126:
            samples===c.pad||samples===c.shoe?.043:
            samples===c.veil||samples===c.hood||samples===c.ribs?.124:
            samples===c.stole||samples===c.caul||samples===c.pennant?.171:.089
  const shell=samples===c.fist||samples===c.shoe||samples===c.ribs||samples===c.snout||
              samples===c.pilgrim||samples===c.fringe||samples===c.pad||samples===c.pelvis
  let high=-3
  if(r.flat){
    for(let k=0;k<samples.length;k+=3){
      high=Math.max(high,-x.y*samples[k]-y.y*samples[k+1]-z.y*samples[k+2])
    }
    return high
  }
  for(let k=0;k<samples.length;k+=3){
    const u=samples[k],v=samples[k+1],w=samples[k+2]
    const a=p.x+x.x*u+y.x*v+z.x*w, b=p.z+x.z*u+y.z*v+z.z*w
    let tile=r.shelf(a,b,gap)
    // Round the exposed edges of deep shells against a stair nose.
    if(shell)tile=Math.max(tile,r.shelf(a,b,gap+.081)-.066)
    high=Math.max(high,tile-x.y*u-y.y*v-z.y*w)
  }
  return high
}

function hostSink(p:Vec3,y:number) { return canV(p.x,y,p.z) }

// Orient a bone along its solved axis. Parallel transport its previous
// roll across a bent knee or elbow instead of snapping at the zenith.
function hostBend(r:HostRig,id:number,a:Vec3,b:Vec3) {
  const d=canUnit(canAdd(b,a,-1))
  let q=canDown(d)
  if(r.nearby){
    const old=r.angle(id)
    const dir=canRot(old,canV(0,-1,0))
    const axis=canCross(dir,d)
    const w=1+canDot(dir,d)
    if(w>.00001)q=canMul(pilUnitQ({x:axis.x,y:axis.y,z:axis.z,w}),old)
  }
  r.pose(id,a,q)
}

// The elbow and knee move along a circle for a fixed hand or foot.
// When an unconstrained bend hits stone, use the nearest reachable
// point on that circle which still clears the surface.
function hostFold(r:HostRig,upper:number,lower:number,a:Vec3,b:Vec3,pole:Vec3,
                  first:number,second:number,pad:number,settle:number,rootWidth=0) {
  const add=canAdd,dot=canDot,unit=canUnit
  const delta=add(b,a,-1)
  const forward=dot(delta,delta)>.0000001?unit(delta):canV(0,-1,0)
  const project=(v:Vec3)=>unit(add(v,forward,-dot(v,forward)))
  const length=Math.min(first+second-.00001,Math.max(Math.abs(first-second)+.0001,canLength(delta)))
  const along=(length*length+first*first-second*second)/(2*length)
  const radius=Math.sqrt(Math.max(0,first*first-along*along))
  const centre=add(a,forward,along)
  let dir=project(pole)
  if(dot(dir,dir)<.9)dir=project(Math.abs(forward.y)<.9?canV(0,1,0):canV(1,0,0))
  if(r.nearby){
    const old=project(canRot(r.angle(upper),canV(0,-1,0)))
    if(dot(old,dir)<.952 && dot(old,old)>.998){
      const cross=canCross(forward,old)
      dir=unit(add(old,cross,dot(cross,dir)<0?-.311:.311))
    }
  }
  const up=project(canV(0,1,0))
  let mid=add(centre,dir,radius)
  if(radius*up.y>.001){
    const tangent=canCross(forward,up)
    const sign=dot(tangent,dir)<0?-1:1
    let h=dot(dir,up)
    for(let i=0;i<3;i++){
      let level=r.shelf(mid.x,mid.z,pad*1.042)+pad
      if(!r.flat){
        for(const foot of [a,b]){
          const reach=pad*(foot===a?.741:.567)+(first===.457?.024:0)
          for(const d of [.274,.582,.789]){
            const x=pilBlend(foot.x,mid.x,d),z=pilBlend(foot.z,mid.z,d)
            const width=foot===a&&rootWidth?pilBlend(rootWidth,pad,d):reach
            const ground=r.shelf(x,z,width)+width
            level=Math.max(level,foot.y+(ground-foot.y)/d)
          }
        }
      }
      const required=(level-centre.y)/(radius*up.y)
      const low=Math.min(1,Math.max(-1,required))
      const k=Math.max(low,i===0?pilBlend(h,low,settle):h)
      if(k===h)break
      h=k
      mid=add(add(centre,up,h*radius),tangent,sign*radius*Math.sqrt(Math.max(0,1-h*h)))
    }
  }
  const tip=add(a,forward,length)
  hostBend(r,upper,a,mid)
  hostBend(r,lower,mid,tip)
  return {mid,tip}
}

// The upper corner of each cloth panel stays pinned. Push the bias
// outward until its lowest weighted thread comes to rest.
function hostSpread(r:HostRig,id:number,p:Vec3,samples:number[],yaw:number,
                    angle:number,side:number,fall:number) {
  const v=canEuler
  const rest=angle*(1-.941*fall)
  let ready=v(side*rest,yaw)
  const need=(q:Quat)=>hostBed(r,p,q,samples)+.013-p.y
  let depth=need(ready)
  if(depth>0){
    let lo=rest,hi=2.133
    for(let n=0;n<8;n++){
      const m=(lo+hi)*.5
      const q=v(side*m,yaw)
      if(need(q)>0)lo=m
      else hi=m
    }
    ready=v(side*hi,yaw)
  }
  const q=r.follow(id,ready,fall===1?1:.612,.301)
  const lift=need(q)
  if(lift>.119)r.pose(id,p,ready)
  else r.pose(id,hostSink(p,p.y+Math.max(0,lift)),q)
}

// The last directed motion ends in the same frame as the gameplay
// impulse. Its direction persists through the unforced part of the fall.
function hostFall(w:World,r:HostRig,i:number,kind:string,yaw:number,time:number,
                  speed:number,t:number) {
  const age=Math.round(t*90), key="e"+i+"_"
  // During hit stop the committed pose and the impact clock stand
  // still together. Consume the incoming footfall only once.
  if(age===1 && r.nearby && w.value(key+"age")===1 && speed<.002)return
  // Once the last bounce of the Votary's mask dies out, hold the
  // whole pose. Re-solving a folded elbow across two adjacent treads
  // can otherwise lift it back and forth after the hand is still.
  if(kind==="votary" && age>=54 && r.nearby && speed<.001 &&
     Math.abs(r.spin)<.0001 && w.value(key+"age")>=53)return
  const mark=age>1?canRot(canEuler(0,-yaw),canV(w.value(key+"mark_x"),0,w.value(key+"mark_z"))):canV(0,0,1)
  const side=mark.x<0?-1:1
  const heading=Math.max(-1.32,Math.min(1.32,Math.atan2(mark.x,mark.z)))
  const ramp=(a:number,b:number)=>canRamp(age,a,b)
  const pulse=(a:number,b:number,c:number)=>ramp(a,b)*(1-ramp(b,c))
  const drop=(a:number,b:number)=>{
    const u=Math.min(1,Math.max(0,(age-a)/(b-a)))
    return u*u
  }
  const stay=(id:number,p:Vec3,rate:number)=>r.trail(id,p,.863,rate)
  const stroke={r,age,side,heading,ramp,pulse,drop,stay,speed,time}
  if(kind==="hound")hostTumble(stroke)
  else hostCollapse(stroke,kind)
}
type HostStroke={
  r:HostRig,age:number,side:number,heading:number,speed:number,time:number,
  ramp:(a:number,b:number)=>number,
  pulse:(a:number,b:number,c:number)=>number,drop:(a:number,b:number)=>number,
  stay:(id:number,p:Vec3,rate:number)=>Vec3
}

// The first three recovery steps alternate in world space. A foot that
// failed to catch the ground flies through into the final folded pose.
function hostCatch(o:HostStroke,heavy:boolean,j:number,step:Quat,fall:number,socket:Vec3) {
  const {r,side,age,speed,ramp}=o
  const v=canV,s=j?1:-1,id=8+j
  const turn=canEuler, last=r.last(id), old=r.angle(id)
  const width=heavy?.282:.176
  const sole=heavy?hostContact.sabat:hostContact.shoe
  if(age===1 && r.nearby && Math.hypot(last.x-socket.x,last.z-socket.z)<(heavy?.529:.434)){
    const bed=hostBed(r,last,old,sole)+.009
    return {p:hostSink(last,Math.max(bed,last.y-.056)),q:old}
  }
  const span=heavy?6:5
  const index=Math.max(0,age-2)
  const lift=(1+index%span)/span
  const transfer=(Math.floor(index/span)%2?-1:1)*side===s
  const moving=speed>.57&&age<21
  const swing=transfer&&moving?Math.sin(Math.PI*lift):0
  const letGo=(heavy?18:19)+(s===side?0:4)
  const planted=age<letGo&&r.nearby&&(!transfer||!moving)&&
          Math.hypot(last.x-socket.x,last.z-socket.z)<(heavy?.529:.447)
  if(planted){
    const floor=hostBed(r,last,old,sole)+(heavy?.008:.004)
    if(last.y<floor+.112)return {p:hostSink(last,floor),q:old}
  }
  const short=s===side
  const catchZ=moving?.198-.063*swing:.038*s
  const distance=heavy?(short?.794:1.027):(short?.628:.911)
  const foot=canRot(step,v(s*(width+fall*(short?.263:.071)),0,
                    pilBlend(catchZ,heavy?distance:-distance,fall)))
  const target=canMul(step,turn((heavy?-1.039:1.188)*fall,-s*(.147+.338*fall),-s*fall*(short?.961:.346)))
  const q=r.follow(id,target,.664,.233)
  const dist=Math.hypot(last.x-foot.x,last.z-foot.z)
  const rate=Math.min(1,(age>=17?.097:age<=4?.115:heavy?.183:.213)/Math.max(.00001,dist))
  let p=r.nearby?canLerp(last,foot,rate):foot
  const radius=(heavy?.492:.406)/Math.max(.001,Math.hypot(socket.x-p.x,socket.z-p.z))
  if(age<19 && radius<1)p=canLerp(socket,p,radius)
  const floor=hostBed(r,p,q,sole)+(heavy?.012:.007)
  const kick=(short?.164:.054)*ramp(20,27)*(1-ramp(27,38))
  const slip=r.nearby&&Math.abs(last.y-floor)<.13&&Math.hypot(p.x-last.x,p.z-last.z)>.004&&age<=25
  const y=floor+kick+Math.max(swing*(heavy?.081:.109),slip?.021:0)
  const raised=r.nearby?Math.max(floor,last.y-.094,Math.min(y,last.y+(age<=4?.059:.081))):y
  return {p:hostSink(p,raised),q}
}

// Use the same centre beat as the threat and the actual strike. The
// shoulder starts hauling before the forearm, then the coals overtake
// the wrist on the way down. The burning cord is one continuous chain.
function hostCenser(r:HostRig,palm:Vec3,hand:Quat,beat:number,time:number,step:number,
                    hurt:number,fall?:HostStroke) {
  const v=canV,add=canAdd,rot=canRot,sin=Math.sin,cos=Math.cos
  const down=v(0,-1,0), length=.18
  const eye=add(palm,rot(hand,v(.122,-.048,-.058)))
  const pull=r.nearby?add(eye,r.last(21),-1):v(0,0,0)
  const ramp=(a:number,b:number)=>canRamp(beat,a,b)
  const cast=ramp(-35,-14)*(1-ramp(8,24))
  const whip=ramp(-13,15)
  const thrust=cast*(1-.46*hurt)
  const settle=fall?fall.ramp(16,44):0
  let p=eye
  for(let j=0;j<=4;j++){
    const u=j*.25, lamp=j===4, id=21+j
    const sway=.123*sin(time*2.83-.784*u)-.206*step
    let d=canUnit(v(.173+.074*sin(time*1.537)+.223*hurt,-1,sway-.044-.301*hurt))
    if(fall){
      // A low arc away from the ribs, then the first three lengths
      // settle on the paving. The fourth reaches back up to the eye.
      const a=1.28-.832*fall.heading+.64*u-.471*fall.ramp(19,38)
      const arc=.412+.524*fall.pulse(1,11,23)+
                fall.ramp(14,32)*(.412+.423*u)+.23*fall.pulse(31,35,42)
      const tilt=pilBlend(arc,[.829,1.336,1.391,1.418,1.349][j],settle)
      d=v(sin(a)*sin(tilt),-cos(tilt),-cos(a)*sin(tilt))
    }else if(cast){
      const a=1.916-3.758*whip+(u-.5)*.291-.304*ramp(-12,-2)*(1-ramp(1,11))+
              .437*ramp(-28,-19)*(1-ramp(-18,-6))
      const tilt=1.601+.218*(1-ramp(-13,-3))-.139*ramp(1,14)-.091*u-
                 .129*ramp(-12,-3)*(1-ramp(2,11))
      d=canLerp(d,v(sin(a)*sin(tilt),-cos(tilt),-cos(a)*sin(tilt)),thrust)
    }
    // A lateral movement of the bail initially leaves the weight
    // behind. Each succeeding link takes a little longer to respond.
    const lag=(1-thrust)*(1-settle)*(.87+1.47*u)
    const target=canDown(add(d,v(pull.x,0,pull.z),-lag))
    const speed=.395+.51*thrust-.079*u
    let q=r.follow(id,target,speed,.164+.151*thrust)
    if(p.y<r.shelf(p.x,p.z,.376)+(lamp?.368:.325)){
      const clear=(q:Quat)=>{
        if(lamp)return p.y>=hostBed(r,p,q,hostContact.thurible)+.012
        const tip=add(p,rot(q,down),length)
        const floor=r.shelf(tip.x,tip.z,.072)+(j===3?.114:.033)
        if(r.flat)return tip.y>=floor
        // Ease the links ahead of the first one touching a riser.
        const rise=r.shelf(tip.x,tip.z,.164)+(j===3?.068:j===2?.036:.016)
        return tip.y>=Math.max(floor,rise)
      }
      if(!clear(q)){
        // Rotate about the previous eye until the tip clears the
        // highest supporting tread. No change of length is allowed.
        const axis=rot(q,down), yaw=Math.atan2(axis.x,-axis.z)
        const lift=(a:number)=>canDown(v(sin(yaw)*sin(a),-cos(a),-cos(yaw)*sin(a)))
        let lo=Math.acos(Math.max(-1,Math.min(1,-axis.y))),hi=2.633
        for(let k=0;k<8;k++){
          const mid=(lo+hi)*.5
          if(clear(lift(mid)))hi=mid
          else lo=mid
        }
        q=lift(hi)
      }
    }
    r.pose(id,p,q)
    p=add(p,rot(q,down),length)
  }
}

// The little oval can leave both hands. The lower edge strikes first,
// rebounds, rolls onto its rim and finally turns its face to the sky.
function hostDropMask(o:HostStroke,start:Vec3,q:Quat,axis:Quat) {
  const {r,side,ramp,pulse,drop,stay}=o
  const v=canV,turn=canEuler
  const release=ramp(5,12)
  const u=ramp(6,43), angle=.311+1.23*ramp(8,36)
  const tipped=canMul(axis,turn(angle-.417*pulse(36,40,49),side*(.157+.747*u),side*(.206+2.86*u)))
  const face=r.follow(14,pilTurn(q,tipped,release),.763,.208)
  const loose=canRot(axis,v(side*(.218+.449*u),0,-.389-.32*u))
  const p=stay(14,canLerp(start,loose,release),.143)
  const tile=hostBed(r,p,face,hostContact.relic)+.015
  const arc=pilBlend(1.379,tile,drop(11,38))+.046*pulse(5,12,24)
  const bounce=.131*pulse(38,42,48)+.034*pulse(48,50,53)
  const h=pilBlend(start.y,arc+bounce,release)
  r.pose(14,hostSink(p,Math.max(tile,h)),face)
}

function hostCollapse(o:HostStroke,kind:string) {
  const {r,age,ramp,pulse,drop,stay,heading,side,time}=o
  const v=canV,add=canAdd,rot=canRot,turn=canEuler,mul=canMul,mix=pilBlend
  const c=hostContact
  const heavy=kind==="beadle",singer=kind==="singer"
  // The chanter's suspension fails a few beats after the blow. The
  // beadle tries to brace on both knees under the weight of the bells.
  const strike=heavy?39:singer?43:32
  const sign=heavy?-1:1
  const flinch=pulse(0,8,21), curl=ramp(9,strike-2)
  const yieldToBlow=ramp(0,7)
  const crash=drop(heavy?18:12,strike)
  const settle=ramp(strike-1,strike+17)
  const bounce=pulse(strike,strike+4,strike+11)
  const recover=pulse(strike+11,strike+14,strike+18)
  const axis=mul(r.bank(ramp(14,strike)),turn(0,heading*(heavy?.49:.832)*ramp(0,20)))
  const tilt=sign*(1.53*crash+.143*bounce+.033*recover)
  const pitch=tilt+(heavy?-.073:singer?-.047:-.211)*(1-curl)+(.339+.158*Number(!heavy))*flinch+
               sign*(heavy?.793:.39)*pulse(11,26,strike)
  const lean=-side*(.262*flinch+.058*curl)
  const twist=side*(.466*flinch+(heavy?.091:singer?.36:.183)*curl)
  const pose=mul(axis,mul(turn(pitch,0,lean),turn(0,twist)))
  const spine=r.follow(0,pose,.328+.498*yieldToBlow,.068+.106*yieldToBlow)
  const toeTime=ramp(15,heavy?41:35)
  const hips=drop(heavy?9:10,heavy?26:27)
  const legWidth=heavy?.238:.11
  let hip=rot(axis,v(.04*side*curl,(heavy?1.165:.883)+.034*flinch-
              (heavy?.821:.685)*hips+.079*pulse(26,30,35),sign*(-.169*hips+.085*flinch)))
  const feet=[]
  if(!singer){
    const support=hostTile(r,hip.x,hip.z,heavy?.305:.177,heavy?.27:.191)
    hip=hostSink(hip,hip.y+support*hips)
    const site=stay(10,add(hip,rot(axis,v(-legWidth,0,0))),.088)
    hip=add(site,rot(axis,v(legWidth,0,0)))
    for(let j=0;j<2;j++){
      const s=j?1:-1
      const socket=add(hip,rot(axis,v(s*legWidth,0,0)))
      const boot=hostCatch(o,heavy,j,axis,toeTime,socket)
      const reach=heavy?1.179:.894
      hip=hostSink(hip,Math.min(hip.y,hostReach(boot.p,hostSink(socket,0),reach)))
      feet.push({s,j,boot})
    }
  }

  // Catch the body before any part of the mantle or the shoulder bells
  // would cross the stone. The head has a later, smaller second impact.
  const swing=mul(spine,turn(.026,0,-.033*side))
  const place=singer?rot(axis,v(.073*side*curl,1.782+.079*flinch-1.566*crash,.139*curl)):
        add(hip,rot(spine,v(0,heavy?.553:.352,0)))
  let chest=stay(0,place,.062+(heavy?.091:.085)*yieldToBlow)
  const trunk=heavy?c.gate:singer?c.lattice:c.pilgrim
  let bed=hostBed(r,chest,spine,trunk)+(heavy?.015:.011)
  const joints=[]
  for(let j=0;j<2;j++){
    const s=j?1:-1
    const shoulder=rot(spine,v(s*(heavy?.553:singer?.281:.237),heavy?.187:singer?.232:.212,.016))
    const bell=mul(spine,turn(.028+.35*bounce,.19*flinch,s*(.291+.494*curl)))
    const p=add(chest,shoulder)
    if(heavy)bed=Math.max(bed,hostBed(r,p,bell,c.carillon)+.019-shoulder.y)
    else bed=Math.max(bed,hostTile(r,p.x,p.z,.12,.12)+(singer?.091:.159)-shoulder.y)
    joints.push({s,j,shoulder,bell})
  }
  const rest=mix(chest.y,bed,settle)
  chest=hostSink(chest,Math.max(bed,rest)+(heavy?.027:.069)*bounce+.015*recover)
  const rib=(x:number,y:number,z:number)=>add(chest,rot(spine,v(x,y,z)))
  const crown=heavy?rib(0,.462,-.119):singer?rib(0,.545,-.047):rib(0,.421,-.106)
  const whiplash=pulse(2,13,22)
  const nod=drop(strike-6,strike+3)
  const jaw=turn((heavy?-.046:singer?-.171:.121)*(1-curl)+.275*whiplash-
                sign*.42*pulse(12,strike-2,strike+4)+sign*.151*nod,
                side*(.453*flinch+.587*curl),-side*(.168+.187*curl))
  const face=r.follow(1,mul(spine,jaw),.623,.251)
  let head=stay(1,crown,.174)
  let base=hostBed(r,head,face,heavy?c.visor:singer?c.veil:c.hood)+.013
  const winding=time-Math.max(0,age-14)/60
  const coronet=heavy?r.follow(15,mul(face,turn(.081,winding*.468)),.693,.234):face
  const lock=rot(face,v(0,.213,.042))
  if(heavy){
    const support=hostBed(r,add(head,lock),coronet,c.crown)
    base=Math.max(base,support+.013-lock.y)
  }
  const faceY=mix(head.y,base,ramp(strike-2,strike+4))
  head=hostSink(head,Math.max(base,faceY)+.056*pulse(strike+4,strike+7,strike+12))
  r.pose(0,chest,spine)
  r.pose(1,head,face)

  if(heavy){
    const latch=mul(spine,turn(1.11,0,winding*.673+.42*flinch))
    r.pose(14,rib(0,.137,.338),r.follow(14,latch,.67,.193))
    r.pose(15,add(head,lock),coronet)
  }else if(singer){
    const halo=add(head,rot(face,v(0,.012,.163)))
    const angle=r.follow(18,mul(face,turn(0,0,(time-Math.max(0,age-31)/60)*.163)),.613,.188)
    const plane=rot(angle,v(0,0,1))
    const rim=.023*Math.abs(plane.y)+.441*Math.hypot(plane.x,plane.z)
    const level=hostTile(r,halo.x,halo.z,.41,.41)+rim+.011
    r.pose(18,hostSink(halo,Math.max(halo.y,level)),angle)
    for(let j=0;j<6;j++){
      const a=j*Math.PI/3
      const knot=rib(.167*Math.sin(a),-.443,-.137*Math.cos(a))
      const trail=ramp(19+j*2,53+j*2)
      const reach=(j-2.5)*.352+heading*.662
      const bank=-a+trail*Math.atan2(Math.sin(reach+a),Math.cos(reach+a))
      hostSpread(r,8+j,knot,c.stole,bank,.113+1.076*trail,1,trail)
    }
  }else{
    hostDropMask(o,rib(0,-.018,-.338),swing,axis)
    const mouth=add(head,rot(face,v(0,-.064,-.112)))
    const gasp=.089+.674*flinch+.354*curl-.232*settle+.114*bounce
    r.pose(17,mouth,mul(face,turn(-gasp)))
    const anchor=add(hip,rot(axis,v(0,.047,.063)))
    hostSpread(r,18,anchor,c.train,side*curl*.736,.104+1.03*curl,-1,curl)
  }

  // At full extension the folded belt sits above the hip bone. Follow
  // its seat as the back meets the ground, keeping the thigh attached.
  if(!singer){
    const seat=rib(0,heavy?-.553:-.352,0)
    hip=canLerp(hip,seat,(heavy?.943:.672)*ramp(strike-4,strike+9))
  }
  for(const leg of feet){
    const {s,j,boot}=leg
    const socket=add(hip,rot(axis,v(s*legWidth,0,0)))
    const knee=rot(axis,v(s*(.313+1.075*curl),.131+(heavy?-.539:.887)*curl,-1.24+.986*curl))
    const limb=hostFold(r,10+j,12+j,socket,boot.p,knee,
                     heavy?.602:.457,heavy?.581:.441,heavy?.217:.141,
                     (s===side?.469:.921)*settle)
    r.pose(8+j,limb.tip,boot.q)
    const strap=add(hip,rot(axis,v(s*(heavy?.218:.118),heavy?.029:.056,heavy?-.251:-.159)))
    const knot=heavy?strap:canLerp(strap,rib(s*.102,-.338,-.175),ramp(11,38))
    const yaw=heading*(heavy?.393:.786)*curl-s*(heavy?.377:.297)
    const tuck=.111+1.011*ramp(14,strike)+.274*settle
    if(heavy)hostSpread(r,18+j,knot,c.tabard,yaw,tuck,1,curl)
    else{
      // Let the split habit follow the spreading knees. Its two panels
      // meet at the waist, then break at the braid above each shin.
      const bend=ramp(18,44)
      const knee=canLerp(limb.mid,limb.tip,.147)
      const dx=knot.x-knee.x, dz=knot.z-knee.z
      const flat=Math.max(.098,Math.hypot(dx,dz))
      const over=Math.atan2(flat,knot.y-knee.y-.085)
      const bearing=Math.atan2(dx,dz)
      const spread=yaw+.637*bend*Math.atan2(Math.sin(bearing-yaw),Math.cos(bearing-yaw))
      const cover=turn(mix(tuck,over+.049,.712*bend),spread)
      const cloth=r.follow(15+j,cover,.576,.223)
      const lift=hostBed(r,knot,cloth,c.tatters)+.013
      const pinned=hostSink(knot,Math.max(knot.y,lift))
      r.pose(15+j,pinned,cloth)
      const hem=add(pinned,rot(cloth,v(0,-.3455,-.046)))
      const foot=Math.atan2(hem.x-limb.tip.x,hem.z-limb.tip.z)
      const turnOut=Math.atan2(Math.sin(foot-spread),Math.cos(foot-spread))
      const drape=spread+.752*bend*turnOut-.133*s*(1-bend)
      const reach=Math.hypot(hem.x-limb.tip.x,hem.z-limb.tip.z)
      const loose=Math.atan2(reach,hem.y-limb.tip.y-.056)-.213
      hostSpread(r,19+j,hem,c.fringe,drape,mix(.035+1.062*curl,loose,bend),1,0)
    }
  }

  for(const arm of joints){
    const {s,j,bell}=arm, shoulder=add(chest,arm.shoulder)
    const near=side===s
    if(heavy)r.pose(16+j,shoulder,bell)
    else if(singer){
      const knot=add(head,rot(face,v(s*.141,.204,.089)))
      const fold=ramp(28,66)
      hostSpread(r,14+j,knot,c.caul,s*.513+.78*heading*fold,.126+1.133*fold,-1,fold)
    }
    const clasp=heavy?v(s*.746,.912,-.492):singer?v(s*.673,1.348,-.227):rib(s*.186,-.154,-.364)
    const hit=strike+(heavy?(near?-7:-3):(near?2:6))
    const open=ramp(0,9)*(1-ramp(17,hit+2))
    const flight=canLerp(clasp,v(s*(heavy?1.281:singer?1.131:.71),
                              (heavy?1.33:singer?1.992:1.307)+s*side*.306,-.137),open)
    // The bound arm falls heavy. The open hand reaches once in
    // the direction of the loose mask before it turns palm up.
    const free=rot(axis,v(s*(heavy?1.068:singer?1.093:near?.617:.746),0,
                heavy?-1.31:singer?near?1.117:.177:near?(j?-.114:-.376):.828))
    const land=drop(10,hit)
    const splay=ramp(8,hit+1)
    const path=canLerp(flight,free,splay)
    // If a gesture crossed the chest, make room for the wrist to pass
    // its own shoulder on the way out. Otherwise a sharply folded elbow
    // can flip as it follows the outgoing arc.
    const prior=r.last(2+j)
    const close=r.nearby?canRamp(s*(shoulder.x-prior.x),-.64,.117):0
    const sweep=close*open*(heavy?.838:singer?.587:.373)
    const lead=v(path.x,path.y,Math.min(path.z-1.167*open*(1-open),
                            pilBlend(path.z,shoulder.z-.15,close*open)-sweep))
    let palm=stay(2+j,lead,.054+(heavy?.093:.072)*yieldToBlow)
    const initial=heavy?turn(.175,-s*.121):singer?turn(.383,-s*.376,s*.382):
                           mul(spine,turn(2.493,.317*s,-.138*s))
    const out=turn(heavy?.061:singer?1.239:1.384,(heavy?.14:near?-1.044:.74)*s,heavy?s*.128:0)
    const hand=r.follow(2+j,pilTurn(initial,mul(axis,out),ramp(3,hit)),.553,.128+.103*yieldToBlow)
    const centre=rot(hand,v(0,heavy?.138:.045,0))
    const wrist=add(palm,centre)
    const pad=heavy?.199:singer?.086:.078
    const min=Math.max(hostBed(r,palm,hand,heavy?c.fist:singer?c.psalm_l:j?c.writ_r:c.writ_l,
                      singer?-s:1)+(heavy?.015:.009),r.shelf(wrist.x,wrist.z,pad)+pad-centre.y)
    const arrival=mix(flight.y,min,land)+.083*pulse(hit,hit+3,hit+9)
    palm=hostSink(palm,Math.max(min,stay(2+j,hostSink(palm,arrival),.051+.11*yieldToBlow).y))
    const pole=rot(axis,v(s*(heavy?1.076:.875),-.56+.316*curl,1.214))
    const bone=hostFold(r,4+j,6+j,shoulder,add(palm,centre),pole,
                        heavy?.673:singer?.493:.408,heavy?.719:singer?.548:.405,
                        heavy?.237:singer?.096:.185,settle,heavy||singer?0:.146)
    const grip=add(bone.tip,centre,-1)
    r.pose(2+j,grip,hand)
    if(!heavy&&!singer){
      if(j)hostCenser(r,grip,hand,-100,time,0,0,o)
      else hostSpread(r,26,add(bone.mid,v(-.117,.021,.024)),c.maniple,
                      heading*.55+1.13,.33+1.17*curl,1,settle)
    }
    if(singer)hostSpread(r,16+j,bone.mid,c.pennant,s*.391-.318*heading,.221+.991*settle,-1,settle)
  }
}

// The hound loses its front support first. Its pelvis keeps travelling
// for a few beats before rolling onto the same side as the ribcage.
function hostTumble(o:HostStroke){
  const {r,age,ramp,pulse,drop,side,heading,stay,speed}=o
  const v=canV,add=canAdd,rot=canRot,turn=canEuler,mul=canMul
  const c=hostContact
  const recoil=pulse(0,7,18)
  const roll=ramp(5,29)
  const settle=ramp(23,43)
  const bounce=pulse(24,28,33)
  const rise=.024*recoil-.486*drop(8,24)-.096*pulse(3,8,15)
  const headingQ=mul(r.bank(roll),turn(0,heading*.29*roll))
  const q=mul(headingQ,turn(.281*recoil-.216*pulse(9,18,30),0,-side*(1.567*roll+.137*bounce)))
  const spine=r.follow(0,q,.757,.178)
  const rear=r.follow(3,mul(spine,turn(.316*pulse(5,15,28),-.19*side*roll,
                  side*.402*pulse(6,16,32))),.509,.161)
  let ribs=stay(0,v(.137*side*roll,.713+rise,-.011+.055*recoil),age<5?.061:.096)
  // A hound lands on its upper leg before the rib or pelvis meets
  // stone. Measure both sockets in the rolled frame so the near
  // shoulder and thigh can bear the weight of the torso.
  const shoulder=.133, thigh=.144
  const settleOn=(id:number,p:Vec3,y:number)=>{
    // Allow a sliding shoulder to roll off a step over several ticks.
    const low=age>24&&r.nearby&&!r.flat?r.last(id).y-.041:y
    return hostSink(p,Math.max(low,y))
  }
  const brace=(p:Vec3,q:Quat,x:number,y:number,z:number,radius:number)=>{
    let h=-100
    for(const s of [-1,1]){
      const site=rot(q,v(x*s,y,z))
      h=Math.max(h,r.shelf(p.x+site.x,p.z+site.z,radius)+radius-site.y)
    }
    return h
  }
  const bed=Math.max(hostBed(r,ribs,spine,c.ribs)+.013,
                     brace(ribs,spine,.142,.047,-.278,shoulder))
  ribs=settleOn(0,ribs,Math.max(bed,pilBlend(ribs.y,bed,settle))+.052*bounce)
  const knot=(x:number,y:number,z:number)=>add(ribs,rot(spine,v(x,y,z)))
  let hips=stay(3,knot(0,.011,.368),.092)
  const basin=Math.max(hostBed(r,hips,rear,c.pelvis)+.011,
                       brace(hips,rear,.133,.018,0,thigh))
  hips=settleOn(3,hips,Math.max(basin,pilBlend(hips.y,basin,ramp(22,32)))+.066*pulse(31,35,39))
  r.pose(0,ribs,spine)
  r.pose(3,hips,rear)
  const pitched=.216*recoil-.219*roll+.188*pulse(18,23,33)
  const face=r.follow(1,mul(spine,turn(pitched,.138*side*roll,side*.114*roll)),.654,.212)
  let head=stay(1,knot(0,.082,-.531),.157)
  const jaw=mul(face,turn(-.239-.351*recoil+.141*settle))
  const offset=rot(face,v(0,-.05,-.089))
  const nose=hostBed(r,head,face,c.snout)+.013
  const chin=hostBed(r,add(head,offset),jaw,c.jaw)+.007-offset.y
  const level=Math.max(nose,chin)
  head=settleOn(1,head,Math.max(level,pilBlend(head.y,level,ramp(19,26)))+.049*pulse(26,30,35))
  r.pose(1,head,face)
  r.pose(2,add(head,offset),jaw)
  const chain=pilTurn(spine,face,.573)
  const collar=canLerp(knot(0,.061,-.271),head,.55)
  r.pose(22,hostSink(collar,Math.max(collar.y,hostBed(r,collar,chain,c.collar)+.012)),chain)

  for(let k=0;k<4;k++){
    const s=k%2?1:-1, front=k<2, near=s===side
    const id=12+k, z=front?-1:1
    const old=r.last(id)
    const letGo=front?(near?13:18):(near?17:21)
    const loose=ramp(letGo-3,letGo+13)
    const flail=pulse(letGo-1,letGo+4,letGo+15)
    const site=front?knot(s*.142,.047,-.278):add(hips,rot(rear,v(s*.133,.018,0)))
    // Once the socket has settled, the limb keeps the tread it found.
    // Reaching again for the same point on the edge of two steps
    // can alternate between them after the body has come to rest.
    if(settle===1&&speed<.001&&r.nearby&&canLength(add(site,r.last(4+k),-1))<.00025)continue
    const reach=rot(headingQ,v(-side*(near?.546:.671),0,z*(near?.618:.265)))
    // The diagonal pair below the chest braces while the other pair
    // recovers. The last forepaw rolls away as the collar hits stone.
    const beat=Math.max(0,age-2)
    const transfer=(front?1:-1)*s*side===(Math.floor(beat/4)%2?1:-1)
    const moving=age<17&&speed>.34
    const bearing=age<letGo&&(!transfer||!moving)
    const held=r.nearby&&bearing&&Math.hypot(old.x-site.x,old.z-site.z)<.432
    const ahead=moving?.231:.018
    const paw=v(s*(front?.166:.229)+ahead*Math.sin(heading),0,z*.372+ahead*Math.cos(heading))
    const goalFoot=canLerp(paw,reach,loose)
    const rate=age<12?.217:.094
    const p=held?old:r.nearby?canLerp(old,goalFoot,Math.min(1,rate/Math.max(.001,
                    Math.hypot(old.x-goalFoot.x,old.z-goalFoot.z)))):goalFoot
    const fold=turn(z*.389*loose,-s*.174+side*.619*loose,-side*1.371*loose)
    const foot=held?r.angle(id):r.follow(id,mul(headingQ,fold),.571,.231)
    const ground=hostBed(r,p,foot,c.pad)+.008
    const aheadOfTurn=transfer&&moving?.072*Math.sin(Math.PI*((beat%4)+1)/4):0
    const slip=r.nearby&&age<20&&Math.hypot(p.x-old.x,p.z-old.z)>.003
    const lift=held?0:Math.max(slip?.026:0,aheadOfTurn,(near?.092:.178)*flail)
    const ankle=hostSink(p,Math.max(ground,old.y-.079,Math.min(old.y+.073,ground+lift)))
    const knee=front?.155:.229
    let axis=canUnit(canLerp(v(0,front?.979:.791,front?.199:.613),
                   rot(headingQ,v(side*.868,.127,front?.312:.483)),loose))
    // A long recovery step turns the pastern only far enough to avoid
    // pulling the toes away from their contact point.
    const desired=r.follow(18+k,canDown(pilMul(axis,-1)),.767,.234)
    axis=rot(desired,v(0,1,0))
    const path=add(site,ankle,-1)
    const approach=canUnit(path), d=Math.max(.001,canLength(path))
    const dot=canDot(axis,approach)
    const cosLimit=Math.min(1,(d*d+knee*knee-.693*.693)/(2*d*knee))
    if(dot<cosLimit){
      const basis=add(axis,approach,-dot)
      const offset=canUnit(canDot(basis,basis)>.0000001?basis:
                         canCross(approach,Math.abs(approach.y)<.9?v(0,1,0):v(1,0,0)))
      axis=add(pilMul(approach,cosLimit),offset,Math.sqrt(Math.max(0,1-cosLimit*cosLimit)))
    }
    const joint=add(ankle,axis,knee)
    const level=r.shelf(joint.x,joint.z,.068)+.054
    const min=Math.min(.891,(level-ankle.y)/knee)
    if(axis.y<min){
      const heading=Math.atan2(axis.x,axis.z), k=Math.sqrt(1-min*min)
      axis=v(k*Math.sin(heading),min,k*Math.cos(heading))
    }
    let goal=add(ankle,axis,knee)
    // Keep room for the hock under a rolling shoulder. If the paw is
    // flailing in free air, shorten that arc before it catches the leg.
    const delta=add(goal,site,-1)
    const foldRoom=.227-.046*settle
    const below=Math.sqrt(Math.max(0,foldRoom*foldRoom-delta.x*delta.x-delta.z*delta.z))
    if(below>0&&Math.abs(delta.y)<below){
      goal=hostSink(goal,Math.max(ground+knee*axis.y,site.y-below))
    }
    if(!r.flat){
      // A stretched paw can end up one tread higher than its requested
      // target. Shorten its reach on that stone before solving the leg.
      const ray=add(goal,site,-1)
      if(canDot(ray,ray)>.695*.695){
        goal=add(site,canUnit(ray),.695)
        const tip=add(goal,axis,-knee)
        const y=hostBed(r,tip,foot,c.pad)+.007
        if(y>tip.y)goal=hostSink(goal,goal.y+y-tip.y)
      }
    }
    const pole=rot(headingQ,v(.488*s,loose-.13,z*(-1.217+.189*loose)))
    const upper=hostFold(r,4+k,8+k,site,goal,pole,.354,.343,front?.107:.115,
                         (near?.921:.451)*settle,front?shoulder:thigh)
    const pad=add(upper.tip,axis,-knee)
    hostBend(r,18+k,upper.tip,pad)
    r.pose(id,pad,foot)
  }
  const root=add(hips,rot(rear,v(0,.059,.139)))
  const low=hostTile(r,root.x,root.z,.113,.332)
  const lie=Math.atan2(root.y-low-.052,.315)
  let tail=r.follow(16,turn(lie*roll-.319*recoil,side*(.291+.511*roll)),.512,.178)
  let tip=add(root,rot(tail,v(0,.031,.313)))
  if(!r.flat){
    // The second link cannot pitch its own root out of a stair.
    // Leave room under the joint before solving the last arc.
    for(let j=0;j<2;j++){
      const gap=hostTile(r,tip.x,tip.z,.061,.061)+.046-tip.y
      if(gap<=0)break
      tail=mul(tail,turn(-Math.min(.324,4.14*gap)))
      tip=add(root,rot(tail,v(0,.031,.313)))
    }
  }
  r.pose(16,root,tail)
  const sink=Math.atan2(tip.y-hostTile(r,tip.x,tip.z,.353,.338)-.071,.34)
  const lash=side*(.334+1.054*roll-.693*pulse(12,21,35)+.357*pulse(35,42,58))
  let flick=r.follow(17,turn(sink*.882,lash),.461,.212)
  if(!r.flat){
    const clearance=hostBed(r,tip,flick,c.switch)+.005-tip.y
    if(clearance>0)flick=mul(flick,turn(-Math.min(.337,4.35*clearance)))
  }
  r.pose(17,tip,flick)
}

function host(w:World,i:number,kind:string,p:Vec3,yaw:number,time:number,phase:number,
              speed:number,action:string,t:number,flash:number):void {
  // A motionless figure beyond the next stretch of road has only a
  // fraction of a pixel of breathing motion each tick. Stagger those
  // poses, always updating movement, gestures and close figures.
  if(w.tick>9 && speed<.001 && !flash && (action==="idle"||action==="fade"&&t>=.82)){
    const key="e"+i+"_"
    if(p.x===w.value(key+"x") && p.z===w.value(key+"z") && yaw===w.value(key+"yaw")){
      if(action==="fade" && w.value(key+"age")>72)return
      const d=Math.hypot(w.value("x")-p.x,w.value("z")-p.z)
      if(d>28 && (Math.round(time*60)+i)%(d>54?4:2))return
    }
  }
  const votary=kind==="votary"
  // A blow in the wind-up can stop the attack clock for a frame.
  // Hold the hand, chain and lantern together during those frames.
  if(votary&&action==="sweep"&&w.value("hush")>0&&
     w.value("e"+i+"_age")===Math.round(t*moves[0].length))return
  const r=hostRig(w,i,p,yaw,action==="fade",votary), pose=r.pose
  if(action==="fade"){
    hostFall(w,r,i,kind,yaw,time,speed,t)
    return
  }
  const v=canV,add=canAdd,rot=canRot,turn=canEuler,mul=canMul
  const sin=Math.sin,cos=Math.cos,pi=Math.PI,clock=time+1.379*i
  const ramp=(a:number,b:number)=>canRamp(t,a,b)
  const hold=(a:number,b:number,c:number,d:number)=>ramp(a,b)*(1-ramp(c,d))
  const hurt=votary?(action==="hurt"?hold(0,.243,.318,.743):.243*flash):
             action==="hurt"?hold(0,.331,.369,1):.144*flash
  if(kind==="hound"){
    hostHound(r,clock,phase,speed,action,t,hurt,i%2?1:-1)
    return
  }

  const heavy=kind==="beadle",singer=kind==="singer"
  const run=action==="run"?canRamp(speed,.096,.76):0
  const cut=votary&&action==="sweep"?t*moves[0].length-moves[0].impact:-100
  const flinch=votary?hurt*(w.value("combo")===1?1:-1):0
  const wind=action==="sweep"?hold(.006,.251,.299,heavy?.565:.532):0
  const sweep=action==="sweep"?hold(.315,heavy?.52:.497,.705,.994):0
  const cross=votary?canRamp(cut,-14,11):
              action==="sweep"?ramp(heavy?.394:.377,heavy?.737:.69):0
  const lift=action==="slam"?hold(.016,.403,.468,.636):0
  const smash=action==="slam"?hold(.462,.637,.739,.993):0
  const rain=action==="rain"?hold(.009,.584,.711,.973):0
  const release=action==="rain"?hold(.563,.673,.726,.891):0
  const beat=sin(clock*(heavy?1.536:2.13)),sway=sin(clock*1.331)
  const crosswalk=canRamp(Math.abs(r.strafe),.371,.894)*run
  const step=run*pilBlend(sin(phase),sin(phase*3),crosswalk)
  const weight=run*pilBlend(cos(phase),cos(phase*3),crosswalk)
  const irregular=(!r.flat && smash>0)?
                      canRamp(hostTile(r,0,0,.597,.918),.016,.138):0
  const crouch=(heavy?.074:.052)*run*(.46+.54*cos(2*phase-.51))+
                .099*wind+(heavy?.472:.071)*smash+(heavy?.143:.109)*sweep
  let hip=v(-(heavy?.081:.051)*weight+.052*hurt-.041*wind+.054*sweep,
              (heavy?1.165:.883)+.009*beat-crouch+
              irregular*(.294*smash),
              .007+.077*wind+.037*hurt-.105*smash)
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
      const offset=(heavy?.281:.134)+.066*wind+.156*smash+.113*crosswalk
      const x=s*Math.max(heavy?.155:.084,offset-s*stride*r.strafe)
      const z=stride*r.ahead+s*(.036*(1-run)+.152*wind-.203*sweep+.101*smash+
                         (heavy?.133:.092)*r.strafe*run)
      const yaw=-s*(.112+.113*wind+.117*smash)-.416*run*r.strafe
      const pitch=pilBlend(forward.pitch,.191*lateral.pitch,crosswalk)*run
      const raise=(heavy?.221:.131)*lift
      // The trailing foot resists until the reach has passed its
      // midpoint. Transfer to the advancing foot before contact.
      const plant=run===0||(crosswalk<.5?forward:lateral).stance
      const lead=action==="sweep"?(t<(heavy?.532:.504)?0:1):
                 action==="slam"?(t<.593?1:0):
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
              .214*lift-.594*smash+.116*rain+(votary?.528:.338)*hurt
  const twist=.083*sway+.179*step-.782*wind+1.21*sweep*(2*cross-1)+(votary?.418*flinch:.188*hurt)
  const roll=.033*sway+.061*weight-(votary?.328*flinch:.18*hurt)+.121*wind-.174*sweep
  const spine=r.follow(0,turn(pitch,twist,roll),sweep+smash>.05?.878:.521,.157+.121*sweep)
  // Rotate about the waist to keep the throat, collar, harness and
  // tassets joined when a deep gesture tips the whole torso forward.
  const trunk=singer?v(.084*sway,1.782+.088*beat+.187*rain,
                        .039-.156*run+.063*hurt):
        add(hip,add(rot(spine,v(0,heavy?.469:.297,0)),
              v(.031*sway-.072*wind+.061*sweep*(1-2*cross),
                (heavy?.077:.053)+.067*lift+.031*hurt,
                .016-.039*run-.048*sweep-.079*smash+.029*hurt)))
  const chest=r.trail(0,trunk,.503+.357*smash+.271*sweep,heavy?.087:.068)
  const rib=(x:number,y:number,z:number)=>add(chest,rot(spine,v(x,y,z)))
  const head=heavy?rib(0,.462,-.119):singer?rib(0,.545,-.047):rib(0,.421,-.106)
  const cant=(singer?-.175:heavy?-.054:.126)+.165*rain+.329*release+.192*wind-
              (votary?.12:.373)*hurt+.036*beat+.153*smash
  const face=r.follow(1,mul(spine,turn(cant,-.737*twist+.086*sway+.463*flinch,
                 .086*beat+(votary?-.136*flinch:.246*hurt)+.109*sweep)),.538,.214)
  pose(0,chest,spine)
  pose(1,head,face)

  const relic=rib(0,-.014+.009*beat,-.338)
  if(heavy){
    pose(14,rib(0,.137,.338),r.follow(14,mul(spine,turn(1.11,0,clock*.673+wind*.745+lift*.974)),.71,.211))
    pose(15,add(head,rot(face,v(0,.213,.042))),
         r.follow(15,mul(face,turn(.081,clock*.468-.976*wind-1.36*lift)),.72,.218))
  }else if(singer){
    for(let k=0;k<6;k++){
      const angle=k*pi/3, wave=.081*sin(clock*1.693+.818*k)
      const knot=rib(.167*sin(angle),-.443,-.137*cos(angle))
      hostHang(r,8+k,knot,1.158,.183,.182,.091+wave-.164*run*cos(angle)+.269*rain,
                -angle+.073*sway,.076*beat,false)
    }
    pose(18,add(head,rot(face,v(0,.012,.163))),
         r.follow(18,mul(face,turn(0,0,.163*clock+1.027*rain)),.53,.168))
  }else{
    pose(14,relic,mul(spine,turn(.026*beat,0,.071*sway)))
    const open=.062+.471*wind+.362*sweep+.047*beat+.065*run+.527*hurt
    pose(17,add(head,rot(face,v(0,-.064,-.112))),mul(face,turn(-open)))
    const trail=.047+.12*run+.108*weight*weight+.136*sweep+.029*sway
    hostHang(r,18,add(hip,v(0,.057,.032)),.759,.034,.411,trail,.163*twist,.048*step,true,hostContact.train)
  }

  for(const leg of feet){
    const {s,side,boot,socket}=leg
    const origin=add(socket,v(0,hip.y,0))
    const knee=v(s*.226+.383*run*r.strafe,.15,-1.28)
    const chain=hostChain(r,10+side,12+side,origin,boot.foot,knee,
                          heavy?.602:.457,heavy?.581:.441)
    pose(8+side,boot.foot,boot.q)
    const knot=add(hip,v(s*(heavy?.217:.118),heavy?.019:.049,heavy?-.259:-.187))
    const wave=sin(clock*2.53+side*2.3)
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
      const fold=.078*wave+.133*run+.071*s*step+.168*bow
      hostHang(r,19+side,hem,.457,.037,.164,fold,turnHem+.048*wave,rollHem*.53,false,hostContact.fringe)
    }
  }
  for(let side=0;side<2;side++){
    const s=side?1:-1, wave=sin(clock*2.816+side*2.2)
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
    if(votary&&side===1){
      // Gather the weight a little higher on the uphill side.
      const rise=r.flat?0:Math.max(0,r.shelf(.658,-.424,.246))
      palm=v(.487+.037*wave,1.231+.029*beat-.033*run+rise,-.437+.134*step)
      const arc=1.641-2.863*canRamp(cut,-15,8)
      aim(v(.848,1.737,.292),wind)
      aim(v(1.11*sin(arc),1.239-.132*cross,-1.11*cos(arc)-.185),sweep)
      // Let the hand clear the front of the mask on the return.
      palm=v(palm.x,palm.y,palm.z-1.171*sweep*(1-sweep))
    }else if(votary){
      aim(v(-.384,1.174,-.489),wind)
      aim(v(-.619,.954,.226),sweep)
    }else if(heavy&&side===1){
      const arc=1.504-3.008*cross,reach=1.794
      aim(v(reach*.784,1.93,.463),wind)
      aim(v(reach*sin(arc),1.134,-reach*cos(arc)-.156),sweep)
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
    const recoil=votary&&side&&hurt?1.291+Math.max(0,r.shelf(.797,-.291,.314)):1.049
    aim(v(s*(heavy?1.136:.778),heavy?1.37:singer?1.45:recoil,singer?-.048:-.212),hurt)
    palm=v(palm.x,palm.y,palm.z-.587*hurt*(1-hurt))
    const force=Math.max(smash,sweep,release)
    palm=r.trail(2+side,palm,.543+.409*force,(heavy?.186:.119)+.137*force)
    if(!r.flat && smash>.436){
      const plane=hostTile(r,palm.x,palm.z,heavy?.239:.26,.258)
      palm=v(palm.x,Math.max(palm.y,plane+(heavy?.244:.113)),palm.z)
    }
    const pitch=heavy?.184+.217*wave+1.594*lift+.42*sweep:
                singer?.384+.236*wave+2.331*rain-.377*release:
                side?.826+.096*wave+.568*wind+.415*sweep:2.339+.064*wave-.976*wind-1.087*sweep
    const flat=1-(1-smash)**2
    const clasp=votary&&side===0?(1-hurt)*(1-Math.max(wind,sweep)):0
    const reach=turn(pitch*(1-flat)+(heavy?0:pi*.5)*flat,
                     -s*(heavy?.131:singer?.361:.719),s*(singer?.47+.354*rain:.095)*(1-flat))
    const grasp=clasp?pilTurn(reach,mul(spine,turn(2.437+.014*wave,.31*s,-.139*s)),clasp):reach
    const hand=r.follow(2+side,grasp,.719,.321)
    const socket=rot(hand,v(0,heavy?.138:.045,0))
    const pole=v(s*(heavy?1.15:.92),singer?.079:-.483,1.177)
    const arm=hostChain(r,4+side,6+side,shoulder,add(palm,socket),pole,
                        heavy?.673:singer?.493:.408,heavy?.719:singer?.548:.405)
    const grip=add(arm.tip,socket,-1)
    pose(2+side,grip,hand)
    if(votary){
      if(side)hostCenser(r,grip,hand,cut,clock,step,hurt)
      else{
        const knot=add(arm.mid,v(-.116,.018,.024))
        hostHang(r,26,knot,.553,.081,.132,.108+.157*run+.376*wind+.147*sweep,
                 -.301-.317*step,.031*wave-.181-.29*sweep,false)
      }
    }else if(singer){
      hostHang(r,16+side,arm.mid,.759,.093,.132,.193+.143*wave+.237*rain,
               s*.394,s*.193,true)
    }
  }
}
