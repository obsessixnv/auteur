// Saltwake movement, costume articulation and contact points.
// A performer is posed once per simulation tick. The blade segment exported
// to the combat rules is the same segment the sculpted edge travels over.
interface CastActor {
  id:number
  kind:'diver'|'thrall'|'warden'|'pike'|'ora'
  x:number
  y:number
  z:number
  yaw:number
  vx:number
  vz:number
  gait:number
  gaitScale?:number
  action:string
  t:number
  phase:number
  lean:number
  speed:number
  target?:Vec3
  ground?:(x:number,z:number)=>number
}

interface CastFrame {
  grip:Vec3
  tip:Vec3
  chain:Vec3
  seated?:Vec3
  head:Vec3
  chest:Vec3
  offhand:Vec3
}

const castScale = {diver:1,thrall:.96,warden:1.12,pike:1.095,ora:1.465}
const castSteel = {diver:1.165,thrall:1.022,warden:1.038,pike:2.145,ora:1.555}
const castTau=6.283185307179586
const castOrigin={x:0,y:0,z:0}

function castLimit(x:number,l:number=0,h:number=1):number {
  return Math.max(l,Math.min(x,h))
}
function castEase(a:number,b:number,x:number):number {
  const t=castLimit((x-a)/(b-a))
  return t*t*(3-2*t)
}
function castLerp(x:number,y:number,t:number):number {return x+t*(y-x)}
function castMix(a:Vec3,b:Vec3,t:number):Vec3 {
  return {x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t,z:a.z+(b.z-a.z)*t}
}
function castAdd(a:Vec3,b:Vec3,k:number=1):Vec3 {return {x:a.x+k*b.x,y:a.y+k*b.y,z:a.z+k*b.z}}
function castSub(a:Vec3,b:Vec3):Vec3 {return {x:a.x-b.x,y:a.y-b.y,z:a.z-b.z}}
function castMul(a:Vec3,k:number):Vec3 {return {x:a.x*k,y:a.y*k,z:a.z*k}}
function castDot(a:Vec3,b:Vec3):number {return a.x*b.x+a.y*b.y+a.z*b.z}
function castLen(a:Vec3):number {return Math.sqrt(castDot(a,a))}
function castUnit(a:Vec3):Vec3 {return castMul(a,1/Math.max(.0000001,castLen(a)))}
function castCross(a:Vec3,b:Vec3):Vec3 {
  return {x:a.y*b.z-a.z*b.y,y:a.z*b.x-a.x*b.z,z:a.x*b.y-a.y*b.x}
}
// For authoring poses, positive depth means ahead.
function castMark(x:number,y:number,forward:number):Vec3 {return {x,y,z:-forward}}
function castSwing(a:Quat,b:Quat):Quat {
  return {x:a.x*b.w+a.w*b.x+a.y*b.z-a.z*b.y,
    y:a.y*b.w+a.w*b.y+a.z*b.x-a.x*b.z,
    z:a.z*b.w+a.w*b.z+a.x*b.y-a.y*b.x,
    w:a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z}
}
function castTurn(q:Quat,v:Vec3):Vec3 {
  const a=castCross(q,v)
  return castAdd(castAdd(v,a,2*q.w),castCross(q,a),2)
}
function castAngles(yaw:number,pitch:number=0,roll:number=0):Quat {
  const x=Math.sin(pitch*.5),y=Math.sin(-yaw*.5),z=Math.sin(roll*.5)
  const a=Math.cos(pitch*.5),b=Math.cos(yaw*.5),c=Math.cos(roll*.5)
  return {x:x*b*c+y*a*z,y:y*a*c-x*b*z,z:a*b*z-y*x*c,w:a*b*c+y*x*z}
}
// Convert a right handed orientation to a unit quaternion. Select the most
// accurately determined component, including at a full shoulder reversal.
function castBasis(x:Vec3,y:Vec3,z:Vec3):Quat {
  const t=x.x+y.y+z.z
  if (t>0) {
    const n=Math.sqrt(1+t)*2
    return {x:(y.z-z.y)/n,y:(z.x-x.z)/n,z:(x.y-y.x)/n,w:n*.25}
  }
  if (x.x>=y.y&&x.x>=z.z) {
    const n=Math.sqrt(1+x.x-y.y-z.z)*2
    return {x:n*.25,y:(x.y+y.x)/n,z:(x.z+z.x)/n,w:(y.z-z.y)/n}
  }
  if (y.y>=z.z) {
    const n=Math.sqrt(1-x.x+y.y-z.z)*2
    return {x:(x.y+y.x)/n,y:n*.25,z:(y.z+z.y)/n,w:(z.x-x.z)/n}
  }
  const n=Math.sqrt(1-x.x-y.y+z.z)*2
  return {x:(x.z+z.x)/n,y:(y.z+z.y)/n,z:n*.25,w:(x.y-y.x)/n}
}

function castBlendQ(a:Quat,b:Quat,t:number):Quat {
  const d=castDot(a,b)+a.w*b.w
  const p=1-t,q=d>=0?t:-t
  const x=p*a.x+q*b.x,y=p*a.y+q*b.y,z=p*a.z+q*b.z,w=p*a.w+q*b.w
  const n=1/Math.sqrt(x*x+y*y+z*z+w*w)
  return {x:x*n,y:y*n,z:z*n,w:w*n}
}

// Parallel transport of the elbow plane over the shoulder's reach sphere.
// A fixed elbow guide flips when a hand crosses it in a low backswing.
function castElbow(side:number,shoulder:Vec3,goal:Vec3,spin:number):Vec3 {
  const ref=castUnit(castMark(.36*side,-.585,.665))
  const guide=castMark(side*(.76+spin),-.779,-.731)
  const tangent=castAdd(guide,ref,-castDot(guide,ref))
  const axis=castUnit(castSub(goal,shoulder))
  return castAdd(tangent,castAdd(ref,axis),-castDot(tangent,axis)/Math.max(.0001,1+castDot(ref,axis)))
}

function castDown(top:Vec3,bottom:Vec3,axis:Vec3):Quat {
  const y=castUnit(castSub(top,bottom))
  let z=castCross(axis,y)
  if (castDot(z,z)<.00001) {
    z=castCross(Math.abs(y.x)<.7?castMark(1,0,0):castMark(0,0,-1),y)
  }
  z=castUnit(z)
  return castBasis(castCross(y,z),y,z)
}

interface CastLimb {
  bend:Vec3
  end:Vec3
  near:Quat
  far:Quat
}
// Solve a two-link chain against a preferred plane. Cap extension just
// short of straight and choose a fallback plane at a vertical singularity.
function castJoint(root:Vec3,target:Vec3,pole:Vec3,a:number,b:number,leg:boolean,bed:number=0):CastLimb {
  let axis=castSub(target,root)
  let d=castLen(axis)
  if (d<.000001) {
    axis=castMark(0,-1,0)
    d=.001
  } else axis=castMul(axis,1/d)
  d=castLimit(d,leg?.258:.164,a+b-.002)
  const u=(d*d+a*a-b*b)/(2*d)
  const v=Math.sqrt(Math.max(0,a*a-u*u))
  let normal=castCross(pole,axis)
  if (castDot(normal,normal)<.00001) {
    normal=castCross(Math.abs(axis.x)<.6?castMark(1,0,0):castMark(0,1,0),axis)
  }
  normal=castUnit(normal)
  const hub=castAdd(root,axis,u)
  let radial=castCross(axis,normal)
  if(bed>0&&hub.y+radial.y*v<bed&&Math.abs(axis.y)<.999) {
    // When the back hits the ground, slide a trapped elbow outward on
    // its circular locus. Neither link changes length as it finds a rest.
    const flat=castUnit({x:-axis.z,y:0,z:axis.x})
    const lift=castCross(flat,axis)
    const b=castLimit((bed-hub.y)/(v*lift.y),-1,1)
    radial=castAdd(castMul(lift,b),flat,Math.sqrt(1-b*b)*(castDot(flat,radial)<0?-1:1))
    normal=castCross(radial,axis)
  }
  const bend=castAdd(hub,radial,v)
  const end=castAdd(root,axis,d)
  const lateral=leg?castMul(normal,-1):normal
  return {bend,end,near:castDown(root,bend,lateral),far:castDown(bend,end,lateral)}
}

