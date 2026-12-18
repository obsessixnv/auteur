// Cutter is a wreck diver. The foot clock follows metres travelled.
// Socket positions in the returned pose are from the current tick.
type CutActor={
  p:Place, yaw:number, clock:number, step:number, vx:number, vz:number,
  act:string, age:number, span:number, impact:number, aim:Place, contact?:Place, tether?:number,
  arrival?:number, look?:Place
  work?:{p:Place,weight:number,load:number,bow:number}
}
type CutPose={grip:Vec3,tip:Vec3,nozzle:Vec3,eyes:Vec3}

const cutPi=3.141592653589793
const cutAcross:Vec3={x:1,y:0,z:0}
const cutUp:Vec3={x:0,y:1,z:0}
const cutAft:Vec3={x:0,y:0,z:1}
function cutV(x:number,y:number,z:number):Vec3 { return {x,y,z} }
function cutAdd(a:Vec3,b:Vec3,k=1) { return cutV(a.x+b.x*k,a.y+b.y*k,a.z+b.z*k) }
function cutSub(a:Vec3,b:Vec3) { return cutV(a.x-b.x,a.y-b.y,a.z-b.z) }
function cutTimes(a:Vec3,k:number) { return cutV(a.x*k,a.y*k,a.z*k) }
function cutDot(a:Vec3,b:Vec3) { return a.x*b.x+a.y*b.y+a.z*b.z }
function cutCross(a:Vec3,b:Vec3) { return cutV(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x) }
function cutNorm(a:Vec3) { return Math.sqrt(cutDot(a,a)) }
function cutUnit(a:Vec3,fallback:Vec3=cutUp) {
  const d=cutNorm(a)
  return d<.000001 ? fallback : cutTimes(a,1/d)
}
function cutPerp(a:Vec3,n:Vec3) { return cutAdd(a,n,-cutDot(a,n)) }
function cutClip(x:number,lo=0,hi=1) { return Math.max(lo,Math.min(x,hi)) }
function cutEase(x:number,lo=0,hi=1) {
  const t=cutClip((x-lo)/(hi-lo))
  return t*t*(3-2*t)
}
function cutMix(x:number,y:number,t:number) { return x+(y-x)*t }
function cutBetween(a:Vec3,b:Vec3,t:number):Vec3 {
  return cutV(cutMix(a.x,b.x,t),cutMix(a.y,b.y,t),cutMix(a.z,b.z,t))
}

function cutQ(x:number,y:number,z:number,w:number):Quat { return {x,y,z,w} }
function cutProduct(a:Quat,b:Quat) {
  return cutQ(a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y,
              a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x,
              a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w,
              a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z)
}
function cutSpin(q:Quat,p:Vec3) {
  const u=2*(q.y*p.z-q.z*p.y), v=2*(q.z*p.x-q.x*p.z), r=2*(q.x*p.y-q.y*p.x)
  return cutV(p.x+q.w*u+q.y*r-q.z*v,p.y+q.w*v+q.z*u-q.x*r,p.z+q.w*r+q.x*v-q.y*u)
}
function cutPlace(p:Vec3,q:Quat,x:number,y:number,z:number) {
  return cutAdd(p,cutSpin(q,cutV(x,y,z)))
}
function cutNormal(q:Quat) {
  const k=1/Math.sqrt(cutDot(q,q)+q.w*q.w)
  return cutQ(q.x*k,q.y*k,q.z*k,q.w*k)
}
function cutAngle(pitch=0,yaw=0,bank=0) {
  const a=Math.sin(.5*pitch),b=Math.cos(.5*pitch)
  const c=Math.sin(.5*yaw),d=Math.cos(.5*yaw)
  const e=Math.sin(.5*bank),f=Math.cos(.5*bank)
  return cutQ(d*a*f+c*b*e,c*b*f-d*a*e,d*b*e-c*a*f,d*b*f+c*a*e)
}
function cutTurn(a:Quat,b:Quat,t:number) {
  if(t<=0)return a
  if(t>=1)return b
  const w=cutDot(a,b)+a.w*b.w<0 ? -t : t, u=1-t
  return cutNormal(cutQ(a.x*u+b.x*w,a.y*u+b.y*w,a.z*u+b.z*w,a.w*u+b.w*w))
}
function cutLimit(a:Quat,b:Quat,cap:number) {
  const d=Math.abs(cutDot(a,b)+a.w*b.w)
  if(d>=Math.cos(.5*cap))return b
  const t=Math.sin(.5*cap)
  return cutTurn(a,b,t/(t+Math.sin(Math.acos(d)-.5*cap)))
}

// The mesh's local Y points up each limb. Resolve the transverse axis
// separately, so a change of heading cannot turn the hand inside out.
function cutFrame(y:Vec3,guide:Vec3,prior?:Quat) {
  let x=cutPerp(guide,y)
  const prev=prior?cutPerp(cutSpin(prior,cutAcross),y):x
  if(cutDot(x,x)<.001)x=prev
  if(cutDot(x,x)<.001)x=cutPerp(Math.abs(y.z)<.87?cutAft:cutAcross,y)
  x=cutUnit(x)
  if(prior && cutDot(prev,prev)>.026){
    const from=cutUnit(prev)
    const dot=cutDot(from,x)
    if(dot<.917){
      const cross=cutCross(y,from)
      const direction=cutDot(cross,x)<0?-1:1
      x=cutUnit(cutAdd(from,cross,.428*direction))
    }
  }
  const z=cutCross(x,y)
  const tr=x.x+y.y+z.z
  if(tr>0)return cutNormal(cutQ(y.z-z.y,z.x-x.z,x.y-y.x,tr+1))
  if(x.x>y.y && x.x>z.z)return cutNormal(cutQ(1+x.x-y.y-z.z,y.x+x.y,z.x+x.z,y.z-z.y))
  if(y.y>z.z)return cutNormal(cutQ(y.x+x.y,1+y.y-x.x-z.z,z.y+y.z,z.x-x.z))
  return cutNormal(cutQ(z.x+x.z,z.y+y.z,1+z.z-x.x-y.y,x.y-y.x))
}

// Given a wrist or ankle mark, fit two bones of fixed length to it.
// The hinge may rotate around their shared axis, but cannot reverse
// through the limb when the pole crosses that axis.
function cutChain(start:Vec3,goal:Vec3,pole:Vec3,upper:number,lower:number,last?:Quat) {
  const line=cutSub(goal,start), length=cutNorm(line)
  const reach=cutUnit(line,cutV(0,-1,0))
  const span=cutClip(length,Math.abs(upper-lower)+.014,upper+lower-.002)
  const d=(upper*upper-lower*lower+span*span)/(span*2)
  const rise=Math.sqrt(Math.max(0,upper*upper-d*d))
  const side=cutPerp(pole,reach)
  const earlier=last?cutPerp(cutSpin(last,cutV(0,-1,0)),reach):side
  const alt=cutPerp(Math.abs(reach.z)<.82?cutAft:cutUp,reach)
  let axis=cutUnit(side,cutUnit(earlier,cutUnit(alt)))
  if(last && cutDot(earlier,earlier)>.003 && rise>.043){
    const from=cutUnit(earlier)
    if(cutDot(axis,from)<.88){
      const across=cutCross(reach,from)
      axis=cutUnit(cutAdd(from,across,cutDot(across,axis)<0?-.534:.534))
    }
  }
  const pivot=cutAdd(cutAdd(start,reach,d),axis,rise)
  return {pivot,end:cutAdd(start,reach,span)}
}

const cutActions=["idle","move","dodge","slash","backhand","cleave","cast","haul","fly",
                  "heal","stagger","fall","kneel","rise","inspect"]
// A pump stop includes the return to standing. At the floodgate
// the diver stays down. A rise begins in the weight-bearing pose.
function cutBow(a:CutActor) {
  const phase=a.age/Math.max(1,a.span)
  if(a.act==="rise")return cutClip(1-phase)
  if(a.act!=="kneel")return 0
  if(a.work)return a.work.bow
  if(a.span>100)return cutClip(phase*2.7)
  return cutClip(Math.min(phase,1-phase)*2.34)
}

