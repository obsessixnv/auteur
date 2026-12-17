// The Widow in the Hull. Metres, +Y up, -Z forward. All joints are evaluated
// in the actor's current heading frame before writing any world attachments.
type WidActor={
  p:Place, yaw:number, clock:number, step:number, vx:number, vz:number,
  act:string, age:number, span:number, impact:number, aim:Place, phase:number
}
type WidPose={eyes:Vec3,tip:Vec3,hand:Vec3,core:Vec3}
type WidFrame={p:Vec3,q:Quat}
type WidRig={w:World,a:WidActor,base:WidFrame,back:Quat,floor:FloorAt}

function widV(x:number,y:number,z:number):Vec3{return {x,y,z}}
function widPlus(a:Vec3,b:Vec3,k=1):Vec3{return widV(a.x+k*b.x,a.y+k*b.y,a.z+k*b.z)}
function widSub(a:Vec3,b:Vec3):Vec3{return widV(a.x-b.x,a.y-b.y,a.z-b.z)}
function widMul(a:Vec3,k:number):Vec3{return widV(a.x*k,a.y*k,a.z*k)}
function widMix(a:Vec3,b:Vec3,k:number):Vec3{
  return widV(a.x+(b.x-a.x)*k,a.y+(b.y-a.y)*k,a.z+(b.z-a.z)*k)
}
function widDot(a:Vec3,b:Vec3){return a.x*b.x+a.y*b.y+a.z*b.z}
function widCross(a:Vec3,b:Vec3){
  return widV(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x)
}
function widLen(a:Vec3){return Math.sqrt(widDot(a,a))}
function widUnit(a:Vec3){return widMul(a,1/Math.max(.0000001,widLen(a)))}
function widClamp(x:number,low=0,high=1){return Math.max(low,Math.min(x,high))}
function widEase(x:number,from:number,to:number){
  const u=widClamp((x-from)/(to-from))
  return u*u*(3-2*u)
}
function widRise(x:number,rise:number,peak:number,end:number){
  return widEase(x,rise,peak)*(1-widEase(x,peak,end))
}
function widRoll(x:number){return {x:Math.sin(x*.5),y:0,z:0,w:Math.cos(x*.5)}}
function widYaw(y:number){return {x:0,y:Math.sin(y*.5),z:0,w:Math.cos(y*.5)}}
function widBank(z:number){return {x:0,y:0,z:Math.sin(z*.5),w:Math.cos(z*.5)}}
function widQ(a:Quat,b:Quat):Quat{
  return {x:a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y,
          y:a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x,
          z:a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w,
          w:a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z}
}
function widTurn(yaw:number,pitch:number,roll:number){
  return widQ(widYaw(yaw),widQ(widRoll(pitch),widBank(roll)))
}
function widSpin(q:Quat,p:Vec3):Vec3{
  const c=widCross(q,p)
  return widPlus(p,widCross(q,widPlus(c,p,q.w)),2)
}
function widBlend(a:Quat,b:Quat,t:number):Quat{
  // Choose the shorter turn by treating both signs of a rotation identically.
  if(t<=0)return a
  if(t>=1)return b
  const d=a.x*b.x+a.y*b.y+a.z*b.z+a.w*b.w
  const k=d<0?-t:t
  const x=(1-t)*a.x+k*b.x,y=(1-t)*a.y+k*b.y
  const z=(1-t)*a.z+k*b.z,w=(1-t)*a.w+k*b.w
  const s=1/Math.sqrt(x*x+y*y+z*z+w*w)
  return {x:x*s,y:y*s,z:z*s,w:w*s}
}
function widFrame(p:Vec3,q:Quat):WidFrame{return {p,q}}
function widAt(f:WidFrame,offset:Vec3){return widPlus(f.p,widSpin(f.q,offset))}
function widLocal(r:WidRig,p:Vec3){return widSpin(r.back,widSub(p,r.base.p))}
function widMounted(f:WidFrame,p:Vec3,q:Quat){return widFrame(widAt(f,p),widQ(f.q,q))}
function widPivot(f:WidFrame,pivot:Vec3,rotation:Quat){
  const q=widQ(f.q,rotation)
  return widFrame(widSub(widAt(f,pivot),widSpin(q,pivot)),q)
}
function widLerp(a:WidFrame,b:WidFrame,t:number){
  return widFrame(widMix(a.p,b.p,t),widBlend(a.q,b.q,t))
}
function widWrite(r:WidRig,id:number,f:WidFrame){
  const part=r.w.body(id)!
  const p=widAt(r.base,f.p),q=widQ(r.base.q,f.q)
  part.place(p.x,p.y,p.z)
  part.turn(q.x,q.y,q.z,q.w)
}
function widGround(r:WidRig,x:number,z:number){
  const p=widAt(r.base,widV(x,0,z))
  return widClamp(r.floor(p.x,p.z)-r.base.p.y,-.85,.85)
}