interface CastFoot {
  x:number
  y:number
  f:number
  yaw:number
  pitch:number
  roll:number
}

// Reduce the step length at walking speed, so a creeping foot can plant
// without sliding while the upper body continues to advance.
function castStrideScale(kind:CastActor['kind'],speed:number):number {
  return .53+.47*castEase(1.37,3.55,speed/castScale[kind])
}

// Plant, toe-off, fold behind and reach. Integrating travelled distance
// divided by gaitScale keeps the player's steps aligned to footfall cues.
function castStep(side:number,cycle:number,dx:number,df:number,run:number,walk:number,step:number):CastFoot {
  const p=(cycle+(side===1?.5:0))%1
  const slow=castLimit((1-step)/.47)
  const stance=.401+.164*slow-.103*run
  const extent=1.16*stance*step
  let drift=extent-2.32*step*p
  let lift=0,pitch=0
  if (p>stance) {
    const u=(p-stance)/(1-stance)
    const blend=u*u*(3-2*u)
    drift=extent*(2*blend-1)-2.32*step*(1-stance)*u*(1-u)*(1-2*u)
    lift=(.185+.181*run-.119*slow)*Math.pow(Math.sin(Math.PI*u),1.22)*(1.36-.89*u)
    pitch=-(.55+.6*run-.279*slow)*Math.sin(Math.PI*u)*(1-castEase(.29,.83,u))
    pitch+=.19*castEase(.55,.89,u)
  } else {
    pitch=.19*(1-castEase(0,.27,p/stance))
  }
  return {
    x:castLerp(side*.156,side*(.111+.048*Math.abs(dx))+dx*drift,walk),
    y:walk*lift,
    f:castLerp(-side*.107,.034+df*drift,walk),
    pitch:walk*pitch,roll:0,
    yaw:side*(.23-.13*walk)+.295*dx*walk
  }
}

// Monotone cubic interpolation through anticipation, accent and recovery.
// A repeated ordinate holds its exact value until the next moving key.
function castKeys(t:number,keys:number[][]):number[] {
  let k=0
  const end=keys.length-1
  while(k<end-1&&t>keys[k+1][0]) k++
  const a=keys[k],b=keys[k+1]
  const l=keys[Math.max(0,k-1)],r=keys[Math.min(end,k+2)]
  const dt=b[0]-a[0],x=castLimit((t-a[0])/dt)
  const arr:number[]=[]
  for(let i=1;i<a.length;i++){
    const d=b[i]-a[i]
    const before=(a[i]-l[i])*dt/Math.max(.0001,a[0]-l[0])
    const after=(r[i]-b[i])*dt/Math.max(.0001,r[0]-b[0])
    const m1=d*before>0?2*before*d/(before+d):0
    const m2=d*after>0?2*after*d/(after+d):0
    arr.push(a[i]+d*x*x*(3-2*x)+m1*x*(1-x)*(1-x)-m2*x*x*(1-x))
  }
  return arr
}

interface CastMotion {
  hipX:number
  hipY:number
  hipF:number
  twist:number
  bow:number
  tilt:number
  glance:number
  nod:number
  right:Vec3
  left:Vec3
  yaw:number
  pitch:number
  roll:number
  guard:number
  guardLift:number
  guardCant:number
  rt:CastFoot
  lt:CastFoot
  dress:number
  lead:number
  kneel:number
  fall:number
  brace:number
  charge:number
  splay:number
  aim:number
  elbow:number
}

function castRest(a:CastActor,time:number,cycle:number,dx:number,df:number,walk:number,run:number):CastMotion {
  const step=a.gaitScale===undefined?1:castLimit(a.gaitScale,.53,1)
  const weightShift=Math.cos((cycle-.13)*castTau)*walk
  const stride=-Math.cos((cycle+.083)*castTau)*walk*(.053+.922*df)*(.57+.43*step)
  const drive=Math.sin((cycle-.148)*castTau)*walk*(.46+.54*step)
  const weight=Math.cos((cycle-.126)*castTau*2)*walk
  const breath=Math.sin(time*2.52)
  const ora=a.kind==='ora',pike=a.kind==='pike',warden=a.kind==='warden',thrall=a.kind==='thrall'
  const rush=ora&&a.phase===2
  const sway=walk*(.29+.17*run)
  const guard=warden?-.025:-.33
  let twist=.188+.196*stride-.10*a.lean
  let bow=-.079+breath*.017-(.136+.16*run)*walk
  let tilt=-.044-.063*weightShift-.167*a.lean
  let right=castMark(.344+.046*run,.936+.033*breath+.067*walk-.067*drive,.203-.216*stride)
  let left=castMark(-.344,.965+.025*breath+.103*walk+.091*drive,.322+.246*stride)
  let yaw=.56+.056*drive+.164*run,pitch=-.546+breath*.029-.079*drive+.171*walk
  let roll=.29-.31*stride
  if (thrall) {
    bow-=.19
    twist+=.26
    tilt+=.079
    right=castMark(.362,1.103+.04*breath+.09*walk,.067-.23*stride)
    left=castMark(-.47,.906+.06*breath-.108*drive,.38+.21*stride)
    yaw=.91
    pitch=.347+.065*breath-.17*stride
    roll=-.764
  } else if (warden) {
    right=castMark(.395,1.033+.028*breath-.057*drive,.113-.19*stride)
    left=castMark(-.135-.013*breath,1.082+.023*breath-.022*drive,.38+.061*stride)
    yaw=.636
    pitch=.93+.113*breath-.108*drive
    roll=.14
    twist+=.073
  } else if (pike) {
    right=castMark(.315,.983+.024*breath-.084*drive,-.04-.114*stride)
    yaw=-.435+.062*stride
    pitch=.58+.021*breath-.077*drive
    roll=.105
    twist+=.416
    bow-=.071
  } else if (ora) {
    twist-=.146
    bow+=.109
    tilt+=.022
    right=castMark(.405,1.054+.031*breath+.035*drive,.078-.173*stride)
    left=castMark(-.397-.05*breath,1.006+.044*breath+.074*drive,.195+.162*stride)
    yaw=.746+.068*breath
    pitch=-.495+.05*breath-.033*drive
    roll=.28
    if(rush) {
      bow-=.154
      left=castMark(-.543,1.34+.055*breath,.42)
      pitch=.85-.081*drive
      roll=-.85
    }
  }
  return {
    hipX:-.038*weightShift+.04*a.lean,
    hipY:.924+.008*breath-.025*weight+.006*walk-.022*run-(thrall?.064:0),
    hipF:.011+.038*walk,
    twist,bow,tilt,glance:.068*Math.sin(time*1.41)-.28*a.lean+.05*breath,
    nod:-.046+.036*breath-.035*walk+.04*run,
    right,left,yaw,pitch,roll,
    guard,guardLift:warden?.046+.02*breath:.04,guardCant:warden?.044+.06*stride:.16,
    rt:castStep(1,cycle,dx,df,run,walk,step),lt:castStep(-1,cycle,dx,df,run,walk,step),
    dress:.079+.68*sway+.27*run-.086*drive,lead:.019+.024*weight,
    kneel:0,fall:0,brace:0,charge:0,splay:0,aim:0,elbow:0
  }
}