function cutState(w:World,a:CutActor,ground:FloorAt) {
  const p=a.p, yaw=a.yaw, act=a.act
  let root=cutAngle(0,yaw),grade=1
  const posture=a.age/Math.max(1,a.span)
  const settle=act==="fall"?cutEase(a.age,12,52):
               act==="kneel"?cutEase(cutBow(a),.29,.87):
               act==="rise"?1-cutEase(posture,.16,.74):0
  if(settle>0){
    // When the knee or the shoulder takes weight the contact plane
    // includes more than the boots. Fit a small patch of deck under it.
    function sample(x:number,z:number){
      const q=cutPlace(p,root,x,0,z)
      const y=ground(q.x,q.z)-p.y
      return Number.isFinite(y)?cutClip(y,-.17,.17):0
    }
    const dx=(sample(.43,0)-sample(-.43,0))/.86
    const dz=(sample(0,.43)-sample(0,-.43))/.86
    const pitch=-Math.atan2(dz,1)
    const bank=Math.atan2(dx*Math.cos(pitch),1)
    const plane=cutAngle(pitch*settle,0,bank*settle)
    const normal=cutSpin(plane,cutUp)
    grade=normal.y-dx*normal.x-dz*normal.z
    root=cutProduct(root,plane)
  }
  const back=cutQ(-root.x,-root.y,-root.z,root.w)
  const world=(v:Vec3)=>cutAdd(p,cutSpin(root,v))
  const local=(v:Vec3)=>cutSpin(back,cutSub(v,p))
  const lastClock=w.value("cut_clock")
  const old=cutV(w.value("cut_x"),w.value("cut_y"),w.value("cut_z"))
  const moved=cutNorm(cutSub(p,old))
  const entering=act==="rise" && w.value("cut_action")!==cutActions.indexOf("rise")
  const previous=!entering && w.value("cut_live")===1 && moved<1.46 &&
    a.clock>=lastClock && a.clock-lastClock<=5
  const action=cutActions.indexOf(act)
  const same=previous && w.value("cut_action")===action && w.value("cut_age")===a.age
  const angular=yaw-w.value("cut_yaw")
  const spin=previous?Math.atan2(Math.sin(angular),Math.cos(angular)):0
  const held=same && moved<.00001 && Math.abs(spin)<.00001 &&
    (a.clock===lastClock || (action>1 && act!=="inspect" && act!=="kneel" && act!=="rise"))
  const travel=previous?cutTimes(local(old),-60):cutV(a.vx,0,a.vz)
  const height=(x:number,z:number)=>{
    if(act==="fly")return 0
    const q=cutPlace(p,root,x,0,z)
    const y=ground(q.x,q.z)-q.y
    return Number.isFinite(y)&&Math.abs(y)<1.07 ? y/grade : 0
  }
  const here=(id:number)=>local(w.body(id)!.position)
  const prior=(id:number)=>previous?cutProduct(back,w.body(id)!.rotation):undefined
  const put=(id:number,v:Vec3,q:Quat)=>{
    const body=w.body(id)!
    const at=world(v), rot=cutProduct(root,q)
    body.place(at.x,at.y,at.z)
    body.turn(rot.x,rot.y,rot.z,rot.w)
  }
  const follow=(id:number,q:Quat,amount:number,cap:number)=>{
    const before=prior(id)
    return before?cutLimit(before,cutTurn(before,q,amount),cap):q
  }
  return {w,a,world,local,previous,spin,held,action,height,here,prior,put,follow,back,root,travel}
}
type CutRig=ReturnType<typeof cutState>

function cutRead(w:World):CutPose {
  const blade=w.body(123)!, launcher=w.body(111)!
  return {
    grip:blade.position,
    tip:cutPlace(blade.position,blade.rotation,0,0,-1.428),
    nozzle:cutPlace(launcher.position,launcher.rotation,-.093,-.428,-.023),
    eyes:w.body(162)!.position
  }
}

// Position along the honed belly of the ship-breaker. Small forged
// nicks in that edge are below the width of the contact patch.
function cutBelly(distance:number) {
  if(distance<.532)return -.055
  if(distance<.762)return cutMix(-.059,-.067,(distance-.532)/.23)
  if(distance<1.138)return cutMix(-.067,-.098,(distance-.762)/.376)
  if(distance<1.248)return cutMix(-.098,-.088,(distance-1.138)/.11)
  if(distance<1.353)return cutMix(-.088,-.058,(distance-1.248)/.105)
  return cutMix(-.058,-.008,(distance-1.353)/.075)
}

function cutMark(r:CutRig,heavy:boolean,reverse:boolean,gap:number) {
  const spot=r.a.contact
  const strength=cutEase(1-Math.abs(gap)/(heavy?8:6))
  if(!spot || strength===0)return
  const target=r.local(spot)
  const distance=Math.hypot(target.x,target.z)
  const yaw=Math.atan2(-target.x,-target.z)
  if(distance<.17 || distance>(heavy?2.68:reverse?2.44:2.3) ||
     Math.abs(yaw)>1.24 || target.y<.151 || target.y>2.42)return
  // A cut at the tip follows the full lunge. At elbow distance keep
  // the body back and carry an earlier section of the edge across.
  const inside=1-cutEase(distance,.471,1.841)
  const reference=heavy?cutV(.006,1.226,-1.251):
                  reverse?cutV(0,1.146,-.972):cutV(0,1.19,-.832)
  const roll=heavy?1.57:reverse?2.978:.282
  const pitch=heavy?-.234:reverse?.011:-.021
  let station:number,edge:Quat
  if(heavy){
    const sweep=Math.max(.124,distance*.53-.136*inside)
    const drop=cutClip(.294+.267*inside-.44*(target.y-.89),.154,.823)
    station=cutClip(Math.hypot(sweep,drop),.331,1.396)
    edge=cutAngle(-Math.atan2(drop,sweep),yaw+.082*inside,roll)
  }else{
    station=cutClip(.112+distance*(.443+.217*cutEase(distance,.8,2.1)),.274,1.399)
    const bias=reverse?-.058-.552*inside:.132+.749*inside
    const elevation=pitch+(reverse?.119:-.071)*inside+.257*(target.y-1.16)
    edge=cutAngle(elevation,yaw+bias,roll)
  }
  const q=cutAngle(pitch,0,roll)
  return {strength,inside,reference,edge,station,target,base:cutQ(-q.x,-q.y,-q.z,q.w)}
}

const cutWrist:Vec3={x:.064,y:0,z:.042}
function cutFittedMark(r:CutRig,shoulder:Vec3,mark:NonNullable<ReturnType<typeof cutMark>>) {
  const {target}=mark
  let {station,edge}=mark
  const toShoulder=cutSub(shoulder,target)
  const reach=cutNorm(toShoulder)
  const direction=cutSpin(edge,cutV(0,0,-1))
  if(direction.y<-.31){
    const end=cutAdd(target,direction,1.428-station)
    const deck=r.height(end.x,end.z)
    station=Math.max(station,1.428+(target.y-deck-.064)/direction.y)
  }
  station=cutClip(station,Math.max(.286,reach-.572),Math.min(1.396,reach+.491))
  const steel=cutV(cutBelly(station),0,-station)
  // Rotate about the point of contact until the wrist lies inside the
  // arm's reach. The weapon stays rigid and the elbow has room to bend.
  const v=cutSpin(edge,cutSub(cutWrist,steel))
  const length=cutNorm(v)
  const d=cutNorm(cutSub(v,toShoulder))
  const distance=cutClip(d,.172,.577)
  if(d!==distance && reach>.001){
    const axis=cutUnit(cutCross(v,toShoulder),cutUp)
    const here=Math.acos(cutClip(cutDot(v,toShoulder)/(length*reach),-1,1))
    const wanted=Math.acos(cutClip((length*length+reach*reach-distance*distance)/
                                  (2*length*reach),-1,1))
    const theta=(here-wanted)*.5
    const a=cutTimes(axis,Math.sin(theta))
    edge=cutProduct(cutQ(a.x,a.y,a.z,Math.cos(theta)),edge)
  }
  return {grip:cutAdd(target,cutSpin(edge,steel),-1),change:cutProduct(edge,mark.base)}
}