// Map a sculpted long bone onto a segment. Y points down the bone. The
// ridges along its local -Z face the outside of the joint, even in flexion.
function widBone(a:Vec3,b:Vec3,out:Vec3):WidFrame{
  const y=widUnit(widSub(b,a))
  let x=widCross(out,y)
  if(widDot(x,x)<.000001)x=widCross(Math.abs(y.z)<.7?widV(0,0,1):widV(1,0,0),y)
  x=widUnit(x)
  const z=widCross(x,y)
  const trace=x.x+y.y+z.z
  let q:Quat
  if(trace>0){
    const s=2*Math.sqrt(1+trace)
    q={x:(y.z-z.y)/s,y:(z.x-x.z)/s,z:(x.y-y.x)/s,w:s*.25}
  }else if(x.x>y.y&&x.x>z.z){
    const s=2*Math.sqrt(1+x.x-y.y-z.z)
    q={x:s*.25,y:(x.y+y.x)/s,z:(x.z+z.x)/s,w:(y.z-z.y)/s}
  }else if(y.y>z.z){
    const s=2*Math.sqrt(1+y.y-x.x-z.z)
    q={x:(x.y+y.x)/s,y:s*.25,z:(y.z+z.y)/s,w:(z.x-x.z)/s}
  }else{
    const s=2*Math.sqrt(1+z.z-x.x-y.y)
    q={x:(x.z+z.x)/s,y:(y.z+z.y)/s,z:s*.25,w:(x.y-y.x)/s}
  }
  return widFrame(a,q)
}
function widHinge(root:Vec3,goal:Vec3,pole:Vec3,upper:number,lower:number){
  const delta=widSub(goal,root),len=widLen(delta)
  const forward=len>.0001?widMul(delta,1/len):widV(0,-1,0)
  const span=widClamp(len,Math.abs(upper-lower)+.014,upper+lower-.009)
  const along=(upper*upper-lower*lower+span*span)/(2*span)
  const away=Math.sqrt(Math.max(0,upper*upper-along*along))
  let bend=widPlus(pole,forward,-widDot(pole,forward))
  if(widDot(bend,bend)<.00001)
    bend=widCross(forward,Math.abs(forward.z)<.7?widV(0,0,1):widV(1,0,0))
  const joint=widPlus(widPlus(root,forward,along),widUnit(bend),away)
  return {joint,end:widPlus(root,forward,span)}
}