// Each attack score controls the body and hands as a single gesture.
// Columns are time, pelvis height and lead, torso turn, bow and tilt,
// right hand XYZ (Z forward), blade turn, lift and cant, then left hand.
function castScore(m:CastMotion,t:number,k:number,keys:number[][]):void {
  const p=castKeys(t,keys)
  m.hipY=castLerp(m.hipY,p[0],k)
  m.hipF=castLerp(m.hipF,p[1],k)
  m.twist=castLerp(m.twist,p[2],k)
  m.bow=castLerp(m.bow,p[3],k)
  m.tilt=castLerp(m.tilt,p[4],k)
  m.right=castMix(m.right,castMark(p[5],p[6],p[7]),k)
  m.yaw=castLerp(m.yaw,p[8],k)
  m.pitch=castLerp(m.pitch,p[9],k)
  m.roll=castLerp(m.roll,p[10],k)
  if(p.length>11) m.left=castMix(m.left,castMark(p[11],p[12],p[13]),k)
}

// Advance one planted foot while the back leg takes the weight, then
// transfer into the strike and release the back heel.
function castPlant(m:CastMotion,t:number,k:number,centre:number,amount:number,side:number):void {
  const fore=side===1?m.rt:m.lt
  const back=side===1?m.lt:m.rt
  const lift=castLimit((t-centre+.31)/.257)
  const planted=castEase(0,1,lift)
  const drive=castEase(centre-.17,centre+.04,t)
  const high=Math.sin(lift*Math.PI)
  fore.f=castLerp(fore.f,amount*(.12+.27*planted),k)
  fore.x=castLerp(fore.x,.188*side,k)
  fore.y=castLerp(fore.y,.112*high,k)
  fore.pitch=castLerp(fore.pitch,.132*high,k)
  back.f=castLerp(back.f,-amount*(.204-.078*drive),k)
  back.x=castLerp(back.x,-.194*side,k)
  back.y=castLerp(back.y,.061*drive,k)
  back.pitch=castLerp(back.pitch,-.37*drive,k)
  back.yaw=castLerp(back.yaw,-.351*side,k)
  m.hipX+=k*side*amount*(drive-.45)*.13
  m.dress+=.38*k*drive
}

function castFight(a:CastActor,m:CastMotion):void {
  const name=a.action,t=castLimit(a.t)
  const pike=a.kind==='pike',warden=a.kind==='warden',ora=a.kind==='ora',thrall=a.kind==='thrall'
  const k=castEase(0,.204,t)*(1-castEase(.757,1,t))
  if(name==='light1'||name==='cut'||(name==='sweep'&&ora)) {
    castPlant(m,t,k,.47,thrall?1.14:.96,1)
    castScore(m,t,k,[
      [.17,.901,-.052,.765,-.094,.177,.677,1.395,-.086,1.872,.574,-1.185,-.321,1.24,.473],
      [.289,.847,-.057,1.032,-.135,.221,.759,1.438,-.185,2.284,.357,-1.392,-.264,1.217,.47],
      [.352,.831,.013,.59,-.163,.09,.766,1.356,.155,1.683,.187,-1.36,-.318,1.171,.435],
      [.47,.82,.16,-.512,-.215,-.097,.142,1.175,.913,-.071,-.125,-1.254,-.462,.948,-.121],
      [.602,.784,.168,-1.13,-.31,-.23,-.514,.94,.47,-1.589,-.364,-1.298,-.331,.924,-.272],
      [.693,.809,.14,-1.189,-.276,-.198,-.61,.91,.351,-1.883,-.38,-1.231,-.382,.986,-.189],
      [.807,.862,.088,-.719,-.164,-.14,-.217,.89,.438,-.811,-.57,-1.09,-.342,1.19,.186]
    ])
    if(ora) {
      m.pitch-=.045*k
      m.left=castAdd(m.left,castMark(-.126,.165,0),k)
    }
    if(thrall) {
      m.hipY-=.041*k
      m.bow-=.064*k
    }
    m.glance=-k*.48*castEase(.32,.68,t)
    m.elbow=.37*k
  } else if(name==='light2') {
    castPlant(m,t,k,.47,.984,-1)
    castScore(m,t,k,[
      [.17,.835,-.03,-.925,-.191,-.093,-.54,.87,.389,-1.674,-.382,1.031,-.418,1.407,-.03],
      [.303,.769,.002,-1.063,-.274,-.258,-.598,.75,.202,-1.976,-.282,1.047,-.382,1.477,-.156],
      [.358,.763,.06,-1.01,-.262,-.201,-.393,.839,.528,-1.432,-.186,1.194,-.48,1.498,-.141],
      [.47,.855,.168,-.494,-.172,.003,.081,1.083,.912,.012,.026,1.085,-.408,1.421,.11],
      [.604,.903,.147,.604,-.033,.143,.774,1.487,.299,1.414,.237,1.194,-.151,1.208,.448],
      [.692,.915,.137,.941,-.052,.121,.684,1.552,-.064,1.846,.446,1.063,-.169,1.067,.479],
      [.811,.889,.083,.695,-.058,.061,.649,1.34,.04,1.498,.061,.908,-.216,1.061,.42]
    ])
    m.glance=k*.39*castEase(.36,.63,t)
    m.elbow=.438*k
  } else if(name==='heavy'||name==='strike'||name==='light3') {
    const fast=name==='light3'
    // The short finisher compresses the wind-up. The edge still crosses
    // chest height at .47, just as on both preceding cuts.
    const u=fast?(t<.47?t*.6/.47:.6+(t-.47)*.4/.53):t
    const weight=castEase(0,.25,u)*(1-castEase(.806,1,u))
    castPlant(m,u,weight,.6,fast?.952:1.174,1)
    castScore(m,u,weight,[
      [.231,.817,-.075,.549,-.221,-.066,.478,1.295,.28,.84,.231,.183,-.404,1.163,.35],
      [.393,.906,-.106,.394,.156,.148,.346,1.913,-.09,.206,1.79,-.077,-.223,1.605,.172],
      [.49,.927,-.084,.238,.245,.144,.187,1.998,-.245,-.052,2.284,.014,-.183,1.778,-.07],
      [.531,.899,-.01,.026,.092,.13,.14,1.988,.211,-.108,1.489,-.027,-.17,1.663,.302],
      [.60,.771,.193,-.375,-.348,-.092,.078,1.24,.954,-.052,-.217,.018,-.226,1.163,.642],
      [.67,.665,.208,-.468,-.616,-.169,.119,.581,.944,-.014,-.469,.092,-.198,.692,.589],
      [.729,.66,.197,-.493,-.577,-.136,.16,.58,.924,.073,-.451,.114,-.197,.636,.593],
      [.842,.796,.122,-.286,-.307,-.121,.376,.799,.621,.411,-.633,.107,-.254,.866,.361]
    ])
    if(warden) {
      m.left=castMix(m.left,castMark(-.482,1.06,-.023),weight)
      m.guard=castLerp(m.guard,-1.07,weight)
      m.guardCant=castLerp(m.guardCant,-.298,weight)
    } else if(ora) {
      m.pitch+=.152*weight*castEase(.593,.671,u)
      m.left=castMix(m.left,castMark(-.575,1.49-.55*castEase(.49,.65,u),.12),weight)
    } else {
      m.brace=weight*castEase(.19,.378,u)*(1-castEase(.742,.864,u))
    }
    m.elbow=-.133*weight
    m.nod=castLerp(m.nod,.147-.47*castEase(.472,.678,u),weight)
    m.dress+=.32*weight*castEase(.482,.673,u)
  } else if(name==='lunge'||name==='thrust') {
    castPlant(m,t,k,.47,1.239,-1)
    if(pike) {
      castScore(m,t,k,[
        [.166,.838,-.048,.731,-.147,.036,.307,.973,-.204,-.309,.274,-.465],
        [.294,.748,-.117,.897,-.311,.092,.274,1.059,-.57,-.15,.053,-.531],
        [.353,.765,-.084,.698,-.243,.046,.258,1.108,-.389,-.129,.026,-.668],
        [.47,.744,.246,-.091,-.413,-.118,.114,1.136,.637,-.054,-.032,-.772],
        [.558,.725,.252,-.049,-.422,-.148,.09,1.106,.651,-.061,-.028,-.765],
        [.746,.782,.025,.597,-.319,.008,.347,.969,-.137,-.28,.116,-.162],
        [.818,.835,0,.736,-.225,.074,.305,.922,-.226,-.27,.263,-.104]
      ])
    } else {
      castScore(m,t,k,[
        [.163,.852,-.035,.488,-.168,.041,.403,1.036,-.006,.275,.05,-.384,-.25,1.122,.435],
        [.294,.774,-.106,.863,-.314,.116,.383,.977,-.374,-.049,.016,-.83,-.219,1.23,.687],
        [.35,.756,-.018,.635,-.292,.087,.378,1.127,-.065,.032,-.01,-.937,-.417,1.12,.684],
        [.468,.721,.241,-.572,-.377,-.139,.134,1.082,1.081,-.09,-.034,-1.411,-.599,.953,-.247],
        [.552,.718,.251,-.651,-.369,-.113,.089,1.062,1.053,-.097,.014,-1.314,-.563,.908,-.314],
        [.736,.779,.102,-.207,-.258,-.164,.286,1.034,.671,.12,-.219,-.833,-.368,.981,.212],
        [.847,.867,.064,.043,-.196,-.099,.398,1.041,.409,.304,-.358,-.461,-.41,1.073,.241]
      ])
    }
    m.glance=-.103*k
    m.elbow=.1*k
  } else if(name==='sweep'&&pike){
    castPlant(m,t,k,.47,1.028,-1)
    castScore(m,t,k,[
      [.188,.839,-.048,.255,-.219,.079,.208,.942,-.04,-.889,.484,-.161],
      [.294,.807,-.062,-.409,-.283,-.044,.283,1.046,.381,-1.91,.123,.316],
      [.358,.792,-.012,-.482,-.306,-.076,.273,.973,.446,-1.423,.059,.565],
      [.47,.742,.192,.329,-.264,.062,.133,.845,.318,-.079,-.04,1.026],
      [.602,.794,.156,1.416,-.146,.178,.125,1.086,-.111,1.382,.083,1.335],
      [.699,.812,.087,1.587,-.151,.14,.123,1.145,-.223,1.728,.23,1.44],
      [.843,.866,.034,.788,-.208,.108,.186,1.071,-.104,.263,.335,.63]
    ])
    m.glance=.32*k*castEase(.35,.67,t)
  } else if(name==='bash') {
    castPlant(m,t,k,.47,1.267,-1)
    castScore(m,t,k,[
      [.187,.872,-.021,.031,-.169,-.022,.395,.955,.169,.951,.757,.106,-.184,1.145,.327],
      [.308,.746,-.086,-.234,-.201,-.129,.377,.991,.47,.722,.561,.067,-.212,1.093,.188],
      [.366,.77,.037,.026,-.206,-.08,.477,.889,.06,1.066,.32,.022,-.164,1.099,.394],
      [.469,.739,.289,.583,-.411,.029,.394,.877,-.301,1.648,-.269,.013,-.012,1.087,1.182],
      [.583,.761,.281,.545,-.402,.047,.439,.905,-.297,1.497,-.253,.017,-.014,1.063,1.148],
      [.753,.819,.061,.074,-.228,-.013,.475,.932,.05,1.03,.236,.04,-.249,1.088,.294],
      [.862,.894,.004,.119,-.164,-.016,.428,.96,.073,.751,.598,.096,-.184,1.101,.259]
    ])
    m.guard=castLerp(m.guard,.066,k)
    m.guardLift=castLerp(m.guardLift,-.026,k)
    m.guardCant=castLerp(m.guardCant,-.06,k)
  }
}