function cutMotion(r:CutRig) {
  const {w,a,previous}=r, {act,age,span,impact}=a
  const sin=Math.sin
  const t=age/Math.max(1,span), time=a.clock/60
  const moving=act==="move"||act==="idle"||act==="heal"||!!a.work
  const local=moving&&!a.work?cutSpin(r.back,cutV(a.vx,0,a.vz)):r.travel
  const speed=Math.hypot(local.x,local.z)
  const heading=cutUnit(cutV(local.x,0,local.z),cutV(0,0,-1))
  const target=moving?cutEase(speed,.04,1.67):0
  const pace=previous?cutMix(w.value("cut_pace"),target,moving?.314:.42):target
  const run=cutEase(speed,1.52,7.24)
  const stepLength=1.282+2.207*run
  const support=(.697+.066*run)/stepLength
  const change=previous?cutClip(a.step-w.value("cut_path"),0,.25):0
  const beat=previous&&pace>.012?(w.value("cut_beat")+(moving?change/stepLength:0))%1:.159
  const travel=sin(cutTau(beat))*pace
  const breath=sin(2.42*time)+.22*sin(4.84*time+.6)
  const wind=(b:number,c:number,d:number,e:number)=>cutEase(t,b,c)*(1-cutEase(t,d,e))
  const evade=act==="dodge"?wind(0,.206,.63,.982):0
  const bound=act==="dodge"?wind(.137,.411,.468,.744):0
  const land=act==="dodge"?wind(.578,.727,.803,.985):0
  const flinch=act==="stagger"?wind(0,.16,.29,1):0
  const drink=act==="heal"?wind(.181,.427,.627,.834):0
  const inspect=act==="inspect"?(a.work?a.work.weight:wind(.03,.34,.77,.99)):0
  const bow=cutBow(a)
  const kneel=act==="rise"?1-cutEase(t,.15,.96):cutEase(bow,.024,.874)
  const fallen=act==="fall"?cutEase(age,4,54):0
  const buckle=act==="fall"?wind(0,.137,.179,.374):0
  const rebound=act==="fall"?wind(.424,.482,.49,.575):0
  const cast=act==="cast", haul=act==="haul", fly=act==="fly"
  const tether=a.tether||0
  const draw=cast?cutEase(age,0,Math.max(1,impact-2))*(1-cutEase(age,21,28)):
             haul?1-cutEase(t,.68,1):fly?1-cutEase(t,.862,1):0
  const kick=cast?cutEase(age,impact,impact+2)*(1-cutEase(age,impact+2,impact+7)):0
  const air=fly?wind(0,.24,.68,1):0
  const pull=haul?wind(0,.27,.61,.92):0
  const slash=act==="slash", backhand=act==="backhand", heavy=act==="cleave"
  const swing=slash||backhand||heavy
  const gap=age-impact
  const travelTime=heavy?8:6
  const arc=swing?sin(cutClip(gap/travelTime,-1,1)*cutPi*.5):0
  const hit=swing?cutEase(age,0,impact-travelTime+1)*(1-cutEase(age,impact+travelTime,span)):0
  const mark=swing?cutMark(r,heavy,backhand,gap):undefined
  const close=mark?mark.strength*mark.inside:0
  const down=swing?cutEase(gap,-travelTime-1,0)*(1-cutEase(gap,2,span-impact))*(1-.777*close):0
  const before=hit*Math.max(0,-arc),after=hit*Math.max(0,arc)
  const slashYaw=heavy?.721+.316*arc:backhand?.592-1.026*arc:.503+1.036*arc
  const turn=slashYaw*hit*(1-.369*close)-.441*draw-.223*tether*(1-draw)+.647*pull+.279*flinch-.49*evade*heading.x
  const lean=-.022-.016*breath-.106*pace-.071*run*pace-(a.work?.313:.141)*inspect-.127*kneel
             -.713*evade+.127*bound+.147*land+.331*flinch+.21*drink-.094*draw+.236*pull+.093*tether-.351*air-.384*buckle
             -(heavy?.559:backhand?.218:.161)*down+.127*before-.058*after
  const roll=-.021-.028*travel-.412*evade*heading.x-.211*flinch-.16*pull+
             .134*before-.106*after-.196*buckle
  return {time,t,speed,moving,local,heading,pace,run,beat,travel,breath,
          evade,bound,land,flinch,drink,inspect,bow,kneel,fallen,buckle,rebound,cast,haul,fly,
          draw,kick,air,pull,tether,slash,backhand,heavy,swing,gap,arc,hit,down,before,
          after,turn,lean,roll,stepLength,support,mark,close}
}
function cutTau(turns:number) { return turns*2*cutPi }
type CutMotion=ReturnType<typeof cutMotion>