function widMotion(r:WidRig){
  const a=r.a,t=a.clock/60,k=a.age,act=a.act
  const swing=act==="sweep",slam=act==="crush",dash=act==="dive",howl=act==="howl"
  const impact=a.impact>0?a.impact:swing?52:slam?69:dash?44:80
  const span=a.span>impact?a.span:swing?105:slam?124:dash?90:132
  const until=impact-k
  const recover=widEase(k,impact+Math.min(15,(span-impact)*.36),span)
  const load=(swing||slam||dash||howl)?
    widEase(k,0,impact*.61)*(1-widEase(k,impact-15,impact+1)):0
  const swingAngle=swing?-widSweepYaw(k+52-impact):0
  const strike=(swing||slam||dash||howl)?widEase(k,impact-19,impact)*(1-recover):0
  const call=howl?widRise(k,impact-24,impact+1,span-4):0
  const rush=dash?widEase(k,impact-30,impact-19)*(1-widEase(k,impact+5,span)):0
  const origin=act==="surface"?k:370
  const rise=widEase(origin,32,179),crest=widRise(origin,145,179,218)
  const greeting=widRise(origin,224,255,304)
  const grief=act==="rage"?k:-2
  const split=act==="rage"?widEase(k,97,121):a.phase===2?1:0
  const crouch=widRise(grief,0,60,117)
  const burst=widRise(grief,92,118,167)
  const recoil=widRise(grief,121,192,266)
  const struggle=act==="drained"?
    widEase(k,0,16)*(1-widEase(k,Math.max(30,a.span-42),Math.max(68,a.span))):0
  const yank=act==="drained"?widRise(k,0,9,38):0
  const loss=act==="drown"?k:act==="bind"?169:-1
  const bow=widRise(loss,0,34,72),rear=widRise(loss,39,78,119)
  const collapse=widEase(loss,85,132),chin=widEase(loss,133,169)
  const sink=widEase(loss,172,262)
  const brace=act==="bind"?widEase(k,0,71):0
  const inhale=act==="bind"?widRise(k,16,56,123):0
  const still=1-.91*chin+.34*brace
  const breath=still*Math.sin(t*(1.73+.37*split))
  const speed=Math.hypot(a.vx,a.vz)
  const walk=widClamp(speed/1.82)*(1-rush)
  const stride=1.86,gait=a.step*(2*Math.PI/stride)
  const wind=widSpin(r.back,widV(1.59-a.vx,0,-a.vz))
  const pitchWind=widClamp(-.059*wind.z,-.46,.46)
  const bankWind=widClamp(.068*wind.x,-.43,.43)
  const sway=walk*Math.sin(gait)
  const sinkY=-5.85*(1-rise)-6.04*sink
  const down=.12*split+.42*crouch+.257*recoil+.607*struggle+.25*yank+
    .219*bow+1.05*collapse-.138*inhale-.18*rear-.179*burst-.169*crest
  const compression=(swing?.17*strike+.085*load:slam?.331*strike-.115*load:
    dash?.39*rush+.178*load:howl?.273*load-.122*call:0)
  const altitude=1.57+sinkY-down-compression+.025*breath+.043*walk*Math.cos(gait*2)
  const hip=widV(.062*sway+.019*Math.sin(1.3*t)*still-.105*collapse-(swing?.17*strike:0),altitude,
                 -.136*rush-.082*strike-.097*collapse)
  const swivel=swing?-.71*widEase(k,0,31)+2.05*widEase(k,impact-12,impact+12)-1.34*recover:
    slam?-.296*load+.21*strike:dash?-.226*load+.14*strike:0
  const yaw=.036*Math.sin(1.278*t)*still+.069*sway+swivel-.31*crouch+.32*burst+
    .096*struggle+.141*collapse
  const pitch=-.056-.071*split-.057*walk+.015*breath-.18*(1-rise)+.102*crest+
    .162*greeting-.254*crouch+.259*burst-.087*recoil-.334*struggle-.117*yank-
    .131*bow+.241*rear-.372*collapse+.15*inhale+.043*brace+
    (swing?-.166*strike-.062*load:slam?.125*load-.327*strike:
      dash?-.311*rush-.181*load:howl?-.257*load+.265*call:0)
  const roll=.038*sway+.012*Math.sin(2.07*t)*still+.116*crouch-.129*burst-
    .072*struggle+.138*collapse+(swing?.059*load-.109*strike:slam?.133*load:0)
  const pelvis=widFrame(hip,widTurn(.21*yaw-.092*sway,.018*breath+.038*collapse,.24*roll))
  const chest=widFrame(hip,widTurn(yaw,pitch,roll))
  return {t,k,impact,span,until,swing,slam,howl,dash,load,call,rush,swivel,greeting,split,
    swingAngle,strike,recover,rise,crest,origin,grief,crouch,burst,recoil,struggle,yank,
    loss,bow,rear,collapse,chin,sink,brace,inhale,still,breath,speed,walk,stride,gait,
    pitchWind,bankWind,sway,sinkY,altitude,hip,yaw,pitch,roll,pelvis,chest}
}
type WidMotion=ReturnType<typeof widMotion>