function castRitual(a:CastActor,m:CastMotion,time:number):void {
  const t=castLimit(a.t),name=a.action
  const k=castEase(0,.19,t)*(1-castEase(.746,1,t))
  if(name==='chain') {
    castPlant(m,t,k,.35,.98,-1)
    castScore(m,t,k,[
      [.123,.849,-.04,-.378,-.19,-.014,.547,1.016,.433,.595,-.502,.498,-.459,1.319,.005],
      [.219,.788,-.069,-.562,-.243,-.149,.393,.885,.693,.542,-.559,.844,-.636,1.568,-.113],
      [.263,.787,-.01,-.371,-.226,-.083,.439,.903,.533,.741,-.514,.747,-.55,1.533,.205],
      [.32,.784,.157,.674,-.283,.164,.447,.83,-.167,1.446,-.461,.479,-.157,1.291,.917],
      [.405,.75,.154,.659,-.301,.178,.404,.784,-.297,1.67,-.432,.421,-.135,1.227,.903],
      [.63,.843,.117,.452,-.209,.094,.481,.907,-.213,1.479,-.481,.349,-.172,1.25,.871],
      [.698,.829,.077,.358,-.124,.077,.477,.919,-.103,1.304,-.412,.323,-.235,1.328,.716],
      [.774,.713,-.12,-.397,.189,-.109,.432,.857,.373,.956,-.429,.46,-.452,1.074,.12],
      [.859,.811,-.086,-.241,.108,-.046,.456,.877,.282,.899,-.499,.398,-.431,.968,.016]
    ])
    m.aim=castEase(.24,.32,t)*(1-castEase(.667,.771,t))
    m.nod=castLerp(m.nod,.079,k)
    m.dress+=k*.31*castEase(.28,.431,t)
  } else if(name==='heal'||name==='use') {
    castScore(m,t,k,[
      [.167,.856,-.021,.416,-.331,.09,.42,.899,.09,.936,-.519,.383,-.259,.991,.094],
      [.253,.853,.028,.226,-.253,.048,.436,.93,.151,.848,-.602,.576,-.242,1.054,.143],
      [.404,.875,.023,.13,-.113,.036,.394,.906,.14,.787,-.582,.614,-.218,1.344,.384],
      [.477,.907,.014,.078,-.056,.017,.399,.901,.129,.824,-.621,.558,-.092,1.536,.284],
      [.683,.918,-.027,.001,.009,.014,.387,.964,.016,.839,-.59,.48,-.063,1.603,.184],
      [.792,.891,-.002,.049,-.069,.037,.421,.939,.116,.829,-.546,.46,-.159,1.303,.363],
      [.888,.883,.01,.126,-.081,.016,.403,.966,.151,.766,-.531,.409,-.25,1.008,.224]
    ])
    if(name==='heal'){
      m.nod+=-.283*k+.557*castEase(.425,.644,t)*(1-castEase(.693,.86,t))
      m.charge=castEase(.15,.295,t)*(1-castEase(.8,.937,t))
      m.glance=-.297*k
    } else {
      const haul=castEase(.409,.623,t)
      m.left=castMix(m.left,castMark(-.153,1.349-.573*haul,.793-.425*haul),k)
      m.twist+=k*(.4-.743*haul)
      m.hipY-=k*.143*haul
      m.hipF+=k*(.093-.151*haul)
      m.bow-=k*.079
      m.nod=-.207*k
    }
  } else if(name==='call'){
    castPlant(m,t,k,.58,.985,-1)
    castScore(m,t,k,[
      [.163,.822,.013,-.139,-.283,-.061,.375,1.037,.154,.848,-.552,.14,-.452,.797,.271],
      [.313,.912,-.027,.173,-.084,-.139,.421,1.111,.047,.883,-.48,.117,-.643,1.238,.389],
      [.484,.934,-.041,.291,.094,-.119,.464,1.095,-.121,1.137,-.447,.024,-.415,1.789,.524],
      [.657,.93,-.068,.413,.18,-.087,.371,1.072,-.14,1.337,-.415,.093,-.272,2.009,.231],
      [.705,.943,-.053,.452,.21,-.092,.389,1.031,-.179,1.427,-.381,.133,-.203,2.083,.076],
      [.765,.655,.139,.529,-.575,.126,.495,.774,-.081,1.451,-.366,.099,-.145,.479,.891],
      [.822,.668,.143,.536,-.643,.134,.509,.769,-.098,1.589,-.414,.114,-.186,.321,.768],
      [.912,.79,.069,.365,-.321,.061,.449,.91,.163,1.165,-.405,.267,-.318,.777,.617]
    ])
    m.nod=castLerp(m.nod,.413-.77*castEase(.677,.791,t),k)
    m.glance=-.31*k
    m.charge=k
    m.splay=.719*k
    m.dress+=k*(.142+.093*Math.sin(time*8.15))
  } else if(name==='rage') {
    const open=castEase(.32,.561,t)
    const flare=castEase(.31,.482,t)*(1-castEase(.73,.989,t))
    castScore(m,t,k,[
      [.13,.791,.028,-.26,-.429,-.045,.327,.874,.489,.628,-.376,.482,-.147,1.231,.485],
      [.29,.702,.025,-.318,-.613,-.1,.19,.542,.543,.284,-.263,.063,.029,1.024,.619],
      [.367,.701,.013,-.286,-.59,-.064,.193,.559,.522,.271,-.28,.098,.067,.974,.622],
      [.477,.944,-.07,.066,.235,.034,.698,1.686,.026,1.58,.743,-.641,-.774,1.629,.032],
      [.598,.93,-.107,-.034,.35,.055,.397,1.973,-.136,1.96,1.147,-.058,-.52,1.872,-.113],
      [.734,.931,-.096,-.064,.323,.063,.423,1.921,-.118,1.87,1.189,-.099,-.592,1.896,-.082],
      [.856,.874,.014,-.01,-.017,.043,.55,1.277,-.108,1.601,.364,-.403,-.694,1.412,.025]
    ])
    m.charge=flare
    m.nod=castLerp(m.nod,-.48+.969*open,k)
    m.dress+=.588*flare
    m.splay=flare
  }
}