const cutHinge:Vec3={x:0,y:-.076,z:-.096}
const cutHeel:Vec3={x:0,y:-.098,z:.069}
const cutToe:Vec3={x:0,y:-.098,z:-.195}
function cutShoe(r:CutRig,m:CutMotion,side:number,id:number) {
  // Finish the approach stride as the hands take weight on the machine.
  const pace=m.pace*(r.a.work?1-cutEase(r.a.work.weight,.25,.96):1)
  const phase=(m.beat+(side<0?0:.5))%1
  // Push off a little earlier to pivot into a hard turn.
  const pivoting=m.moving?cutEase(Math.abs(r.spin),.04,.18)*pace:0
  const support=m.support*(1-.114*pivoting)
  const swing=cutClip((phase-support)/(1-support))
  const rise=Math.sin(cutPi*swing)
  const stride=m.stepLength*support
  // Phase zero is heel strike. Roll over a fixed heel, transfer to
  // the ball of the foot and only then bring the boot forward again.
  const path=phase<support?stride*.5-m.stepLength*phase:
             stride*(cutEase(swing)-.5)-.054*rise*Math.cos(cutPi*swing)
  const push=cutEase(phase,support*.54,support)*(1-cutEase(swing,.21,.78))
  const forward=cutEase(swing,.69,.97)+1-cutEase(phase,0,support*.34)
  let pitch=pace*(forward*.182-(.423+.146*m.run)*push-.321*rise)
  const sideways=Math.abs(m.heading.x)
  const width=.121+.018*rise+.196*sideways
  let x=cutMix(side*.144,side*width+path*m.heading.x,pace)
  let z=cutMix(side*.116,path*m.heading.z+.108*side*sideways,pace)
  x=side*Math.max(.046,x*side)
  let lift=pace*((.084+.158*m.run)*rise*rise+.041*rise+.034*Math.sqrt(Math.max(0,rise)))
  let yaw=-side*.104-.31*m.heading.x*pace
  let anchor=m.moving&&phase<support&&pace>.12&&phase>.008
  let fixed=false
  const lead=side<0
  if(m.swing){
    // Nine ticks of charge end one tick before the edge lands. The
    // rear toe pushes off as the front foot reaches for the next plank.
    const gap=m.gap
    const release=cutEase(gap,6,r.a.span-r.a.impact-1)
    if(lead){
      const step=cutEase(gap,-10,-1)
      const plant=step*(1-release)
      z-=(m.heavy?.484:m.backhand?.407:.353)*plant
      x-=.066*plant
      yaw+=.117*plant
      lift+=.137*Math.sin(cutPi*step)+.079*Math.sin(cutPi*release)
      pitch+=.204*plant*(1-cutEase(gap,-1,2))
      anchor=gap>=0&&gap<=6
      fixed=anchor
    }else{
      const chase=cutEase(gap,-7,4)
      z+=.128*m.hit-.076*m.before
      x+=.062*m.hit
      yaw-=.248*m.hit
      lift+=.121*Math.sin(cutPi*chase)+.036*Math.sin(cutPi*m.hit)
      lift+=.029*Math.sin(cutPi*cutEase(gap,-8,-6))
      pitch-=.589*cutEase(gap,-10,-4)*(1-cutEase(gap,-4,2))
      anchor=gap>=-9&&gap<=-7
      fixed=anchor
    }
  }
  if(m.draw>0){
    // Set the rear boot wide, keeping the front one under the shoulder.
    if(!lead){
      const brace=m.draw
      x+=.093*brace
      z+=.119*brace
      lift+=.062*Math.sin(cutPi*brace)
      yaw-=.169*brace
    }
    pitch-=.136*m.pull*(lead?0:1)
  }
  if(r.a.act==="stagger"){
    const shift=cutEase(r.a.age,lead?3:-1,lead?13:6)
    x+=side*.072*m.flinch
    z+=side*.148*m.flinch
    lift+=(lead?.076:.098)*Math.sin(cutPi*shift)
    anchor=lead&&r.a.age<=2
    fixed=anchor
  }
  if(r.a.act==="dodge"){
    // A flat, low bound. Drive off the back toe and land on the
    // forward leg, keeping the other leg folded until weight transfers.
    const air=lead?cutEase(m.t,-.006,.311)*(1-cutEase(m.t,.516,.655)):
                   cutEase(m.t,.125,.451)*(1-cutEase(m.t,.616,.884))
    const turn=m.evade*m.heading.x
    x+=side*(.071*m.evade+.054*m.land)-.057*turn
    z+=lead?-.247*m.evade+.218*m.bound-.134*m.land:
             .061*m.evade+.21*air+.112*cutEase(m.t,0,.146)*(1-cutEase(m.t,.212,.43))
    pitch+=lead?-.457*air+.23*m.land:-.781*m.evade-.291*air
    lift+=air*(lead?.379:.284)
    if(lead){
      // Clear the driving boot on a sideways launch. After landing,
      // transfer weight to it and step back into a wide stance.
      if(r.previous&&m.t<.13)x=Math.min(x,Math.max(-.308,r.here(142).x-.211))
      const step=cutEase(m.t,.822,1)
      lift+=.065*Math.sin(cutPi*step)
      x-=.104*step
      z+=.108*step
    }
    anchor=(lead&&m.t>.658&&m.t<=.833)||(!lead&&(m.t<=.142||m.t>.88))
    fixed=anchor
  }
  const dive=m.air
  z+=dive*(lead?.097:.382)
  pitch-=dive*(lead?.65:1.07)
  lift+=dive*(lead?.399:.218)
  const bow=m.bow
  if(bow>0){
    const travel=lead?cutEase(bow,.041,.354):cutEase(bow,.312,.799)
    z=cutMix(z,lead?-.397:.454,travel)
    x=cutMix(x,side*.164,travel)
    pitch=cutMix(pitch,lead?0:-1.002,travel)
    yaw+=side*.119*travel
    lift+=Math.sin(cutPi*travel)*(lead?.071:.038)
  }
  x=cutMix(x,side*(lead?.39:.298),m.fallen)
  z=cutMix(z,lead?-.702:-.823,m.fallen)
  yaw=cutMix(yaw,-side*.41,m.fallen)
  pitch=cutMix(pitch,lead?.984:1.26,m.fallen)
  const toe=Math.max(pitch,pitch*.23)
  const floor=r.height
  function angles(){
    const base=floor(x,z)
    const frontHeight=floor(x-.178*Math.sin(yaw),z-.178*Math.cos(yaw))
    const sideHeight=floor(x+.094*Math.cos(yaw),z-.094*Math.sin(yaw))
    const slope=(1-m.fallen)*(1-dive)
    const tilt=cutClip(Math.atan2(frontHeight-base,.178),-.39,.39)*slope
    const bank=cutClip(Math.atan2(sideHeight-base,.094),-.32,.32)*slope
    const heelQ=r.follow(id+2,cutAngle(pitch+tilt,yaw,bank),1,.36)
    const toeQ=r.follow(id+3,cutAngle(toe+tilt,yaw,bank),1,.36)
    return {base,heelQ,toeQ}
  }
  if(r.previous){
    const was=r.here(id+2)
    const settle=(r.a.act==="idle"&&m.speed<.24)||(!!r.a.work&&m.bow===0&&m.speed<.3)
    if(anchor||settle){
      const pivot=pitch<-.015?cutToe:cutHeel
      const box=pitch<-.015?id+3:id+2
      const heel=pitch<-.015?cutHinge:pivot
      const prior=cutAdd(r.here(box),cutSpin(r.prior(box)!,pivot))
      // Resolve the pivot in the boot's actual pitched and banked frame.
      // A horizontal lock accumulates a new offset on every uphill step.
      const {heelQ,toeQ}=angles()
      const station=cutAdd(cutSpin(heelQ,heel),cutSpin(toeQ,cutSub(pivot,heel)))
      const hold=cutSub(prior,station)
      const error=Math.hypot(hold.x-x,hold.z-z)
      const fresh=phase>1.003*m.speed/(60*m.stepLength)
      // Release a planted toe under a shove. Keeping the ankle
      // behind on the deck must not force a knee to hyperextend.
      const slipping=m.swing&&lead?cutEase(z-hold.z,.044,.094):0
      fixed=fixed&&error<.348&&slipping===0
      const lock=fixed?1:settle?1-cutEase(error,.18,.32):fresh?
        (1-cutEase(error,.191,.337))*(1-cutEase(Math.abs(r.spin),.15,.282))*(1-slipping):0
      x=cutMix(x,hold.x,lock)
      z=cutMix(z,hold.z,lock)
    }
    // A forced stop need not finish a stride. Catch a lifted boot
    // without teleporting it through the planted one.
    if(!m.fly&&!m.fallen&&!fixed){
      // A hard shove can exceed running speed. Carry a loose boot
      // along with the pelvis before limiting the next stride.
      const speed=Math.hypot(r.travel.x,r.travel.z)
      const drift=speed>8.7?(1-8.7/speed)/60:0
      const origin=cutAdd(was,r.travel,drift)
      const range=.076+.017*Math.min(m.speed,8.7)
      if(m.moving&&swing>0&&swing<.24&&pace>.16){
        const chase=cutEase(swing,.008,.176)
        const turnoff=cutClip(r.travel.z/60,-.157,.157)
        // Roll off the toe before carrying it forward. Release earlier
        // if a shove has already pushed the leg to its full reach.
        const release=Math.max(cutEase(lift,.003,.021),
          cutEase(Math.hypot(was.x-.104*side,was.z),.43,.53))
        x=cutMix(was.x+r.travel.x*release/60,x,chase)
        z=cutMix(was.z+turnoff*release,z,chase)
      }
      const error=Math.hypot(origin.x-x,origin.z-z)
      if(error>range){
        x=cutMix(origin.x,x,range/error)
        z=cutMix(origin.z,z,range/error)
        lift=Math.max(lift,Math.min(.091,(error-range)*.347))
      }
    }
  }
  // Keep the boots apart as the stance trails a lateral push.
  if(m.moving)x=side*Math.max(.066-.11*side*m.heading.x*pace,x*side)
  const {base,heelQ,toeQ}=angles()
  const delta=cutSub(cutSpin(heelQ,cutHinge),cutSpin(toeQ,cutHinge))
  let level=base+.056
  function soles(q:Quat,offset:Vec3,b:number,a:number,d:number,ball=0) {
    // A toe can overhang the plank while the ball still bears weight.
    for(let i=0;i<(ball?6:4);i++){
      const point=cutPlace(offset,q,(i%2?d:-d),-.101,i<2?a:i<4?b:ball)
      const foot=floor(x+point.x,z+point.z)
      level=Math.max(level,foot-point.y)
    }
  }
  soles(heelQ,cutV(0,0,0),.073+.004*m.fallen,-.081,.039)
  soles(toeQ,delta,-.081,-.207,.042,-.168)
  // An interruption can happen halfway through a running stride.
  // Lower the free leg over the next few ticks before it takes weight.
  let ankle=level+lift
  if(r.previous&&!m.fly&&!m.fallen){
    const was=r.here(id+2).y+r.travel.y/60
    ankle=Math.max(ankle,was-.079-.018*m.run-.009*m.evade)
  }
  return {at:cutV(x,ankle,z),heelQ,toeQ,delta}
}
type CutShoe=ReturnType<typeof cutShoe>