function widCarapace(r:WidRig,m:WidMotion){
  widWrite(r,600,m.pelvis)
  widWrite(r,601,m.chest)
  widWrite(r,602,m.chest)

  const pull=.278*m.struggle+.163*m.yank+.095*m.split+.048*m.burst
  const beat=(.014+.009*m.split)*m.still*Math.sin(m.t*6.37)
  const heart=widMounted(m.chest,widV(.014*m.breath,1.48-.189*m.struggle+beat*.38,
    -.536-pull-beat),widTurn(.053*m.breath,-.108*m.struggle,.086*m.breath))
  widWrite(r,603,heart)
  const hinge=1.36*m.split+.313*m.burst+.69*m.struggle+.47*m.yank+.176*m.call
  for(const s of [-1,1]){
    const flap=widPivot(m.chest,widV(s*.488,1.518,-.211),
      widTurn(-s*(hinge+.019*m.breath),-.32*m.split,s*(.184*m.split+.164*m.burst)))
    const broken=widPivot(m.chest,widV(s*.34,.816,-.037),
      widTurn(s*(.19*m.split+.28*m.burst),.46*m.split,
              -s*(1.106*m.split+.317*m.burst+.053*m.breath*m.split)))
    widWrite(r,s<0?604:605,flap)
    widWrite(r,s<0?606:607,broken)
  }
  // The apron can fold behind her hips when she sinks to her knees.
  const tuck=widClamp((1.371-m.altitude+m.sinkY)*1.21,0,1.27)
  const apron=widFrame(widAt(m.pelvis,widV(0,.299,-.562)),
    widTurn(-.034*m.sway,.035*m.breath+m.pitchWind*.63-tuck,
            m.bankWind*.36+.052*m.sway))
  widWrite(r,608,apron)
  return widAt(heart,widV(0,.001,-.242))
}

function widPortrait(r:WidRig,m:WidMotion){
  const centre=widAt(m.chest,widV(0,2.58,-.26))
  const aim=widLocal(r,r.a.aim)
  const d=widSub(aim,centre)
  const flat=Math.hypot(d.x,d.z)
  const targetYaw=widClamp(Math.atan2(-d.x,Math.max(.5,-d.z)),-.49,.49)
  const targetPitch=widClamp(Math.atan2(d.y+(aim.y<.34?1.14:0),Math.max(flat,2.1)),-.51,.112)
  const attention=m.rise*(1-.82*m.chin)*(1-.91*m.call)*(1-.86*m.greeting)
  const wail=.52*m.greeting+.76*m.call+.69*m.burst+.32*m.rear+.21*m.yank
  const pitch=m.pitch+widClamp((targetPitch-m.pitch)*attention,-.382,.354)
    +.69*wail-.237*m.crouch-.18*m.struggle-.119*m.chin+.162*m.inhale+.028*m.breath
  const yaw=m.yaw+widClamp(targetYaw*attention-m.yaw,-.66,.66)
    +.039*Math.sin(1.05*m.t)*m.still+.162*m.burst
  const bank=m.roll*.38-.058*m.breath+.137*m.struggle-.293*m.chin+.085*m.inhale
  const head=widFrame(centre,widTurn(yaw,pitch,bank))
  for(const i of [610,613,614,615])widWrite(r,i,head)
  const open=.018+.009*m.breath+.118*m.split*m.still+wail+.11*m.struggle+.12*m.chin-.07*m.brace
  const chin=widPivot(head,widV(0,-.116,.018),widRoll(-open))
  widWrite(r,611,chin)
  const closed=widClamp(m.chin-.741*m.brace-.36*m.inhale+.67*(1-m.rise))
  const pupil=widV(.003*targetYaw,.0016*m.breath,.021*closed)
  widWrite(r,612,widMounted(head,pupil,widYaw(0)))
  for(const side of [-1,1]){
    const flutter=.119*Math.sin(m.t*2.7+.61*side)+.049*Math.sin(5.1*m.t+side)
    const veil=widFrame(widAt(head,widV(side*.253,.2,.199)),
      widTurn(yaw*.56,pitch*.44+.66*m.pitchWind+.079*flutter,
              bank*.45+m.bankWind*.48+flutter*.34+.151*side*m.burst))
    widWrite(r,side<0?616:617,veil)
  }
  return widAt(head,widPlus(widV(0,-.003,-.226),pupil))
}