function castFate(a:CastActor,m:CastMotion,time:number,dx:number,df:number):void {
  const name=a.action,t=castLimit(a.t)
  const ora=a.kind==='ora',warden=a.kind==='warden',pike=a.kind==='pike'
  if(name==='dodge') {
    // Drop into a bell-diver's low passing step. The leading knee opens
    // toward travel even while locked to an opponent off the movement axis.
    const k=castEase(0,.204,t)*(1-castEase(.716,1,t))
    const airborne=castEase(.111,.293,t)*(1-castEase(.496,.694,t))
    const reach=castEase(.152,.46,t)
    const side=dx>.1?1:-1
    const front=side===1?m.rt:m.lt
    const back=side===1?m.lt:m.rt
    const spread=.087+.323*reach
    front.x=castLerp(front.x,.142*side+dx*spread,k)
    front.f=castLerp(front.f,df*spread,k)
    front.y=castLerp(front.y,.103*airborne,k)
    front.pitch=castLerp(front.pitch,.15*airborne,k)
    back.x=castLerp(back.x,-.142*side-dx*spread,k)
    back.f=castLerp(back.f,-df*spread,k)
    back.y=castLerp(back.y,.147*airborne,k)
    back.pitch=castLerp(back.pitch,-.641*airborne,k)
    m.hipY=castLerp(m.hipY,.604+.119*airborne,k)
    m.hipF=castLerp(m.hipF,.145*df,k)
    m.hipX=castLerp(m.hipX,.133*dx,k)
    m.bow=castLerp(m.bow,-.679-.25*df,k)
    m.tilt=castLerp(m.tilt,-dx*.61+.09,k)
    m.twist=castLerp(m.twist,.586+.224*dx,k)
    m.nod=castLerp(m.nod,-.264,k)
    m.right=castMix(m.right,castMark(.534,.654-.121*dx,-.233-.161*df),k)
    m.left=castMix(m.left,castMark(-.352+.376*dx,.39+.128*dx,.173+.521*df),k)
    m.yaw=castLerp(m.yaw,1.773+.407*df,k)
    m.pitch=castLerp(m.pitch,-.237+.163*airborne,k)
    m.roll=castLerp(m.roll,.899,k)
    m.dress+=.866*airborne
    m.lead+=.235*k
  } else if(name==='hurt'||name==='broken'||name==='torn') {
    const broken=name==='broken',torn=name==='torn'
    const k=castEase(0,broken||torn?.094:.219,t)*(1-castEase(broken||torn?.694:.294,1,t))
    const knock=castEase(0,.11,t)*(1-castEase(.159,.41,t))
    const slump=broken?castEase(.051,.342,t):0
    m.hipY=castLerp(m.hipY,.816-.148*slump,k)
    m.hipF=castLerp(m.hipF,-.113+.197*slump,k)
    m.hipX=castLerp(m.hipX,torn?-.123:.058,k)
    m.twist=castLerp(m.twist,torn?-.872:-.251-.327*knock,k)
    m.bow=castLerp(m.bow,.121+.213*knock-.988*slump,k)
    m.tilt=castLerp(m.tilt,torn?.389:-.138-.083*knock,k)
    m.nod=castLerp(m.nod,.231+.198*knock-.878*slump,k)
    m.glance=castLerp(m.glance,-.41,k)
    m.right=castMix(m.right,castMark(.576-.214*slump,.928+.211*knock-.418*slump,.172+.396*slump),k)
    m.left=castMix(m.left,castMark(torn?-.862:-.578+.335*slump,.986+.078*knock-.627*slump,torn?-.249:.073+.666*slump),k)
    if(warden&&broken) m.left=castMix(m.left,castMark(-.575,.709,.139),slump*k)
    m.guard=castLerp(m.guard,-1.622,k)
    m.guardLift=castLerp(m.guardLift,-.315,k)
    m.guardCant=castLerp(m.guardCant,-.527,k)
    m.yaw=castLerp(m.yaw,pike?-.405:1.021+.293*knock,k)
    m.pitch=castLerp(m.pitch,pike?.436:-.442+.438*knock+.209*slump,k)
    m.roll=castLerp(m.roll,.765,k)
    m.lt.f=castLerp(m.lt.f,.174,k)
    m.lt.x=castLerp(m.lt.x,-.338,k)
    m.rt.f=castLerp(m.rt.f,-.268,k)
    m.rt.x=castLerp(m.rt.x,.237,k)
    m.dress+=.171*k+.183*knock
  } else if(name==='kneel'||name==='rise') {
    const rise=name==='rise'
    const progress=rise?1-t:t
    const sink=rise?castEase(.153,.732,progress):castEase(.152,.632,progress)
    const bow=castEase(.291,.844,progress)
    const stoop=castEase(.18,.585,progress)*(1-castEase(.653,.964,progress))
    const k=castEase(.019,.459,progress)
    m.kneel=sink
    m.hipY=castLerp(m.hipY,.515+.007*Math.sin(time*1.39),sink)
    m.hipF=castLerp(m.hipF,.061+.052*stoop,sink)
    m.hipX=castLerp(m.hipX,ora?.021:.073,sink)
    m.twist=castLerp(m.twist,ora?-.115:.259,k)
    m.bow=castLerp(m.bow,ora?-.423:-.593,bow)-.266*stoop
    m.tilt=castLerp(m.tilt,.038,bow)
    m.nod=castLerp(m.nod,(ora?-.726:-.638)+.037*Math.sin(time*1.61),castEase(.369,.86,progress))
    m.glance=castLerp(m.glance,-.164,k)
    m.right=castMix(m.right,castMark(.417,.466+.494*(1-sink),.458),k)
    m.left=castMix(m.left,castMark(-.312,ora?.433+.512*(1-sink):.228+.61*(1-sink),.609),k)
    m.yaw=castLerp(m.yaw,ora?.879:.338,k)
    m.pitch=castLerp(m.pitch,ora?-.192:-.303,k)
    m.roll=castLerp(m.roll,1.435,k)
    m.rt.f=castLerp(m.rt.f,-.298,sink)
    m.rt.x=castLerp(m.rt.x,.205,sink)
    m.rt.pitch=castLerp(m.rt.pitch,-1.075,sink)
    m.lt.f=castLerp(m.lt.f,ora?-.315:.398,sink)
    m.lt.x=castLerp(m.lt.x,-.196,sink)
    m.lt.pitch=castLerp(m.lt.pitch,ora?-1.068:.02,sink)
    m.dress+=.378*sink
  } else if(name==='dead'){
    // A hit first sweeps the weight back. The legs give, the hands fall
    // after the shoulders, and the head follows with a separate rebound.
    // The Warden rolls his shield clear and the Pike falls along the haft.
    const thrall=a.kind==='thrall'
    const drop=castEase(.054,thrall?.498:warden?.624:.562,t)
    const turn=castEase(.097,thrall?.592:warden?.708:.659,t)
    const k=castEase(0,.162,t)
    const open=castEase(.019,.409,t)
    const grip=castEase(.156,.443,t)
    const land=thrall?.566:warden?.691:.636
    const thud=castEase(land-.066,land,t)*(1-castEase(land,land+.12,t))
    const settle=castEase(land-.351,land+.039,t)
    const rest=castEase(land-.132,land+.12,t)
    const glance=thrall?-.752:pike?.63:warden?.422:-.493
    const angle=thrall?.434:pike?-.397:warden?.134:-.241
    m.fall=turn
    m.hipY=castLerp(m.hipY,warden?.196:thrall?.159:pike?.195:.221,drop)+.021*thud
    m.hipX=castLerp(m.hipX,thrall?-.144:pike?.092:warden?-.025:.037,k)
    m.hipF=castLerp(m.hipF,warden?-.347:thrall?-.371:-.295,drop)-.119*k*(1-drop)
    m.twist=castLerp(m.twist,-.388+(angle+.388)*turn,k)
    m.bow=castLerp(m.bow,.19+(thrall?1.311:warden?1.441:pike?1.361:1.415)*turn-.088*thud,k)
    m.tilt=castLerp(m.tilt,-.173+(.173+(thrall?.209:pike?-.164:warden?.131:-.043))*turn,k)
    m.nod=castLerp(m.nod,.438+1.074*turn-.229*thud,k)
    m.glance=castLerp(m.glance,glance,k)
    const r=thrall?castMark(.433,.067,-.17):pike?castMark(.769,.077,-.39):
      warden?castMark(.552,.155,-.473):castMark(.577,.083,-.568)
    const l=thrall?castMark(-.208,.389,-.531):pike?castMark(-.521,.096,-.839):
      warden?castMark(-.711,.14,-.664):castMark(-.372,.094,-.979)
    const first=castMark(.472,1.08,-.222)
    const stop=castMark(warden?-.526:-.392,1.092,warden?-.211:.142)
    m.right=castMix(m.right,castMix(first,r,settle),open)
    m.left=castMix(m.left,castMix(stop,l,settle),warden?castEase(.003,.149,t):open)
    m.guard=castLerp(m.guard,-1.178+.723*turn,k)
    m.guardLift=castLerp(m.guardLift,.259+.961*turn,k)
    m.guardCant=castLerp(m.guard,.384-.519*turn,k)
    m.yaw=castLerp(m.yaw,pike?-.393+3.256*grip:thrall?1.269:warden?1.796:1.034,k)
    m.pitch=castLerp(m.pitch,(pike?.367+.901*castEase(0,.179,t)*(1-castEase(.259,.563,t)):.312)*(1-settle)+(warden?.042:thrall?-.037:-.011),k)
    m.roll=castLerp(m.roll,1.494,turn)
    m.lt.f=castLerp(m.lt.f,thrall?.295:pike?.493:warden?.269:.471,drop)
    m.lt.x=castLerp(m.lt.x,thrall?-.121:pike?-.149:warden?-.324:-.268,drop)
    m.lt.pitch=castLerp(m.lt.pitch,thrall?.53:warden?.861:1.326,turn)
    m.lt.yaw=castLerp(m.lt.yaw,thrall?-.769:-.388,turn)
    m.rt.f=castLerp(m.rt.f,thrall?.374:pike?.129:warden?.445:.302,drop)
    m.rt.x=castLerp(m.rt.x,thrall?.16:pike?.488:warden?.216:.428,drop)
    m.rt.pitch=castLerp(m.rt.pitch,pike?.468:1.296,turn)
    m.rt.yaw=castLerp(m.rt.yaw,pike?1.071:.564,turn)
    m.rt.roll=castLerp(m.rt.roll,pike?-.848:thrall?-.527:-.102,rest)
    m.lt.roll=castLerp(m.lt.roll,thrall?.78:warden?.436:.121,rest)
    m.dress+=.436*drop

  }
}