function cutStance(r:CutRig,m:CutMotion) {
  const left=cutShoe(r,m,-1,130), right=cutShoe(r,m,1,140)
  const shifts=.018*m.travel+.017*m.before-.035*m.after+.104*m.flinch
  const advance=-(m.heavy?.286:m.backhand?.191:.123)*m.down+
                .063*m.before-.083*m.draw+.123*m.pull+.062*m.flinch
  const cycle=cutTau(2*(m.beat-m.support*.5))
  const compression=(.03+.021*m.run)*Math.cos(cycle)
  const centerY=.926+.002*m.breath-(.048+.025*m.run+compression)*m.pace
               -.069*m.hit-.065*m.down-.029*m.before
               -.196*m.evade+.194*m.bound-.048*m.land-.086*m.flinch
               -.12*m.buckle-.04*m.draw+.021*m.kick-.031*m.pull
               -(.437-r.height(.24,.019))*m.kneel-(r.a.work?.load||0)
  let hips=cutV(shifts+.046*m.kneel,centerY,advance+.032*m.kneel)
  hips=cutBetween(hips,cutV(.021,.192+.046*m.rebound,.062),m.fallen)
  if(r.previous&&!m.fallen){
    const was=r.here(101).y+r.travel.y/60
    if(hips.y>was+.062)hips=cutV(hips.x,was+.062,hips.z)
  }
  const pelvis=cutAngle(-.023-.067*m.evade+.193*m.fallen,
               .226*m.travel+.42*m.turn-.122*m.kneel-.083*m.fallen,
               -.057*m.travel+.073*m.kneel-.11*m.evade)
  function socket(side:number) { return cutPlace(hips,pelvis,.104*side,0,0) }
  // The lower support, including the step below a descending foot, caps
  // pelvis travel. Never lengthen a shin to reach a distant floor.
  for(const s of [-1,1]){
    const b=s<0?left:right
    const start=socket(s)
    const dx=start.x-b.at.x,dz=start.z-b.at.z
    const high=b.at.y+Math.sqrt(Math.max(.064,.861*.861-dx*dx-dz*dz))
    if(start.y>high && m.fallen<.8)hips=cutAdd(hips,cutUp,high-start.y)
  }
  r.put(101,hips,pelvis)
  function leg(k:number,s:number,b:CutShoe) {
    const start=socket(s)
    const pole=cutV(s*(.19+.23*m.evade+.14*m.fallen),.12+.92*m.fallen,-1)
    const knee=cutChain(start,b.at,pole,.437,.428)
    const thigh=cutFrame(cutUnit(cutSub(start,knee.pivot)),cutSpin(pelvis,cutAcross),r.prior(k))
    const shank=cutFrame(cutUnit(cutSub(knee.pivot,knee.end)),cutSpin(b.heelQ,cutAcross),r.prior(k+1))
    r.put(k,start,thigh)
    r.put(k+1,knee.pivot,shank)
    r.put(k+2,knee.end,b.heelQ)
    r.put(k+3,cutAdd(knee.end,b.delta),b.toeQ)
    const skirt=cutTurn(pelvis,thigh,.31+.34*m.kneel+.42*m.fallen)
    const apron=cutProduct(skirt,cutAngle(-.117-.211*m.pace-.18*m.air+.339*m.fallen,
                          -.12*s,.058*s+.054*Math.sin(m.time*4.1+s)))
    r.put(k+4,cutPlace(hips,pelvis,s*.091,.058,.013),r.follow(k+4,apron,.41,.239))
  }
  leg(130,-1,left)
  leg(140,1,right)
  const lift=cutAngle(-.162-.117*m.pace+.062*m.travel,.861-.076*m.travel,.057)
  const pouch=cutPlace(hips,pelvis,.154,.071,.104)
  r.put(108,pouch,r.follow(108,cutProduct(pelvis,lift),.483,.327))
  return {hips,pelvis}
}

// The eyes lead the helm. Two shared pivots keep the left and right
// lids on the same beat, including on an interrupted movement.
function cutAttention(r:CutRig,m:CutMotion,neck:Vec3) {
  const {a}=r
  const scene=a.arrival
  const clock=a.clock%991
  const blink=(k:number)=>cutEase(k,0,3.8)*(1-cutEase(k,5.3,12.8))
  const flinch=blink(a.age)*m.flinch
  const shut=a.act==="fall"?cutEase(a.age,12,34):0
  let lid=Math.max(shut,.81*flinch,.127+.193*m.evade+.086*m.pace+.21*m.kick)
  let turn=0,tilt=0
  let x=.00067*Math.sin(m.time*1.67),y=-.00043
  if(scene!==undefined){
    // A quick glance to the right, then the head lifts toward the tower.
    const seek=cutEase(scene,177,191)*(1-cutEase(scene,254,263))
    const lift=cutEase(scene,177,227)*(1-cutEase(scene,331,403))
    turn=-.248*cutEase(scene,188,216)*(1-cutEase(scene,253,295))
    tilt=-.04+.254*lift+.04*cutEase(scene,263,301)
    x=.00358*seek-.0012*cutEase(scene,258,263)*(1-cutEase(scene,277,302))
    y=.0012*cutEase(scene,181,189)-.00194*seek
    lid=Math.max(1-cutEase(scene,173,187),blink(scene-254),.166*seek,.064)
  }else{
    const focus=m.draw||m.tether?a.aim:a.contact||a.look
    if(focus){
      const line=cutSub(r.local(focus),neck)
      const yaw=Math.atan2(-line.x,-line.z)
      const pitch=Math.atan2(line.y-.194,Math.hypot(line.x,line.z))
      const weight=a.act==="idle"||a.act==="move"?1:m.swing?.54:0
      turn=weight*cutClip(yaw*.62,-.381,.381)
      tilt=weight*cutClip(pitch*.48,-.192,.21)
      x=cutClip(-.008*(yaw-turn-m.turn*.276),-.0041,.0041)
      y=cutClip(.0048*(pitch-tilt),-.00183,.00137)
    }
    const rain=Math.max(blink(clock-124),blink(clock-373),blink(clock-601),
                        blink(clock-681),blink(clock-941))
    lid=Math.max(lid,rain*(1-.83*m.hit),.48*m.drink)
  }
  return {x,y,turn,tilt,lid}
}