function widTrain(r:WidRig,m:WidMotion){
  widWrite(r,650,m.chest)
  for(const s of [-1,1]){
    const billow=.054*Math.sin(m.t*1.82+1.82*s)+.038*Math.sin(m.t*3.1)
    const fan=.13*m.split+.24*m.burst+.096*m.greeting-.132*m.crouch+
      .093*m.call-.199*m.collapse-.219*(1-m.rise)
    const wing=widPivot(m.chest,widV(s*.24,.836,.513),
      widTurn(.024*m.sway+s*(.206*fan+.13*billow),.16*m.pitchWind+.11*m.strike,
              -s*(fan+.28*billow)))
    widWrite(r,s<0?651:652,wing)
    const sail=widFrame(widAt(wing,widV(s*1.384,1.803,1.371)),
      widTurn(.79*m.yaw+.093*billow,m.pitch*.48+.66*m.pitchWind+billow-.229*m.collapse,
              .71*m.roll+.71*m.bankWind+s*.056*m.split+billow))
    widWrite(r,s<0?653:654,sail)
  }
}

// Alternating tripods. During straight travel the stance displacement is
// the exact inverse of distance travelled. Use the actual planted foot to
// preserve the anchor when the body also turns or the movement key lifts.
function widLegs(r:WidRig,m:WidMotion){
  const v=widSpin(r.back,widV(r.a.vx,0,r.a.vz))
  const stride=widMul(v,m.walk*m.stride/Math.max(.1,m.speed))
  const cycle=r.a.step/m.stride
  for(let i=0;i<6;i++){
    const s=i<3?-1:1,j=i%3,id=630+i*3
    const hip=widAt(m.pelvis,widV(s*(j===1?.60:.56),-.042,j===0?-.35:j===1?.202:.64))
    const phase=(cycle+(i%2)*.5)%1
    const flight=widClamp((phase-.566)/.434)
    const drift=.283-phase+flight*flight*(3-2*flight)
    const lift=m.walk*.342*Math.sin(flight*Math.PI)**2
    const brace=(m.split*.092+m.crouch*.079+.221*m.collapse)
    const home=widV(s*((j===0?1.23:j===1?2.013:1.482)+brace),0,
                    j===0?-1.486:j===1?.139:1.648)
    let ankle=widPlus(home,stride,drift)
    let y=lift
    const toe=r.w.body(id+2)!
    const prev=widLocal(r,toe.position)
    const dx=prev.x-ankle.x,dz=prev.z-ankle.z
    const gap=Math.hypot(dx,dz)
    if(Math.abs(prev.y)<1.17&&gap<1.46&&m.sinkY>-.01&&m.rush<.07){
      if(flight===0||m.walk<.026){
        const off=Math.max(0,prev.y-.14-widGround(r,prev.x,prev.z))
        const stepping=gap>.524&&Math.sin(m.t*12+i*Math.PI)>.077||off>.044&&gap>.153
        if(stepping){
          ankle=widMix(prev,ankle,Math.min(1,.119/Math.max(.001,gap)))
          y=Math.min(.181,off+.061,gap*.42)
        }else{
          ankle=prev
          y=Math.max(0,off-.069)
        }
      }else if(gap>.117){
        ankle=widMix(prev,ankle,Math.min(1,.162/gap))
      }
    }
    const turn=Math.atan2(-home.x,-home.z)
    const frontX=-Math.sin(turn),frontZ=-Math.cos(turn)
    const floor=widGround(r,ankle.x,ankle.z)
    const ahead=widGround(r,ankle.x+frontX*.248,ankle.z+frontZ*.248)
    const aft=widGround(r,ankle.x-frontX*.19,ankle.z-frontZ*.19)
    const tilt=widClamp(Math.atan2(ahead-aft,.438),-.389,.389)
    const clearance=Math.max(floor,ahead-.248*Math.sin(tilt),aft+.19*Math.sin(tilt))
    const goal=widV(ankle.x,clearance+.14+y+m.sinkY+.071*m.rush,ankle.z)
    const pole=widV(s*(j===1?1.1:.897),.81,j===0?-.266:j===1?.081:.642)
    const pair=widHinge(hip,goal,pole,1.21,1.96)
    const plane=widCross(widSub(pair.end,hip),pole)
    const up=widCross(plane,widSub(pair.joint,hip))
    const out=widCross(plane,widSub(pair.end,pair.joint))
    widWrite(r,id,widBone(hip,pair.joint,up))
    widWrite(r,id+1,widBone(pair.joint,pair.end,out))
    widWrite(r,id+2,widFrame(pair.end,widTurn(turn,tilt+.47*y,0)))
  }
}