function castAnkle(a:CastActor,foot:CastFoot,q:Quat,s:number):Vec3 {
  const here=castMark(foot.x,0,foot.f)
  let rise=0,grade=0
  if(a.ground) {
    const v=castTurn(q,here)
    const x=a.x+s*v.x,z=a.z+s*v.z
    rise=castLimit((a.ground(x,z)-a.y)/s,-.26,.26)
    if(a.kind==='diver'&&foot.y<.103) {
      const dx=Math.sin(a.yaw+foot.yaw)*s,dz=-Math.cos(a.yaw+foot.yaw)*s
      const toe=a.ground(x+.169*dx,z+.169*dz)
      const heel=a.ground(x-.071*dx,z-.071*dz)
      grade=castLimit((toe-heel)/(.24*s),-.482,.482)*(1-castEase(.024,.103,foot.y))
      foot.pitch+=Math.atan(grade)
    }
  }
  // Rotate around the heel or toe, keeping the lowest tread point planted.
  const length=foot.pitch>=Math.atan(grade)?.082:.187
  const c=Math.cos(foot.pitch),d=Math.sin(foot.pitch)
  const lift=(.101*Math.cos(foot.roll)+.068*Math.abs(Math.sin(foot.roll)))*(c+grade*d)+length*Math.abs(d-grade*c)
  return castMark(foot.x,foot.y+rise+lift,foot.f)
}

function castPut(w:World,id:number,pos:Vec3,q:Quat):void {
  const b=w.body(id)
  if (b) {
    b.place(pos.x,pos.y,pos.z)
    b.turn(q.x,q.y,q.z,q.w)
  }
}