function cutChest(r:CutRig,m:CutMotion,stance:ReturnType<typeof cutStance>) {
  const {hips,pelvis}=stance
  const lower=cutPlace(hips,pelvis,0,.094,-.024*m.down)
  const base=cutBetween(lower,cutV(.028,.325+.023*m.rebound,.127),m.fallen)
  const tide=Math.sin(m.time*1.131+.91)
  const lean=m.lean+(.021*m.breath-.016*tide)*m.kneel
  const q=cutTurn(cutAngle(lean,m.turn-.148*m.travel+.021*Math.sin(m.time*1.72),m.roll),
                  cutAngle(1.678,.197,.021),m.fallen)
  const jacket=r.follow(100,q,.614+.386*m.hit,.437)
  const at=(x:number,y:number,z:number)=>cutPlace(base,jacket,x,y,z)
  for(const id of [100,104,106,109])r.put(id,base,jacket)
  const neck=at(0,.504,-.015)
  const gaze=r.local(r.a.aim)
  const pitch=cutClip(Math.atan2(gaze.y-neck.y-.186,Math.hypot(gaze.z-neck.z,gaze.x-neck.x)),-.41,.48)
  const eyes=cutAttention(r,m,neck)
  const tilt=eyes.tilt-.031+.011*m.breath-.064*m.pace-(.213-.081*tide)*m.kneel-.237*m.inspect+
             .298*m.drink+.148*m.flinch+Math.max(m.draw,m.tether*.69)*pitch+.17*m.before-.166*m.after
  const listen=eyes.turn+m.kneel*(.129*Math.sin(m.time*1.367)-.091)
  const look=cutTurn(cutAngle(tilt,m.turn*.276+.084*Math.sin(m.time*.94)-.19*m.inspect+listen,
                              m.roll*.497-.062*m.inspect),cutAngle(1.97,-.29,-.174),m.fallen)
  const head=r.follow(102,look,.53,.239)
  r.put(102,neck,head)
  r.put(103,neck,head)
  const sight=cutPlace(neck,head,eyes.x,.194+eyes.y,-.1456)
  r.put(162,sight,head)
  r.put(163,cutPlace(neck,head,0,.194,-.12),cutProduct(head,cutAngle(-.354*eyes.lid)))
  const wheel=((r.previous?r.w.value("cut_wheel"):0)+
              (m.fly?.334:m.haul?-.886:m.cast&&m.gap>=0?.51:0))%cutTau(1)
  r.w.set("cut_wheel",wheel)
  r.put(105,at(.092,.269,.155),cutProduct(jacket,cutAngle(0,0,wheel)))
  return {at,base,jacket,neck,head,hips,pelvis,sight}
}
type CutChest=ReturnType<typeof cutChest>

function cutSleeve(r:CutRig,body:CutChest,id:number,shoulder:Vec3,elbow:Vec3,lower:Quat) {
  const upper=cutFrame(cutUnit(cutSub(shoulder,elbow)),cutSpin(body.jacket,cutAcross),r.prior(id))
  r.put(id,shoulder,upper)
  r.put(id+1,elbow,lower)
  const pad=cutTurn(body.jacket,upper,id===110?.28:.47)
  r.put(id+4,shoulder,r.follow(id+4,pad,.68,.282))
}

// Lift only when the edge would scrape the ground. Swing the whole
// blade about the grip. The knuckle basket stays attached to the palm.
function cutEdge(r:CutRig,grip:Vec3,q:Quat) {
  let lift=0
  function guard(x:number,y:number,d:number) {
    const p=cutPlace(grip,q,x,y,-d)
    const floor=r.height(p.x,p.z)+.015
    if(p.y<floor){
      const dir=cutUnit(cutSub(p,grip))
      const target=cutClip((floor-grip.y)/cutNorm(cutSub(p,grip)),-1,1)
      lift=Math.max(lift,Math.asin(target)-Math.asin(cutClip(dir.y,-1,1)))
    }
  }
  guard(-.008,0,1.428)
  guard(-.038,0,1.39)
  guard(-.058,0,1.352)
  guard(-.072,0,1.316)
  guard(.053,0,1.284)
  guard(-.1,0,1.176)
  guard(.101,0,1.185)
  guard(0,-.021,.76)
  guard(-.052,0,.49)
  if(!lift)return q
  const forward=cutSpin(q,cutV(0,0,-1))
  const axis=cutUnit(cutCross(forward,cutUp),cutAcross)
  const half=Math.min(.74,lift*.52)
  const n=cutTimes(axis,Math.sin(half))
  return cutProduct(cutQ(n.x,n.y,n.z,Math.cos(half)),q)
}

function cutRecover(prior:Quat,v:Vec3,limit:number) {
  const direction=cutSpin(prior,cutV(0,-1,0))
  const length=cutNorm(v), target=cutTimes(v,1/length)
  if(cutDot(target,direction)>=Math.cos(limit))return v
  const side=cutUnit(cutPerp(target,direction),
                     cutUnit(cutPerp(Math.abs(direction.x)<.791?cutAcross:cutAft,direction)))
  return cutTimes(cutAdd(cutTimes(direction,Math.cos(limit)),side,Math.sin(limit)),length)
}

function cutSword(r:CutRig,m:CutMotion,body:CutChest) {
  const {put}=r, {pace,hit,arc,fallen}=m
  const shoulder=body.at(.225,.421,0)
  const sway=Math.sin(cutTau(m.beat)-.61)*pace
  let grip=cutV(.329+.031*pace,.966+.036*pace+.026*sway+.014*m.breath,
                -.124+.251*sway-.124*pace)
  let steel=cutAngle(-.528+.078*pace+.037*sway,-.644-.104*pace+.093*sway,
                     .218-.236*pace+.048*m.breath)
  function reach(pos:Vec3,angle:Quat,weight:number) {
    if(weight<=0)return
    grip=cutBetween(grip,pos,weight)
    steel=cutTurn(steel,angle,weight)
  }
  if(m.swing){
    if(m.heavy){
      const high=Math.max(0,-arc), low=Math.max(0,arc)
      const reachZ=1.251-1.081*high*high-.428*low*low
      reach(cutV(.006+.277*high-.172*low,1.226+.696*high-.438*low,-reachZ),
            cutAngle(-.234+1.886*high-.231*low,-.116*high+.208*low,1.57-.196*high),hit)
    }else{
      // The centre of the cutting edge passes the facing direction
      // on exactly the damage tick. Return on the reverse side.
      const turn=arc*(m.backhand?-1.471:1.494)
      const path=turn*(m.backhand?.654:.695)
      const length=(m.backhand?.972:.832)-.236*arc*arc
      const x=-Math.sin(path)*length+.041*arc*arc
      const y=m.backhand?1.146+.108*arc:1.19-.187*arc
      const z=-Math.cos(path)*length
      const pitch=m.backhand?.011+.186*arc:-.021-.265*arc
      const roll=m.backhand?2.978-.265*arc:.282+.207*arc
      reach(cutV(x,y,z),cutAngle(pitch,turn,roll),hit)
    }
  }
  if(m.mark){
    const {reference,strength}=m.mark
    const correction=cutFittedMark(r,shoulder,m.mark)
    const carry=cutSub(grip,reference)
    grip=cutAdd(cutBetween(reference,correction.grip,strength),carry,1-.417*m.close)
    steel=cutProduct(cutTurn(cutAngle(),correction.change,strength),steel)
  }
  reach(cutV(.412,1.155,.187),cutAngle(.16,-1.842,.861),m.draw)
  reach(cutV(.507,.952,.314),cutAngle(-.173,-2.636,.429),m.air)
  reach(cutV(.388,.727,.198),cutAngle(-.212,-2.188,.38),m.evade)
  reach(cutV(.536,1.111,.29),cutAngle(-.278,-1.902,1.136),m.flinch)
  reach(cutV(.323,.812,-.115),cutAngle(-.392,-.536,.417),Math.max(m.inspect,m.drink))
  reach(cutV(.396,.699,-.302),cutAngle(-.512,-.297,1.41),m.kneel)
  reach(cutV(.424,.682,.209),cutAngle(-.308,-1.647,.349),m.buckle)
  reach(cutV(.659,.095,.437),cutAngle(-.054,-1.747,.067),fallen)
  // Carry momentum on an interruption, releasing the arm into the
  // next stroke before its impact so that queued attacks still align.
  const handBefore=r.previous?cutAdd(r.here(123),r.travel,1/60):grip
  const difference=cutSub(grip,handBefore)
  const limit=.081+.212*hit+.083*m.air
  if(cutNorm(difference)>limit && !(m.swing && m.gap===0)){
    grip=cutAdd(handBefore,cutUnit(difference),limit)
  }
  const exact=m.swing && Math.abs(m.gap)<=1
  if(!exact){
    // When evading out of a cut, lead with the point so the hilt can
    // cross the near knee as the leading hip turns into the escape.
    const escape=r.a.act==="dodge"?cutEase(Math.abs(r.spin),.052,.29):0
    steel=r.follow(123,steel,.71+.29*hit,.323+.346*hit+.187*escape)
  }
  const hand=cutWrist
  const pole=cutV(1.48,-.95,.783-1.462*m.close)
  function fit() {
    const target=cutAdd(grip,cutSpin(steel,hand))
    const goal=cutChain(shoulder,target,pole,.321,.281,r.prior(120))
    // As the wrist crosses the shoulder line a short reach can otherwise
    // reverse the elbow in a single frame. Carry both bones into recovery.
    if(!r.previous || (m.swing&&m.gap<=0&&m.gap>=-2))return goal
    const radius=.312+.136*hit
    const upper=cutRecover(r.prior(120)!,cutSub(goal.pivot,shoulder),radius)
    const lower=cutRecover(r.prior(121)!,cutSub(goal.end,goal.pivot),radius+.036)
    const pivot=cutAdd(shoulder,upper)
    return {pivot,end:cutAdd(pivot,lower)}
  }
  let arm=fit()
  grip=cutAdd(arm.end,cutSpin(steel,hand),-1)
  for(let i=0;i<2;i++){
    const supported=cutEdge(r,grip,steel)
    if(supported===steel)break
    steel=supported
    arm=fit()
    grip=cutAdd(arm.end,cutSpin(steel,hand),-1)
  }
  const lower=cutFrame(cutUnit(cutSub(arm.pivot,arm.end)),cutAcross,r.prior(121))
  cutSleeve(r,body,120,shoulder,arm.pivot,lower)
  put(122,grip,steel)
  put(123,grip,steel)
  return {grip,tip:cutPlace(grip,steel,0,0,-1.428)}
}