function widPole(x:number,y:number,z:number,heading:number,pitch:number,roll:number){
  return widFrame(widV(x,y,z),widTurn(-heading,pitch,roll))
}

// Aim from a proposed hand position. Constrain the shaft to the cone
// reachable from the shoulder before solving the two joints of the arm.
function widReach(shoulder:Vec3,guess:Vec3,target:Vec3,roll:number){
  const axis=widSub(target,shoulder),distance=widLen(axis)
  const d=widUnit(axis),length=3.36
  const limit=widClamp((distance*distance+length*length-2.329*2.329)/
    (2*Math.max(distance,.01)*length),-1,1)
  let f=widUnit(widSub(target,guess))
  const c=widDot(f,d)
  if(c<limit)f=widPlus(widMul(d,limit),widUnit(widPlus(f,d,-c)),Math.sqrt(1-limit*limit))
  const heading=Math.atan2(-f.x,-f.z)
  const pitch=Math.atan2(f.y,Math.hypot(f.x,f.z))
  return widFrame(widPlus(target,f,-length),widTurn(heading,pitch,roll))
}

function widWeapon(r:WidRig,m:WidMotion,shoulder:Vec3){
  const a=r.a,k=m.k,impact=m.impact
  const rest=widPole(1.717+.051*m.sway,m.altitude+.983+.042*m.breath,
    -1.221+.052*m.sway,.457+.034*m.breath,-.673+.048*m.split,.153+.087*m.breath)
  let pole=rest
  if(m.swing){
    const ang=m.swingAngle
    const sx=Math.sin(ang),cz=Math.cos(ang)
    const wind=widPole(1.97,2.978,.21,1.803,.19,.638)
    const edge=widV(5.7*sx,1.03+.179*sx*sx,-5.7*cz)
    const arc=widReach(shoulder,widV(.279+2.17*sx,1.931+.185*sx*sx,-.421-2.07*cz),edge,.152)
    pole=widLerp(rest,wind,widEase(k,0,impact*.61))
    pole=widLerp(pole,arc,widEase(k,impact-20,impact-11))
    const across=widPole(-.903,1.894,-1.496,-1.45,-.237,.173)
    pole=widLerp(pole,across,widEase(k,impact+11,impact+22))
    const drag=widPole(.72,3.349,-.982,-.19,-1.201,.233)
    pole=widLerp(pole,drag,widEase(k,impact+19,impact+37))
    pole=widLerp(pole,rest,widEase(k,impact+35,m.span))
  }else if(m.slam){
    const lift=widPole(1.219,4.611,-.774,.426,1.117,-.663)
    const crest=widPole(.817,4.869,-1.226,.141,.768,-.406)
    const down=widReach(shoulder,widV(.334,1.771,-1.698),
      widV(0,widGround(r,0,-4.5)+.011,-4.5),-.048)
    pole=widLerp(rest,lift,widEase(k,0,impact*.597))
    pole=widLerp(pole,crest,widEase(k,impact*.62,impact-15))
    const drop=widClamp((k-impact+16)/16)
    pole=widLerp(pole,down,drop*drop)
    pole=widLerp(pole,widPole(.967,2.348,-1.804,.073,-.566,.113),
      widEase(k,impact+11,impact+38))
    pole=widLerp(pole,rest,widEase(k,impact+29,m.span))
  }else if(m.howl){
    const draw=widPole(1.171,3.232,-1.137,.079,-1.106,.371)
    const thrown=widPole(2.536,3.571,-.711,1.137,-.277,.773)
    pole=widLerp(rest,draw,widEase(k,0,impact*.71))
    pole=widLerp(pole,thrown,widEase(k,impact-20,impact+4))
    pole=widLerp(pole,rest,widEase(k,impact+17,m.span))
  }else if(m.dash){
    const crouched=widPole(1.958,2.104,-1.236,1.33,-.295,.476)
    const blow=widReach(shoulder,widV(.386,1.469,-1.133),widV(0,1.076,-4.39),-.13)
    pole=widLerp(rest,crouched,widEase(k,0,impact-23))
    const thrust=widEase(k,impact-25,impact-2)
    pole=widLerp(pole,blow,thrust)
    pole=widFrame(widPlus(pole.p,widV(.25,-.2,-.77),Math.sin(Math.PI*thrust)),pole.q)
    pole=widLerp(pole,widPole(-.068,1.88,-1.754,-.804,-.337,.018),
      widEase(k,impact+2,impact+21))
    pole=widLerp(pole,rest,widEase(k,impact+19,m.span))
  }else if(a.act==="surface"){
    const lift=widPole(1.439,m.altitude+1.476,-.814,.372,-.998,.311)
    pole=widLerp(lift,rest,widEase(k,114,201))
    pole=widLerp(pole,widPole(2.157,3.473,-.795,1.213,-.241,.771),m.greeting)
  }else if(a.act==="rage"){
    pole=widLerp(rest,widPole(1.612,1.972,-.971,.547,-.533,.189),m.crouch)
    pole=widLerp(pole,widPole(2.289,4.107,-.215,1.478,.118,.817),m.burst)
    pole=widLerp(pole,widPole(1.172,1.689,-1.532,.324,-.471,.127),m.recoil)
  }else if(a.act==="drained"){
    pole=widLerp(rest,widPole(1.267,1.214,-1.783,.967,-.307,.087),m.struggle)
  }else if(m.loss>=0){
    pole=widLerp(rest,widPole(1.416,2.131,-1.376,.098,-.591,.171),m.bow)
    pole=widLerp(pole,widPole(2.116,3.721,-.131,1.156,-.238,.912),m.rear)
    const kneel=widPole(1.446,.616+m.sinkY,-1.091,.967,-.176,.063)
    pole=widLerp(pole,kneel,m.collapse)
  }
  // An interruption can arrive at any point in an attack. Ease out of the
  // actual last grip and blade angle while the cancelled attack is harmless.
  if((a.act==="drained"||a.act==="rage"||a.act==="drown")&&k<11){
    const old=r.w.body(623)!
    if(Math.abs(old.position.y-a.p.y)<8){
      const before=widFrame(widLocal(r,old.position),widQ(r.back,old.rotation))
      pole=widLerp(before,pole,1/(11-k))
    }
  }
  return pole
}