// A damped hinge stores angle and angular speed as ordinary world
// values. Replays, checkpoints and skips therefore use the same motion.
function castLag(w:World,name:string,target:number,stiffness:number,damping:number,continuous:boolean):number {
  if(typeof w.value!=="function") return target
  const p=continuous?w.value(name):target
  const velocity=continuous?w.value(name+'v'):0
  const speed=castLimit(velocity+((target-p)*stiffness-damping*velocity)/60,-8.5,8.5)
  const angle=p+speed/60
  w.set(name,angle)
  w.set(name+'v',speed)
  return angle
}

// An interruption may arrive in the middle of any wind-up or follow-through.
// Carry the previous goals forward over the first few ticks, then solve the
// limbs again. This also covers a fatal blow during a posture break. Each
// sampled transform is read from the world before placing the new pose.
function castCarry(w:World,a:CastActor,root:Vec3,inverse:Quat,scale:number):number {
  const name=a.action
  const stop=name==='hurt'?.34:name==='dead'?.146:name==='torn'?.067:
    name==='broken'?.102:name==='kneel'||name==='rage'?.074:0
  if(a.t>=stop||stop===0) return 0
  const hip=w.body(a.id)
  if(!hip||!hip.position||!hip.rotation) return 0
  const old=castMul(castTurn(inverse,castSub(hip.position,root)),1/scale)
  if(Math.abs(old.x)>.694||Math.abs(old.z)>.887||old.y<.103||old.y>1.3) return 0
  return 1-castEase(0,stop,a.t)
}