function cutHarpoon(r:CutRig,m:CutMotion,body:CutChest) {
  const shoulder=body.at(-.225,.421,0)
  const sway=Math.sin(cutTau(m.beat)-.61)*m.pace
  let mark=cutV(-.346-.04*m.pace,.947+.027*m.pace-.021*sway+.009*m.breath,
                -.104-.231*sway-.177*m.pace)
  function rest(v:Vec3,t:number) { if(t>0)mark=cutBetween(mark,v,t) }
  const counter=m.backhand?-m.arc:m.arc
  rest(cutAdd(shoulder,cutV(-.184-.063*m.before,-.414+.069*m.before-.068*m.after,
                            -.162+.189*counter)),m.hit)
  rest(cutV(-.463,.879,-.299),m.evade)
  rest(cutV(-.51,1.147,.134),m.flinch)
  rest(cutV(-.221,.75,-.319),m.kneel)
  rest(cutV(-.218,1.361,-.379),m.inspect)
  rest(cutV(-.286,.722,-.351),m.buckle)
  rest(cutV(-.618,.172,.739),m.fallen)
  const store=cutPlace(body.hips,body.pelvis,-.193,-.043,.061)
  const seat=cutProduct(body.pelvis,cutAngle(-.106-.079*m.travel,.69,-.114))
  const receiver=cutPlace(body.neck,body.head,-.094,.128,-.145)
  const tipUp=cutProduct(body.head,cutAngle(-.029,-.792,-1.49))
  const bottle=cutPlace(receiver,tipUp,0,-.129,0)
  const take=r.a.act==="heal"?cutEase(m.t,.005,.152)*(1-cutEase(m.t,.848,.991)):0
  const pour=cutAdd(cutBetween(store,bottle,m.drink),cutV(-.132,.047,-.237),
                    4*m.drink*(1-m.drink))
  const pole=cutV(-1.04,-.48,.61+.514*m.hit)
  const arm=cutChain(shoulder,mark,pole,.321,.281,r.prior(110))
  let elbow=arm.pivot
  if(r.previous && m.draw<.91){
    const upper=cutFrame(cutUnit(cutSub(shoulder,elbow)),cutSpin(body.jacket,cutAcross),r.prior(110))
    const smooth=r.follow(110,upper,.682,.237+.113*m.hit)
    elbow=cutPlace(shoulder,smooth,0,-.321,0)
  }
  let pipe=cutFrame(cutUnit(cutSub(elbow,arm.end)),cutAcross,r.prior(111))
  const reach=Math.max(m.draw,m.tether)
  if(reach>0){
    // Aim the guide rail, which is offset from the anatomical forearm.
    // The trigger hand stays on the lever even for a vertical crossing.
    const aim=r.local(r.a.aim)
    const line=cutUnit(cutSub(aim,shoulder),cutV(0,0,-1))
    const elbowGuide=cutAdd(line,cutV(-.127-.28*m.pull,-.368-.517*m.pull+.12*m.air,
                                      .18*m.kick+1.117*m.pull))
    const approach=cutUnit(cutSub(elbow,shoulder))
    // When the line becomes a stay, tuck the elbow below the ribs
    // and keep the muzzle trained on the ring as it rises and falls.
    let live=cutUnit(cutBetween(cutUnit(elbowGuide),cutUnit(cutV(-.31,-.71,-.51)),m.tether))
    if(m.haul){
      // A runner can cross the diver's bow mid-pull. Keep a wide
      // elbow as the line sweeps across the chest and belt.
      const sweep=cutEase(cutDot(line,cutSpin(body.jacket,cutAcross)),.047,.486)
      const brace=cutSpin(body.jacket,cutV(-.594,-.791,-.154))
      live=cutUnit(cutBetween(live,brace,sweep))
    }
    // At point-blank range there must still be room between the
    // muzzle and the ring for the fluke and a short run of chain.
    const gap=cutNorm(cutSub(aim,shoulder))
    if(gap<1.225&&gap>.001){
      const limit=cutClip((gap*gap+.321*.321-.904*.904)/(.642*gap),-.54,1)
      if(cutDot(line,live)>limit){
        const off=cutUnit(cutPerp(live,line),cutUnit(cutPerp(cutAcross,line)))
        live=cutAdd(cutTimes(line,limit),off,Math.sqrt(1-limit*limit))
      }
    }
    const upper=cutUnit(cutBetween(approach,live,reach))
    elbow=cutAdd(shoulder,upper,.321)
    let direction=cutUnit(cutSub(aim,elbow))
    let raised=cutFrame(cutTimes(direction,-1),cutAcross)
    for(let i=0;i<6;i++){
      const centre=cutPlace(elbow,raised,-.093,0,-.023)
      direction=cutUnit(cutSub(aim,centre),direction)
      raised=cutFrame(cutTimes(direction,-1),cutAcross)
    }
    if(m.kick)raised=cutProduct(raised,cutAngle(-.143*m.kick))
    pipe=cutTurn(pipe,raised,reach)
  }
  if(!(m.cast && m.gap>=-1 && m.gap<=1)){
    pipe=r.follow(111,pipe,.774+.226*reach,.242+.124*m.hit+.136*reach)
  }
  if(take>0){
    // Grip the flask on the thumb side of the trigger mitt. Solve to
    // the centre of its cage, keeping the wrist and muzzle on the arm
    // while the stopper docks on the mask's left pressure valve.
    const wrap=.079,span=.281+.112
    const hand=cutChain(shoulder,pour,cutV(-1.42,-.49,.348),.321,Math.hypot(wrap,span),r.prior(110))
    const elbowDir=cutUnit(cutSub(elbow,shoulder))
    const reachDir=cutUnit(cutSub(hand.pivot,shoulder))
    const line=cutFrame(cutUnit(cutSub(hand.pivot,hand.end)),cutAcross,r.prior(111))
    const forearm=cutProduct(line,cutAngle(0,0,-Math.atan2(wrap,span)))
    elbow=cutAdd(shoulder,cutUnit(cutBetween(elbowDir,reachDir,take)),.321)
    pipe=cutTurn(pipe,forearm,take)
  }
  const work=r.a.work
  if(work&&work.weight>0){
    // Solve to the second curled finger on the trigger glove, not the
    // wrist. Align that off-axis point to the tip of the crank pin.
    const tip=cutV(.02,-.281-.156,-.011),length=cutNorm(tip)
    const hand=cutChain(shoulder,r.local(work.p),pole,.321,length,r.prior(110))
    const line=cutFrame(cutUnit(cutSub(hand.pivot,hand.end)),cutAcross,r.prior(111))
    const q=cutNormal(cutQ(tip.z,0,-tip.x,length-tip.y))
    elbow=cutAdd(shoulder,cutUnit(cutBetween(cutSub(elbow,shoulder),
                 cutSub(hand.pivot,shoulder),work.weight)),.321)
    pipe=cutTurn(pipe,cutProduct(line,q),work.weight)
  }
  const wrist=cutPlace(elbow,pipe,0,-.281,0)
  const muzzle=cutPlace(elbow,pipe,-.093,-.428,-.023)
  cutSleeve(r,body,110,shoulder,elbow,pipe)
  r.put(112,wrist,pipe)
  if(m.fly || m.haul || m.tether>0 || (m.cast && m.gap>=0)){
    const dart=r.w.body(113)!
    dart.place(0,-55,0)
    dart.turn(0,0,0,1)
  }else{
    const wound=m.cast?cutEase(r.a.age,0,7)*(1-cutEase(r.a.age,7,r.a.impact)):0
    // Seat the barb inside the launcher before touching the fitting.
    const dart=cutPlace(muzzle,pipe,0,-.156+.024*wound+.182*(work?.weight||0),0)
    r.put(113,dart,cutProduct(pipe,cutAngle(-cutPi*.5)))
  }
  r.put(107,pour,cutTurn(seat,tipUp,m.drink))
  return muzzle
}