function widArm(r:WidRig,m:WidMotion,id:number,start:Vec3,end:Vec3,side:number){
  const pole=side>0?widV(.93,-.33,1.07):widV(-.66,-.41,.63)
  const limb=widHinge(start,end,pole,1.18,1.345)
  const plane=widCross(widSub(limb.end,start),pole)
  const pauldron=widPlus(widCross(widSub(limb.joint,start),plane),plane,-side*1.173)
  const outside=widPlus(widCross(plane,widSub(limb.end,limb.joint)),plane,-side*1.362)
  widWrite(r,id,widBone(start,limb.joint,pauldron))
  widWrite(r,id+1,widBone(limb.joint,limb.end,outside))
  const sleeve=widFrame(limb.joint,widTurn(.368*m.yaw,
    m.pitchWind-.06-.141*m.strike-.136*m.rush,
    m.bankWind+.042*Math.sin(3.43*m.t+side)+side*(.128+.168*m.strike)))
  widWrite(r,id+4,sleeve)
  return limb.end
}

function widArms(r:WidRig,m:WidMotion,core:Vec3){
  const start=widAt(m.chest,widV(.73,1.91,-.054))
  const desired=widWeapon(r,m,start)
  const socket=widSpin(desired.q,widV(.165,.042,.005))
  const wrist=widArm(r,m,620,start,widPlus(desired.p,socket),1)
  const pole=widFrame(widSub(wrist,socket),desired.q)
  widWrite(r,622,pole)
  widWrite(r,623,pole)

  // A second, distinct tell for each blow. The crusher braces during a
  // charge, shields her eyes before the cry and rips open the valve in rage.
  const shoulder=widAt(m.chest,widV(-.73,1.91,-.054))
  let p=widV(-1.526+.081*m.sway,m.altitude+.537+.043*m.breath,-1.327)
  let direction=widV(-.277,-.777,-.913)
  let spread=.246+.086*m.breath+.21*m.split
  if(m.swing){
    p=widMix(p,widV(-1.653,2.836,-1.67),m.load)
    p=widMix(p,widV(-1.982,3.788,-.063),m.strike)
    direction=widMix(direction,widV(-.581,.162,-.65),m.strike)
    spread+=.31*m.load
  }else if(m.slam){
    p=widMix(p,widV(-.84,3.564,-1.448),m.load)
    p=widMix(p,widV(-1.643,1.179,-1.824),m.strike)
    direction=widMix(direction,widV(.24,.912,-.183),m.load)
    spread+=.34*m.load
  }else if(m.howl||r.a.act==="rage"||r.a.act==="drained"){
    const cross=widClamp(m.load+m.crouch+m.struggle)
    const recoil=widClamp(m.call+m.burst)
    p=widMix(p,widPlus(core,widV(-.751,.07,-.19)),cross)
    p=widMix(p,widV(-2.358,3.641,-.427),recoil)
    direction=widMix(direction,widV(.614,m.howl?.872:.268,-.259),cross)
    direction=widMix(direction,widV(-.89,.731,-.184),recoil)
    spread+=.427*recoil-.121*cross
  }else if(m.dash){
    p=widMix(p,widV(-1.636,1.767,.117),m.load)
    p=widMix(p,widV(-.853,1.558,-1.861),m.rush)
    direction=widMix(direction,widV(-.265,-.251,-1),m.rush)
    spread+=.339*m.rush
  }else if(m.loss>=0){
    p=widMix(p,widV(-2.046,3.802,-.331),m.rear)
    p=widMix(p,widV(-1.276,.897+m.sinkY+.084*m.inhale,-1.447),m.collapse)
    direction=widMix(direction,widV(-.02,-.88,-.549),m.collapse)
    spread+=.319*m.rear-.219*m.collapse+.146*m.brace
  }else if(r.a.act==="surface"){
    p=widMix(p,widV(-2.146,3.417,-.842),m.greeting)
    direction=widMix(direction,widV(-.883,.564,-.218),m.greeting)
    spread+=.219*m.greeting
  }
  const end=widArm(r,m,625,shoulder,p,-1)
  const atRest=widUnit(widV(-.277,-.777,-.913))
  const target=widUnit(direction),axis=widCross(atRest,target)
  const dot=widDot(atRest,target),s=1/Math.sqrt(2+2*dot)
  const turn={x:axis.x*s,y:axis.y*s,z:axis.z*s,w:(1+dot)*s}
  const palm=widFrame(end,widQ(turn,widBone(end,widPlus(end,atRest),widV(-.16,.038,-1)).q))
  widWrite(r,627,palm)
  widWrite(r,628,widPivot(palm,widV(.115,.219,0),widBank(-spread)))
  return {tip:widAt(pole,widV(0,0,-3.36)),hand:pole.p}
}

function widPose(w:World,actor:WidActor,floor:FloorAt):WidPose{
  const base=widFrame(actor.p,widYaw(actor.yaw))
  const rig:WidRig={w,a:actor,base,back:widYaw(-actor.yaw),floor}
  const motion=widMotion(rig)
  const core=widCarapace(rig,motion)
  const eyes=widPortrait(rig,motion)
  widTrain(rig,motion)
  widLegs(rig,motion)
  const weapon=widArms(rig,motion,core)
  return {eyes:widAt(base,eyes),core:widAt(base,core),
          hand:widAt(base,weapon.hand),tip:widAt(base,weapon.tip)}
}