function castPose(w:World,a:CastActor):CastFrame {
  const scale=castScale[a.kind]
  const origin={x:a.x,y:a.y,z:a.z}
  const angle=castAngles(a.yaw)
  const inverse=castAngles(-a.yaw)
  const world=(v:Vec3):Vec3=>castAdd(origin,castTurn(angle,v),scale)
  const put=(offset:number,v:Vec3,q:Quat):void=>castPut(w,a.id+offset,world(v),castSwing(angle,q))
  const time=w.tick/60+(a.id%307)*.031
  const v=castTurn(inverse,castMark(a.vx,0,-a.vz))
  const speed=Math.sqrt(v.x*v.x+v.z*v.z)
  const dx=speed>.025?v.x/speed:0
  const df=speed>.025?-v.z/speed:1
  const ora=a.kind==='ora',diver=a.kind==='diver',warden=a.kind==='warden',pike=a.kind==='pike'
  const cycle=(Math.abs(a.gait)/(scale*2.32))%1
  const active=a.action==='move'||a.action==='idle'
  const walk=castEase(.025,.35,a.speed)*(active?1:.348)
  const run=castEase(1.47,5.183,a.speed/scale)*(active?1:0)
  const m=castRest(a,time,cycle,dx,df,walk,run)
  if (!active) {
    castFight(a,m)
    castRitual(a,m,time)
    castFate(a,m,time,dx,df)
  }
  const fallen=m.fall
  const carry=active?0:castCarry(w,a,origin,inverse,scale)
  const inherit=(index:number,p:Vec3):Vec3=>{
    if(!carry) return p
    const old=w.body(a.id+index)!.position
    return castMix(p,castMul(castTurn(inverse,castSub(old,origin)),1/scale),carry)
  }
  const unwind=(index:number,q:Quat):Quat=>{
    if(!carry) return q
    return castBlendQ(q,castSwing(inverse,w.body(a.id+index)!.rotation),carry)
  }
  if(carry) {
    const p=inherit(0,castMark(m.hipX,m.hipY,m.hipF))
    m.hipX=p.x
    m.hipY=p.y
    m.hipF=-p.z
    m.right=inherit(11,m.right)
    m.left=inherit(14,m.left)
  }
  const counter=active?.193*walk*df*Math.cos((cycle+.083)*castTau):0
  const hipQ=unwind(0,castAngles(.346*m.twist+counter,(.23+.72*fallen)*m.bow,.354*m.tilt))
  const hipR=castTurn(hipQ,castMark(.101,0,0))
  const ra=inherit(5,castAnkle(a,m.rt,angle,scale)),la=inherit(8,castAnkle(a,m.lt,angle,scale))
  const rbend=castAdd(ra,hipR,-1),lbend=castAdd(la,hipR)
  const rx=rbend.x-m.hipX,rz=rbend.z+m.hipF
  const lx=lbend.x-m.hipX,lz=lbend.z+m.hipF
  const hy=Math.min(m.hipY,
      rbend.y+Math.sqrt(Math.max(.01,.864*.864-rx*rx-rz*rz)),
      lbend.y+Math.sqrt(Math.max(.01,.864*.864-lx*lx-lz*lz)))
  const hip=castMark(m.hipX,hy,m.hipF)
  const down=m.kneel
  const rk=castMark(.171+.25*down,.15+fallen,.962-.675*fallen)
  const lk=castMark(-.171-.25*down,.15+fallen,.962-.675*fallen)
  const rl=castJoint(castAdd(hip,hipR),ra,rk,.44,.429,true)
  const ll=castJoint(castAdd(hip,hipR,-1),la,lk,.44,.429,true)
  const torsoQ=unwind(1,castAngles(m.twist,m.bow,m.tilt))
  const torso=castAdd(hip,castTurn(torsoQ,castMark(0,.114,0)))
  const crown=castAdd(torso,castTurn(torsoQ,castMark(0,.54,.021)))
  const headQ=unwind(2,castAngles(m.glance+.249*m.twist,m.nod+.236*m.bow*(1-fallen),m.tilt*.53))
  const chest=castAdd(torso,castTurn(torsoQ,castMark(0,.286,.031)))
  const center=castAdd(torso,castTurn(torsoQ,castMark(0,.392,.002)))
  const sockets=castTurn(torsoQ,castMark(warden?.228:.204,0,0))
  const shoulderR=castAdd(center,sockets), shoulderL=castAdd(center,sockets,-1)
  put(0,hip,hipQ)
  put(1,torso,torsoQ)
  put(2,crown,headQ)
  put(3,castAdd(hip,hipR),rl.near)
  put(4,rl.bend,rl.far)
  put(5,rl.end,unwind(5,castAngles(m.rt.yaw,m.rt.pitch,m.rt.roll)))
  put(6,castAdd(hip,hipR,-1),ll.near)
  put(7,ll.bend,ll.far)
  put(8,ll.end,unwind(8,castAngles(m.lt.yaw,m.lt.pitch,m.lt.roll)))

  const flight=unwind(11,castAngles(m.yaw,m.pitch,m.roll))
  const blade=castTurn(flight,castMark(0,0,1))
  let hand=m.right
  let left=m.left
  const both=pike?(a.action==='dead'?1-castEase(.047,.339,a.t):1):m.brace
  let distance=-.127
  if(both>0) {
    // A sliding forward grip. Intersect the actual shaft with the sphere
    // of reachable glove positions. If no such grip is available shift
    // the whole tool to keep both wrists seated against it.
    if(pike) {
      const v=castSub(hand,shoulderL)
      const d=castDot(v,blade)
      const room=Math.sqrt(Math.max(0,.676*.676-castDot(v,v)+d*d))
      const ideal=.66-.23*castEase(.27,.473,a.t)*(1-castEase(.569,.754,a.t))
      distance=castLimit(castLerp(ideal,castLen(castSub(left,hand)),carry),Math.max(.165,-d-room),Math.max(.165,-d+room))
    }
    const original=hand
    const other=castAdd(shoulderL,blade,-distance)
    for(let i=0;i<5;i++) {
      let reach=castSub(hand,other)
      if(castDot(reach,reach)>.463761) hand=castAdd(other,castUnit(reach),.681)
      reach=castSub(hand,shoulderR)
      if(castDot(reach,reach)>.463761) hand=castAdd(shoulderR,castUnit(reach),.681)
    }
    hand=castMix(original,hand,both)
  }
  let rPole=castElbow(1,shoulderR,hand,m.elbow)
  if(carry) rPole=castMix(rPole,castMul(castSub(inherit(10,shoulderR),shoulderR),4),carry)
  const armR=castJoint(shoulderR,hand,rPole,.324,.365,false,.079*fallen)
  const grip=armR.end
  if(both>0) {
    left=castMix(left,castAdd(grip,blade,distance),both)
  } else if(m.aim>0) {
    let line=castMark(.081,-.04,1)
    if(a.target) {
      const local=castMul(castTurn(inverse,castSub(a.target,origin)),1/scale)
      line=castSub(local,shoulderL)
    }
    left=castMix(left,castAdd(shoulderL,castUnit(line),.684),m.aim)
  }
  let lPole=castElbow(-1,shoulderL,left,.024)
  if(carry) lPole=castMix(lPole,castMul(castSub(inherit(13,shoulderL),shoulderL),4),carry)
  const armL=castJoint(shoulderL,left,lPole,.324,.365,false,.079*fallen)
  const palm=armL.end
  const guardQ=unwind(14,castAngles(m.guard,m.guardLift,m.guardCant))
  let offQ=warden?guardQ:both>0?castBlendQ(armL.far,flight,both):armL.far
  if(ora&&a.action==='call') {
    const raised=castEase(.285,.469,a.t)*(1-castEase(.704,.79,a.t))
    offQ=castBlendQ(armL.far,castAngles(1.47,2.994,-.151),raised)
  }
  const offhand=warden?castAdd(palm,castTurn(guardQ,castMark(0,0,.136))):palm
  const chain=castAdd(armL.bend,castTurn(armL.far,castMark(-.069,-.397,.012)))
  put(9,shoulderR,armR.near)
  put(10,armR.bend,armR.far)
  put(11,grip,flight)
  put(12,shoulderL,armL.near)
  put(13,armL.bend,armL.far)
  put(14,palm,offQ)
  const across=castTurn(torsoQ,castMark(1,0,0))
  const baseR=castAdd(shoulderR,castTurn(torsoQ,castMark(.095,-.298,0)))
  const baseL=castAdd(shoulderL,castTurn(torsoQ,castMark(-.095,-.298,0)))
  put(15,shoulderR,castDown(shoulderR,castMix(baseR,armR.bend,.436),across))
  put(16,shoulderL,castDown(shoulderL,castMix(baseL,armL.bend,.436),across))

  // Long cut panels trail through a broad arc. Shorter upper folds have
  // a quicker response. They move about overlapping seams at the waist.
  const key='cast_'+a.id+'_'
  const dressed=diver||ora
  const hasState=dressed&&typeof w.value==="function"
  const jointed=hasState&&w.value(key+'time')===w.tick-1
  const delta=jointed?a.yaw-w.value(key+'heading'):0
  const turning=castLimit(Math.atan2(Math.sin(delta),Math.cos(delta)),-.41,.41)
  if(hasState) {
    w.set(key+'time',w.tick)
    w.set(key+'heading',a.yaw)
  }
  for(let side=-1;side<=1;side+=2) {
    const id=side===1?17:19
    const code=key+(side===1?'r':'l')
    const wave=time*3.871+side*1.236+cycle*castTau
    const flutter=(.049+.069*walk)*Math.sin(wave)+.038*Math.sin(time*2.067)
    const wind=.042*Math.cos(a.yaw)+.019*Math.sin(a.yaw)
    const sway=.123*a.lean-.252*dx*walk-.109*m.twist+side*(.033+.031*walk)+wind+.49*turning
    const drape=.119+m.dress+flutter+.057*walk
    const trail=dressed?castLag(w,code+'p',drape,121,13.8,jointed):drape
    const plumb=dressed?castLag(w,code+'b',sway,154,14.4,jointed):sway
    const hook=castAdd(torso,castTurn(torsoQ,castMark(.097*side,.074,ora?-.218:diver?-.215:-.126)))
    const capQ=castAngles(.68*m.twist,-.39*trail-.68*drape-.121+flutter-.941*fallen,.626*sway)

    put(id,hook.y<.069*fallen?castMark(hook.x,.069*fallen,-hook.z):hook,capQ)
    if(dressed) {
      const pin=castAdd(torso,castTurn(torsoQ,castMark(.093*side,.056,ora?-.203:-.169)))
      const heel=castMark(pin.x,Math.max(pin.y,.08),-pin.z)
      const length=ora?.902:side===1?.762:.852
      const floorAngle=Math.acos(castLimit((heel.y-.091)/length,-.024,1))
      const hemPitch=Math.max(floorAngle,trail-.012+flutter*.618)
      const hemQ=castAngles(.447*m.twist-.051*side*walk,
        -hemPitch,plumb+.031*Math.sin(wave-.71))
      put(id+1,heel,hemQ)
    }
  }
  if(diver){
    const hook=castAdd(hip,castTurn(hipQ,castMark(-.188,.02,.081)))
    const bottle=castMix(hook,castAdd(palm,castMark(-.009,.033,.055)),m.charge)
    const drink=castEase(.445,.611,a.t)*(1-castEase(.666,.793,a.t))
    put(21,bottle,castAngles(-.171,-.117+1.723*m.charge*drink,.084-.886*m.charge))
  }
  if(ora) {
    const fury=a.action==='rage'?castEase(.303,.613,a.t):(a.phase===2?1:0)
    put(27,crown,headQ)
    const tab=castAdd(hip,castTurn(hipQ,castMark(0,.061,.142)))
    const sweep=Math.max(.098+walk*(.274+.134*Math.cos(2*cycle*castTau-.83)),
                         Math.acos(castLimit((tab.y-.063)/.813)))
    put(28,tab,castAngles(.232*m.twist,sweep,m.tilt*.183+.033*Math.sin(time*1.963)))
    if(hasState) {
      const pulse=.83+.17*Math.sin(time*6.272)
      const dim=1-.974*Math.max(m.fall,m.kneel)
      w.set(key+'wrath',castLimit(.093+.673*fury*pulse+.421*m.charge)*dim)
      w.set(key+'palm',castLimit(.06+.146*fury+.927*m.charge*pulse)*dim)
    }
    // The broken wheel fans out into six hooked spokes as the sluice gives.
    for(let i=0;i<6;i++) {
      const side=i<3?-1:1
      const part=i%3
      const line=side*(.349+.6981317*part)
      const flex=.091*Math.sin(time*2.91+part*2.1)*fury
      const radius=.226+(.166+.029*Math.sin(time*3.48+part*1.673))*fury+.039*m.splay
      const hinge=castAdd(torso,castTurn(torsoQ,castMark(radius*Math.sin(line),.294+radius*Math.cos(line),-.31)))
      const q=castAngles(.254*fury*side,.106*fury+.087*m.splay,-line+flex-side*(.058+.139*part)*fury)
      put(21+i,hinge,castSwing(torsoQ,q))
    }
  }

  const bash=warden&&a.action==='bash'
  let tip=castAdd(grip,blade,castSteel[a.kind])
  if(bash) tip=castAdd(palm,castTurn(guardQ,castMark(0,.03,.225)))
  return {grip:world(bash?palm:grip),tip:world(tip),chain:world(chain),
    seated:world(castAdd(chain,castTurn(armL.far,castMark(0,-.21,0)))),
    head:world(castAdd(crown,castTurn(headQ,castMark(0,.043,0)))),
    chest:world(chest),offhand:world(offhand)}
}