function cutDrape(r:CutRig,m:CutMotion,body:CutChest) {
  // A single transverse frame per gore keeps each hinge sewn all the
  // way across as its separate courses pass through successive gusts.
  const wind=cutSpin(r.back,cutAcross)
  const shoulders=cutSpin(body.jacket,cutAcross)
  const heading=Math.atan2(-shoulders.z,shoulders.x)
  const back=cutSpin(body.jacket,cutV(0,-1,0))
  const wave=m.time*3.013+r.a.p.z*.173
  const side=cutClip(.164*wind.x-.061*m.local.x-.594*r.spin,-.55,.61)
  const gust=cutClip(.18*wind.z-.081*m.local.z,-.21,.712)
  for(let panel=0;panel<3;panel++){
    const id=150+panel*4
    const length=[.192,.237,.161][panel]
    const halfWidth=[.088,.1,.059][panel]
    let pin=body.at([-.267,-.187,-.128][panel],.363,[.174,.215,.21][panel])
    const shift=.074*Math.sin(wave-.53*panel)+.031*Math.cos(wave*2.7+panel)
    const swivel=body.jacket.y*.71+.053*(panel-1)-.143*m.travel
    let yaw=swivel
    let bank=(side+.063*(panel-1)+shift)*(1-m.fallen)
    const before=r.prior(id)
    if(before){
      const cross=cutSpin(before,cutAcross)
      const past=Math.atan2(-cross.z,cross.x)
      const drift=Math.atan2(Math.sin(yaw-past),Math.cos(yaw-past))
      yaw=past+cutClip(.391*drift,-.17,.17)
      bank=cutMix(Math.asin(cutClip(cross.y,-1,1)),bank,.216)
    }
    // A turn loads the stitching across the shoulder before the
    // lower cloth catches up. Keep it on the outside of the coat.
    const delta=Math.atan2(Math.sin(yaw-heading),Math.cos(yaw-heading))
    yaw=heading+cutClip(delta,-.574,.574)
    bank=Math.min(bank,.232-.117*m.evade)
    const bar=cutAngle(0,yaw,bank)
    const normal=cutSpin(bar,cutAft)
    const down=cutSpin(bar,cutV(0,-1,0))
    const slope=cutClip(Math.atan2(cutDot(back,normal),cutDot(back,down)),0,1.14)
    // The leg swings underneath the sail. On a sudden reversal
    // use the tangent past the belt to support the first courses.
    const belt=cutSub(body.hips,pin)
    const clearance=cutClip((Math.abs(cutDot(belt,cutSpin(bar,cutAcross)))-halfWidth)/.262)
    const skirt=.215+.117*cutEase(m.evade,.018,.578)+.029*cutEase(Math.abs(r.spin),.09,.216)+
                .031*cutEase(m.local.z,3.8,8.2)
    const radius=skirt*Math.sqrt(1-clearance*clearance)
    const rear=cutDot(belt,normal),drop=cutDot(belt,down)
    const beltAngle=drop>.06&&radius>.006?Math.atan2(rear,drop)+
      Math.asin(cutClip(radius/Math.hypot(rear,drop))):0
    const base=cutClip(Math.max(slope,beltAngle),0,1.295)
    let previousBend=.337+gust*.41+.217*m.down+.174*m.evade
    for(let i=0;i<4;i++){
      const blade=id+i
      const old=r.prior(blade)
      const oscillation=.096*Math.sin(1.34*wave-i*.896-panel*.56)+
                        .057*Math.sin(2.17*wave-i*.713+panel*.68)
      const breeze=(gust+m.air*.436+m.evade*.381+.171*m.after)*(1+.09*i)
      const billow=.097+.13*i+oscillation+.092*Math.sin(4.1*m.time+panel+i)
      const wanted=.48*previousBend+.52*cutClip(billow+breeze,.028,1.29)
      let bend=wanted
      if(old){
        const trailing=cutSpin(old,cutV(0,-1,0))
        const past=Math.atan2(cutDot(trailing,normal),cutDot(trailing,down))
        bend=cutMix(cutClip(past,-.021,1.79),wanted,.294-.023*i)
      }
      const guard=i===0?1:i===1?.936:i===2?.679:0
      bend=cutMix(Math.max(bend,base*guard),1.527,m.fallen)
      // Let the last tattered threads brush the step and settle behind
      // the boot. A grounded segment can lift the next one.
      const last=i===3
      const reach=length+(last?.068:.013)
      const far=cutAdd(pin,normal,reach*Math.sin(bend))
      const floor=Math.max(r.height(pin.x,pin.z),r.height(far.x,far.z))
      const clearance=pin.y-floor-.039-halfWidth*Math.abs(Math.sin(bank))
      const support=Math.acos(cutClip(clearance/(reach*Math.cos(bank)),-.41,1))
      bend=Math.max(support,bend)
      const pose=cutProduct(bar,cutAngle(-bend))
      r.put(blade,pin,pose)
      pin=cutPlace(pin,pose,0,-length,0)
      previousBend=bend
    }
  }
}

function cutPose(w:World,actor:CutActor,floor:FloorAt):CutPose {
  const r=cutState(w,actor,floor)
  if(r.held || (actor.act==="fall" && actor.age>=91 && r.previous &&
               w.value("cut_action")===r.action && w.value("cut_age")>=90)){
    w.set("cut_clock",actor.clock)
    return cutRead(w)
  }
  const motion=cutMotion(r)
  const stance=cutStance(r,motion)
  const body=cutChest(r,motion,stance)
  const {grip,tip}=cutSword(r,motion,body)
  const nozzle=cutHarpoon(r,motion,body)
  cutDrape(r,motion,body)
  w.set("cut_live",1)
  w.set("cut_x",actor.p.x)
  w.set("cut_y",actor.p.y)
  w.set("cut_z",actor.p.z)
  w.set("cut_yaw",actor.yaw)
  w.set("cut_clock",actor.clock)
  w.set("cut_age",actor.age)
  w.set("cut_action",r.action)
  w.set("cut_path",actor.step)
  w.set("cut_beat",motion.beat)
  w.set("cut_pace",motion.pace)
  return {grip:r.world(grip),tip:r.world(tip),nozzle:r.world(nozzle),
          eyes:r.world(body.sight)}
}
