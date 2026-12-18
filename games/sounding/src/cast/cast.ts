// Saltwake movement, costume articulation and contact points.
// A performer is posed once per simulation tick. The blade segment exported
// to the combat rules is the same segment the sculpted edge travels over.
interface CastActor {
  id:number
  kind:'diver'|'thrall'|'warden'|'pike'|'ora'|'smith'|'cantor'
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

const castScale = {diver:1,thrall:.96,warden:1.12,pike:1.095,ora:1.465,smith:.96,cantor:1.095}
const castSteel = {diver:1.165,thrall:1.022,warden:1.038,pike:2.145,ora:1.555,smith:1.025,cantor:1.88}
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
// without sliding while the upper body continues to advance. Pass the
// velocity along the actor's right axis when turning or circling a target.
function castStrideScale(kind:CastActor['kind'],speed:number,lateralSpeed:number=0):number {
  const pace=speed/castScale[kind]
  const side=castEase(.18,.991,Math.abs(lateralSpeed)/Math.max(.05,speed))
  const forward=.53+.47*castEase(1.37,3.55,pace)
  const shuffle=.295+.366*castEase(.765,3.399,pace)+.204*castEase(3.47,5.85,pace)
  return castLerp(forward,shuffle,side)
}

// Plant, toe-off, fold behind and reach. Integrating travelled distance
// divided by gaitScale keeps the player's steps aligned to footfall cues.
function castStep(side:number,cycle:number,dx:number,df:number,run:number,walk:number,step:number,pace:number):CastFoot {
  const p=(cycle+(side===1?.5:0))%1
  const slow=1-castEase(1.37,3.55,pace)
  const across=castEase(.18,.991,Math.abs(dx))
  const hurry=castEase(.783,3.29,pace)
  const stance=castLerp(.401+.164*slow-.103*run,.539-.269*hurry-.082*castEase(3.41,5.85,pace),across)
  const extent=1.16*stance*step
  let drift=extent-2.32*step*p
  let lift=0,pitch=0
  if (p>stance) {
    const u=(p-stance)/(1-stance)
    const blend=u*u*(3-2*u)
    const reach=1-.701*across*castEase(0,.122,Math.min(u,1-u))
    drift=extent*(2*blend-1)-2.32*step*(1-stance)*u*(1-u)*(1-2*u)*reach
    lift=(.185+.181*run-.119*slow)*Math.pow(Math.sin(Math.PI*u),1.22)*(1.36-.89*u)
    pitch=-(.55+.6*run-.279*slow)*Math.sin(Math.PI*u)*(1-castEase(.29,.83,u))
    pitch+=.19*castEase(.55,.89,u)
  } else {
    pitch=.19*(1-castEase(0,.27,p/stance))
  }
  // Keep the gathered feet clear of each other without doing the splits
  // on the open half of a sidestep.
  const width=.111+.031*Math.abs(dx)+(.154+.079*hurry-.041*hurry*hurry)*across
  return {
    x:castLerp(side*.156,side*width+dx*drift,walk),
    y:walk*lift*(1-.426*across),
    f:castLerp(-side*.107,.034+df*drift-side*.072*across,walk),
    pitch:walk*pitch*(1-.57*across),roll:0,
    yaw:side*(.23-.13*walk+.104*across)+.191*dx*walk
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
  const step=a.gaitScale===undefined?1:castLimit(a.gaitScale,.295,1)
  const pace=a.speed/castScale[a.kind]
  const weightShift=Math.cos((cycle-.13)*castTau)*walk
  const stride=-Math.cos((cycle+.083)*castTau)*walk*(.053+.922*df)*(.57+.43*step)
  const drive=Math.sin((cycle-.148)*castTau)*walk*(.46+.54*step)
  const weight=Math.cos((cycle-.126)*castTau*2)*walk
  const breath=Math.sin(time*2.52)
  const ora=a.kind==='ora',pike=a.kind==='pike',warden=a.kind==='warden',thrall=a.kind==='thrall'
  const rush=ora&&a.phase===2
  const sway=walk*(.29+.17*run)
  const crouch=walk*castEase(.18,.991,Math.abs(dx))*(.04+.037*castEase(.74,3.24,pace))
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
  } else if(a.kind==='smith') {
    twist=-.145+.189*stride
    bow-=.087
    tilt+=.083
    right=castMark(.172+.041*stride,1.148+.034*breath-.051*drive,.442-.113*stride)
    left=castMark(-.071,.91,.263)
    yaw=.741+.073*drive
    pitch=.761+.079*breath-.047*drive
    roll=-.277+.049*stride
  } else if(a.kind==='cantor') {
    twist=.151+.089*stride
    bow+=.109
    tilt*=.61
    right=castMark(.385,.918+.028*breath+.052*drive,.241-.153*stride)
    left=castMark(-.343,1.163+.043*breath-.068*drive,.462+.161*stride)
    yaw=.437+.079*stride
    pitch=1.363+.037*breath-.059*drive
    roll=-.241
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
    hipY:.924+.008*breath-.025*weight+.006*walk-.022*run-crouch-(thrall?.064:0),
    hipF:.011+.038*walk,
    twist,bow,tilt,glance:.068*Math.sin(time*1.41)-.28*a.lean+.05*breath,
    nod:-.046+.036*breath-.035*walk+.04*run,
    right,left,yaw,pitch,roll,
    guard,guardLift:warden?.046+.02*breath:.04,guardCant:warden?.044+.06*stride:.16,
    rt:castStep(1,cycle,dx,df,run,walk,step,pace),lt:castStep(-1,cycle,dx,df,run,walk,step,pace),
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

// The bellfounder lifts across his chest before committing both arms to a
// downstroke. The short blow instead pulls the pommel into the belly and
// punches with the iron end of the haft, without raising the head.
function castSmith(a:CastActor,m:CastMotion):void {
  const t=castLimit(a.t)
  if(a.action==='strike') {
    const k=castEase(0,.224,t)*(1-castEase(.808,1,t))
    castPlant(m,t,k,.6,1.116,1)
    castScore(m,t,k,[
      [.133,.813,-.041,.286,-.227,.129,.266,.954,.335,1.159,.163,-.512],
      [.253,.751,-.086,.735,-.34,.131,.371,.901,.446,1.537,-.088,-.677],
      [.364,.885,-.083,.478,-.026,.156,.231,1.564,.399,.934,1.023,-.163],
      [.431,.926,-.047,.315,.16,.069,.076,1.91,.132,.592,2.084,-.014],
      [.496,.933,-.124,.222,.241,.066,.042,1.912,.054,.417,2.376,.043],
      [.531,.895,-.016,.055,.092,.084,.073,1.942,.431,.006,1.549,.031],
      [.6,.759,.204,-.431,-.353,-.082,.079,1.207,.948,-.079,-.139,.038],
      [.668,.671,.221,-.583,-.598,-.139,.112,.684,.89,-.055,-.407,.077],
      [.735,.657,.204,-.603,-.577,-.151,.131,.676,.841,.004,-.404,.075],
      [.834,.732,.126,-.362,-.438,-.119,.247,.836,.757,.532,-.382,-.217],
      [.913,.824,.017,.106,-.262,.036,.314,.944,.527,1.113,.039,-.448]
    ])
    m.nod=castLerp(m.nod,.18-.516*castEase(.482,.664,t),k)
    m.elbow=-.187*k
    m.dress+=.178*k*castEase(.45,.672,t)
    m.charge=castEase(.193,.394,t)*(1-castEase(.606,.777,t))
  } else {
    const k=castEase(0,.199,t)*(1-castEase(.785,1,t))
    const lunge=a.action==='lunge'
    castPlant(m,t,k,.47,.953,-1)
    castScore(m,t,k,[
      [.119,.858,-.041,.18,-.171,-.051,.254,1.208,.524,.638,.378,-.49],
      [.245,.776,-.111,-.032,-.166,-.109,.348,1.127,.432,.918,.169,-1.276],
      [.314,.743,-.163,-.119,-.183,-.082,.376,1.057,.401,1.006,.126,-1.476],
      [.372,.737,-.119,-.109,-.188,-.087,.317,1.136,.488,.613,.143,-1.484],
      [.471,.76,.034,-.114,-.143,-.073,.092,1.17,.666,-.077,-.011,-1.473],
      [.545,.779,.039,-.121,-.151,-.044,.096,1.16,.65,-.08,-.013,-1.44],
      [.624,.784,.066,-.113,-.184,-.063,.183,1.044,.627,.418,-.131,-1.369],
      [.747,.768,.01,.089,-.176,-.056,.28,.973,.535,.94,-.229,-1.014],
      [.839,.851,.0,.261,-.124,-.031,.208,1.052,.52,.79,.327,-.697]
    ])
    if(lunge) {
      const extend=castEase(.36,.47,t)*(1-castEase(.556,.709,t))
      m.hipF+=.244*extend
      m.bow-=.172*extend
      m.right=castAdd(m.right,castMark(0,-.055,.327),extend)
    }
    m.nod=castLerp(m.nod,-.058,k)
    m.elbow=.37*k
    m.charge=castEase(.129,.297,t)*(1-castEase(.471,.677,t))
  }
}

// A long intake and a lifted palm warn of the ring. At .76 the ferrule
// meets the floor while the glass remains upright for the wave to follow.
function castHymn(a:CastActor,m:CastMotion):void {
  const t=castLimit(a.t),k=castEase(0,.186,t)*(1-castEase(.846,1,t))
  castPlant(m,t,k,.634,.877,1)
  castScore(m,t,k,[
    [.156,.86,.036,.184,-.332,.079,.367,.881,.338,.287,1.368,.116,-.168,1.013,.418],
    [.269,.837,.013,-.092,-.453,.086,.173,1.121,.402,.055,1.302,.226,-.021,1.334,.461],
    [.354,.891,-.039,-.167,-.154,.025,.338,1.394,.332,1.208,1.302,-.194,-.442,1.473,.55],
    [.487,.928,-.04,.044,.18,.016,.579,1.687,.084,1.612,1.311,-.273,-.577,1.837,.328],
    [.636,.94,-.061,.188,.197,-.037,.459,1.838,.069,1.398,1.379,-.426,-.369,2.014,.281],
    [.692,.944,-.074,.136,.214,-.054,.423,1.894,.052,1.257,1.436,-.249,-.314,2.078,.231],
    [.722,.851,.007,.063,-.016,-.016,.392,1.633,.155,.827,1.452,-.161,-.234,1.962,.288],
    [.76,.654,.117,-.326,-.509,-.086,.432,.59,.463,.298,1.523,-.092,-.552,.929,.463],
    [.786,.637,.13,-.382,-.584,-.074,.432,.59,.463,.298,1.523,-.092,-.633,.62,.42],
    [.855,.699,.114,-.377,-.519,-.073,.431,.594,.457,.311,1.511,-.093,-.584,.679,.45],
    [.941,.836,.026,-.058,-.223,.012,.417,.774,.253,.194,1.396,-.137,-.438,.969,.374]
  ])
  m.nod=castLerp(m.nod,-.293+.74*castEase(.269,.533,t)-.837*castEase(.693,.779,t),k)
  m.glance=-.103*k
  m.charge=castEase(.184,.48,t)*(1-castEase(.777,.951,t))
  m.dress+=.256*m.charge
}

function castFight(a:CastActor,m:CastMotion):void {
  const name=a.action,t=castLimit(a.t)
  const pike=a.kind==='pike'||a.kind==='cantor',warden=a.kind==='warden',ora=a.kind==='ora',thrall=a.kind==='thrall'
  const k=castEase(0,.204,t)*(1-castEase(.757,1,t))
  if(a.kind==='smith'&&(name==='strike'||name==='bash'||name==='lunge')) {
    castSmith(a,m)
  } else if(name==='light1'||name==='cut'||(name==='sweep'&&ora)) {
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
    if(a.kind==='smith') {
      const draw=castEase(.03,.173,t)*(1-castEase(.313,.468,t))
      m.right=castAdd(m.right,castMark(-.186,-.083,.371),draw)
      m.charge=k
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
    m.left=castAdd(m.left,castMark(-.163,.057,.261),castEase(.31,.44,t)*(1-castEase(.606,.728,t)))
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
    const lift=castEase(.228,.389,u)*(1-castEase(.49,.596,u))
    m.right=castAdd(m.right,castMark(warden||ora?0:-.234,-.048,.292),lift)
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
        [.166,.838,-.048,.731,-.147,.036,.421,.953,-.119,-.18,.274,-.465],
        [.294,.748,-.117,.897,-.311,.092,.458,1.059,-.431,-.044,.053,-.531],
        [.353,.765,-.084,.698,-.243,.046,.441,1.108,-.264,-.066,.026,-.668],
        [.47,.744,.246,-.091,-.413,-.118,.237,1.119,.637,-.112,-.032,-.772],
        [.558,.725,.252,-.049,-.422,-.148,.243,1.097,.651,-.114,-.028,-.765],
        [.746,.782,.025,.597,-.319,.008,.457,.969,-.087,-.137,.116,-.162],
        [.818,.835,0,.736,-.225,.074,.418,.922,-.158,-.17,.263,-.104]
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
  } else if(name==='call'&&a.kind==='cantor') {
    castHymn(a,m)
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
  const ora=a.kind==='ora',warden=a.kind==='warden',pike=a.kind==='pike'||a.kind==='cantor'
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
    if(a.kind==='smith') {
      m.right=castMix(m.right,castMark(.133+.151*slump,1.077-.476*slump,.392+.419*slump),k)
    }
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
    const thrall=a.kind==='thrall',smith=a.kind==='smith'
    const diver=a.kind==='diver',cantor=a.kind==='cantor'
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
    // The brass canister, shield straps, coat backs and shoulder plates
    // change where each body comes to rest on its back.
    const support=warden?.224:thrall?.179:cantor?.163:pike?.221:diver?.325:.221
    const recline=thrall?1.311:warden?1.353:cantor?1.173:pike?1.342:diver?1.399:1.415
    m.hipY=castLerp(m.hipY,support,drop)+.021*thud+.02*drop*(1-turn)
    m.hipX=castLerp(m.hipX,thrall?-.144:pike?.092:warden?-.025:.037,k)
    m.hipF=castLerp(m.hipF,warden?-.347:thrall?-.371:-.295,drop)-.119*k*(1-drop)
    m.twist=castLerp(m.twist,-.388+(angle+.388)*turn,k)
    m.bow=castLerp(m.bow,.19+recline*turn-.088*thud,k)
    m.tilt=castLerp(m.tilt,-.173+(.173+(thrall?.209:pike?-.164:warden?.131:-.043))*turn,k)
    m.nod=castLerp(m.nod,.438+1.074*turn-.229*thud,k)
    m.glance=castLerp(m.glance,glance,k)
    const r=thrall?castMark(.429,.049,-.174):pike?castMark(.769,a.kind==='cantor'?.1:.077,-.39):
      warden?castMark(.552,.155,-.473):smith?castMark(.44,.16,-.295):castMark(.577,.083,-.568)
    const l=thrall?castMark(-.208,.389,-.531):pike?castMark(-.521,.096,-.839):
      warden?castMark(-.711,.14,-.664):castMark(-.372,.094,-.979)
    const first=castMark(.472,1.08,-.222)
    const stop=castMark(warden?-.526:-.392,1.092,warden?-.211:.142)
    m.right=castMix(m.right,castMix(first,r,settle),open)
    m.left=castMix(m.left,castMix(stop,l,settle),warden?castEase(.003,.149,t):open)
    m.guard=castLerp(m.guard,-1.178+.723*turn,k)
    m.guardLift=castLerp(m.guardLift,.259+.961*turn,k)
    m.guardCant=castLerp(m.guardCant,.384-.519*turn,k)
    m.yaw=castLerp(m.yaw,pike?-.393+3.256*grip:thrall?1.269:warden?1.796:1.034,k)
    m.pitch=castLerp(m.pitch,(pike?.367+.901*castEase(0,.179,t)*(1-castEase(.259,.563,t)):.312)*(1-settle)+(warden?.042:smith?.019:thrall?-.037:a.kind==='cantor'?.124:-.011),k)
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

function castAnkle(a:CastActor,foot:CastFoot,q:Quat,s:number,heading:number):Vec3 {
  const here=castMark(foot.x,0,foot.f)
  let rise=0,grade=0
  if(a.ground) {
    const v=castTurn(q,here)
    const x=a.x+s*v.x,z=a.z+s*v.z
    rise=castLimit((a.ground(x,z)-a.y)/s,-.26,.26)
    if(a.kind==='diver'&&foot.y<.103) {
      const dx=Math.sin(heading+foot.yaw)*s,dz=-Math.cos(heading+foot.yaw)*s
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
  const stop=name==='hurt'?.53:name==='dead'?.146:name==='torn'?.098:
    name==='broken'?.138:name==='kneel'||name==='rage'?.074:
    name==='light1'||name==='light2'?.288:name==='light3'?.205:
    name==='heavy'||name==='heal'||name==='use'?.146:name==='chain'?.168:name==='dodge'?.289:0
  if(a.t>=stop||stop===0) return 0
  const hip=w.body(a.id)
  if(!hip||!hip.position||!hip.rotation) return 0
  const old=castMul(castTurn(inverse,castSub(hip.position,root)),1/scale)
  if(Math.abs(old.x)>.694||Math.abs(old.z)>.887||old.y<.103||old.y>1.3) return 0
  if(name==='dead'||name==='kneel'||name==='rage') return 1-castEase(0,stop,a.t)
  const u=castLimit(a.t/stop)
  return 1-u*(.48+.52*u)
}

// Final tableau. The actors face one another on the same level,
// with the Keeper 1.65 metres north in her sister's local frame. Both
// actors evaluate the same arc before it is expressed in either armature.
function castAccord(a:CastActor,m:CastMotion,time:number):Quat {
  const t=castLimit(a.t),ora=a.kind==='ora'
  const breathe=Math.sin(time*1.73)*(1-.64*(castEase(.218,.33,t)-castEase(.477,.572,t)))
  const lift=castEase(.381,.538,t)-castEase(.564,.727,t)
  const sigh=castEase(.579,.736,t)
  const hold=castEase(ora?.193:.092,ora?.339:.329,t)*(1-castEase(ora?.767:.748,ora?.932:.964,t))
  const turn=castAngles(.531,.084+.085*lift,-.066-.083*lift)
  const pivot=castMark(-.006+.013*lift,1.116+.052*lift-.022*sigh,.711+.037*lift+.052*sigh)
  // The left gloves are different sizes. These local registration points
  // put the brass knuckles into the open palm with a little leather give.
  const socket=castAdd(pivot,castTurn(turn,ora?castMark(-.023,.0545,.046):castMark(0,-.0465,-.049)))
  if(ora) {
    const look=castEase(.064,.334,t)-castEase(.663,.973,t)
    const reach=castEase(.121,.415,t)-castEase(.72,.963,t)
    m.kneel=1
    m.hipX=.012+.003*reach
    m.hipY=.515+.007*breathe
    m.hipF=.031
    m.rt.f=-.298
    m.rt.x=.205
    m.rt.pitch=-1.075
    m.lt.f=-.315
    m.lt.x=-.196
    m.lt.pitch=-1.068
    m.dress+=.378
    m.twist=-.09-.179*reach
    m.bow=-.393+.211*look-.022*lift+.011*breathe
    m.tilt=.041+.025*lift
    const lower=castEase(.497,.684,t)
    m.glance=.066+.076*reach+.071*lower+.016*lift
    m.nod=-.592+look*(.461-.615*lower)+.014*breathe
    m.right=castMark(.429,.369+.025*look,.117)
    m.yaw=2.717
    m.pitch=-.207
    m.roll=1.378
    const ready=castEase(.063,.251,t)-castEase(.753,.962,t)
    const rest=castMark(-.351-.029*ready,.406+.472*ready,.377+.107*ready)
    const target=castMul(castMark(-socket.x,socket.y,1.65+socket.z),1/castScale.ora)
    // Clear the other thumb before moving sideways on both passes.
    const hover=1-castEase(.29,.38,t)+castEase(.72,.807,t)
    m.left=castMix(rest,castAdd(target,castMark(0,.079*hover,0)),hold)
  } else {
    const offer=castEase(.023,.321,t)-castEase(.731,.943,t)
    const bow=castEase(.48,.641,t)-castEase(.713,.967,t)
    m.hipX=-.031*offer
    m.hipY=.923-.038*offer+.005*breathe
    m.hipF=.011+.043*offer
    m.twist=.052+.108*offer
    m.bow=-.079-.149*offer-.057*bow+.011*breathe
    m.tilt=.012+.02*offer
    m.glance=.014+.018*offer-.038*bow+.022*lift
    m.nod=-.238+.463*offer-.864*bow+.015*lift+.013*breathe
    m.right=castMark(.382,.863-.028*offer,.023-.092*offer)
    m.yaw=2.599
    m.pitch=-.735
    m.roll=.721
    const linger=castEase(.031,.215,t)-castEase(.773,.994,t)
    const rest=castMark(-.307-.019*linger,.892+.079*linger,.247+.042*linger)
    m.left=castMix(rest,socket,hold)
  }
  return ora?castSwing(castAngles(Math.PI),turn):turn
}

function castAccordPalm(a:CastActor,arm:CastLimb,turn:Quat):Quat {
  const t=castLimit(a.t),ora=a.kind==='ora'
  const face=ora?-1:1
  const palm=castBasis(castMark(0,face,0),castMark(0,0,-face),castMark(1,0,0))
  const wrist=ora?castSwing(castAngles(0,-.256),palm):palm
  const k=castEase(ora?.061:.073,ora?.31:.28,t)*(1-castEase(.795,.982,t))
  const q=castBlendQ(arm.far,castSwing(turn,wrist),k)
  return castWrist(arm,q)
}

function castWrist(arm:CastLimb,q:Quat):Quat {
  // Rotate each forearm about its own shaft. This tucks the harpoon
  // barrel below the diver's glove and lets Ora's fingers settle on it.
  const up=castTurn(q,castMark(1,0,0))
  const along=castDot(up,castTurn(arm.far,castMark(1,0,0)))
  const across=castDot(up,castTurn(arm.far,castMark(0,0,-1)))
  arm.far=castSwing(arm.far,castAngles(.939*Math.atan2(across,along)))
  return q
}

// The same keyed arc drives the two lever bodies and the glove. Positive
// rotation about X brings the handle down towards the diver, who is
// standing 1.068 m behind and .275 m right of the machine's centreline.
function castSluiceAngle(t:number):number {
  return castKeys(t,[
    [0,0],[.302,0],[.443,.058],[.582,.315],[.711,.846],[.753,.936],
    [.791,.895],[.837,.906],[1,.906]
  ])[0]
}

function castSluice(a:CastActor,m:CastMotion):Quat {
  const t=castLimit(a.t)
  const reach=castEase(.006,.176,t)-castEase(.753,.984,t)
  const load=castEase(.168,.364,t)-castEase(.448,.706,t)
  const haul=castEase(.343,.741,t)-castEase(.808,1.063,t)
  const catchBar=castEase(.648,.765,t)-castEase(.781,.949,t)
  m.hipX=.012-.063*reach+.059*haul
  m.hipY=.912+.026*reach-.033*load-.125*haul
  m.hipF=.011+.061*reach+.013*load-.174*haul
  m.twist=.104+.437*reach-.262*haul
  m.bow=-.127-.148*reach-.095*load+.216*haul-.074*catchBar
  m.tilt=-.017-.107*reach+.08*haul
  m.glance=-.269-.054*reach-.167*haul
  m.nod=-.126+.285*reach-.443*haul
  m.right=castMark(.37+.048*reach,.871+.083*reach-.056*haul,.021-.159*reach-.043*haul)
  m.yaw=2.549-.16*reach
  m.pitch=-.674+.068*haul
  m.roll=.722
  m.dress+=.115*haul
  const pull=castSluiceAngle(t)
  const c=Math.cos(pull),s=Math.sin(pull)
  const bar=castMark(-.275,1.07+.62*c-.27*s,1.068-.62*s-.27*c)
  const pitch=.636-.334*pull
  const u=Math.cos(pitch),v=Math.sin(pitch)
  const grip=castBasis(castMark(0,-u,v),castMark(0,-v,-u),castMark(-1,0,0))
  const clear=1-castEase(.158,.244,t)+castEase(.816,.916,t)
  const seat=castSub(bar,castTurn(grip,castMark(.0244+.114*clear,-.034,0)))
  const engage=castEase(.001,.175,t)-castEase(.879,.999,t)
  const loose=castMark(-.331,1.334-.117*haul-.084*castEase(.53,.829,t),.398-.146*castEase(.66,.944,t))
  m.left=castMix(loose,seat,engage)
  return grip
}

// The gate hook bears the weight of the Keeper's last breath. The planted
// point is a corner of the actual silver bevel on the underside of the tip.
function castFarewell(a:CastActor,m:CastMotion,time:number):Quat {
  const t=castLimit(a.t)
  const breath=Math.sin((time-.64)*1.41)
  const rise=castEase(.062,.329,t)-castEase(.433,.844,t)
  const will=castEase(.021,.291,t)-castEase(.424,.763,t)
  const sink=castEase(.572,.917,t)
  const catchHand=castEase(.316,.586,t)
  m.kneel=1
  m.hipX=.012
  m.hipY=.51+.006*breath+.012*rise-.004*sink
  m.hipF=.031
  m.rt.f=-.298
  m.rt.x=.205
  m.rt.pitch=-1.075
  m.lt.f=-.315
  m.lt.x=-.196
  m.lt.pitch=-1.068
  m.dress+=.378
  m.twist=-.09+.122*rise+.093*sink
  m.bow=-.347+.217*rise-.074*sink+.009*breath
  m.tilt=.026-.052*rise-.043*sink
  m.glance=-.103+.186*will+.178*sink
  m.nod=-.428+.616*will-.241*sink+.012*breath
  m.yaw=1.859
  m.pitch=-.483-.079*rise+.012*sink
  m.roll=-1.74
  const flight=castAngles(m.yaw,m.pitch,m.roll)
  const anchor=castMark(1.374,.00027,.224)
  m.right=castSub(anchor,castTurn(flight,castMark(.034,.014,1.54)))
  const reference=castAngles(m.yaw,-.52,m.roll)
  const arc=castSwing(flight,{x:-reference.x,y:-reference.y,z:-reference.z,w:reference.w})
  // The left hand clears the two links on the pommel, passes over
  // the shaft, then rests on the lower hand as the hook settles.
  const roll=castEase(.072,.263,t)-castEase(.421,.621,t)
  const glove=castBasis(castMark(0,-1,0),castMark(0,0,-1),castMark(-1,0,0))
  const palm=castSwing(castAngles(.42,-.163+.452*roll,.178),glove)
  const mark=castAdd(m.right,castTurn(arc,castMark(-.06884,.10526,-.03762)))
  const ready=castEase(.046,.313,t)
  const rest=castMark(-.345+.124*ready,.406+.675*ready,.357+.063*ready)
  const hover=1-castEase(.529,.647,t)
  m.left=castMix(rest,castAdd(mark,castMark(0,.101*hover,0)),catchHand)
  return castSwing(arc,palm)
}

function castPose(w:World,a:CastActor):CastFrame {
  const scale=castScale[a.kind]
  const origin={x:a.x,y:a.y,z:a.z}
  const inverse=castAngles(-a.yaw)
  const active=a.action==='move'||a.action==='idle'
  const carry=active?0:castCarry(w,a,origin,inverse,scale)
  const key='cast_'+a.id+'_'
  // Bring the whole figure around on a rapid reversal. Interpolating
  // world positions alone would send the knees through one another.
  const pivot=a.action==='dodge'&&a.t<.453&&typeof w.value==="function"&&
    w.tick-w.value(key+'time')<12
  const from=pivot?w.value(key+'heading'):a.yaw
  let heading=a.yaw
  if(pivot) {
    const diff=a.yaw-from
    const advance=castLimit(Math.atan2(Math.sin(diff),Math.cos(diff)),-.302,.302)
    heading=from+advance*castEase(0,.084,a.t)
  }
  const previous=pivot?castAngles(-from):inverse
  const angle=castAngles(heading)
  const world=(v:Vec3):Vec3=>castAdd(origin,castTurn(angle,v),scale)
  const put=(offset:number,v:Vec3,q:Quat):void=>castPut(w,a.id+offset,world(v),castSwing(angle,q))
  const time=w.tick/60+(a.id%307)*.031
  const v=castTurn(inverse,castMark(a.vx,0,-a.vz))
  const speed=Math.sqrt(v.x*v.x+v.z*v.z)
  const dx=speed>.025?v.x/speed:0
  const df=speed>.025?-v.z/speed:1
  const ora=a.kind==='ora',diver=a.kind==='diver',warden=a.kind==='warden',pike=a.kind==='pike'
  const smith=a.kind==='smith',cantor=a.kind==='cantor'
  const cycle=(Math.abs(a.gait)/(scale*2.32))%1
  const transfer=active?1:1-castEase(0,.167,a.t)*(1-castEase(.846,1,a.t))
  const walk=castEase(.025,.35,a.speed)*(.348+.652*transfer)
  const run=castEase(1.47,5.183,a.speed/scale)*transfer
  const m=castRest(a,time,cycle,dx,df,walk,run)
  const accord=(ora||diver)&&a.action==='accord'?castAccord(a,m,time):undefined
  const sluice=diver&&a.action==='sluice'?castSluice(a,m):undefined
  const farewell=ora&&a.action==='farewell'?castFarewell(a,m,time):undefined
  if (!active&&!accord&&!sluice&&!farewell) {
    castFight(a,m)
    castRitual(a,m,time)
    castFate(a,m,time,dx,df)
  }
  const fallen=m.fall
  const inherit=(index:number,p:Vec3):Vec3=>{
    if(!carry) return p
    const old=w.body(a.id+index)!.position
    return castMix(p,castMul(castTurn(previous,castSub(old,origin)),1/scale),carry)
  }
  const unwind=(index:number,q:Quat):Quat=>{
    if(!carry) return q
    return castBlendQ(q,castSwing(previous,w.body(a.id+index)!.rotation),carry)
  }
  if(carry) {
    const p=inherit(0,castMark(m.hipX,m.hipY,m.hipF))
    m.hipX=p.x
    m.hipY=p.y
    m.hipF=-p.z
    m.right=inherit(11,m.right)
    m.left=inherit(14,m.left)
  }
  const counter=.193*walk*df*Math.cos((cycle+.083)*castTau)*transfer
  const hipQ=unwind(0,castAngles(.346*m.twist+counter,(.23+.72*fallen)*m.bow,.354*m.tilt))
  const hipR=castTurn(hipQ,castMark(.101,0,0))
  const ra=inherit(5,castAnkle(a,m.rt,angle,scale,heading)),la=inherit(8,castAnkle(a,m.lt,angle,scale,heading))
  const rbend=castAdd(ra,hipR,-1),lbend=castAdd(la,hipR)
  const rx=rbend.x-m.hipX,rz=rbend.z+m.hipF
  const lx=lbend.x-m.hipX,lz=lbend.z+m.hipF
  const hy=Math.min(m.hipY,
      rbend.y+Math.sqrt(Math.max(.01,.864*.864-rx*rx-rz*rz)),
      lbend.y+Math.sqrt(Math.max(.01,.864*.864-lx*lx-lz*lz)))
  const hip=castMark(m.hipX,hy,m.hipF)
  const down=m.kneel
  const spread=.171+.25*down+.162*walk*Math.abs(dx)
  // Carry the hinge along the limb axis. A straight interpolation of two
  // opposite bend guides would pass through zero during a reverse dodge.
  const hinge=(index:number,root:Vec3,end:Vec3,goal:Vec3):Vec3=>{
    if(!carry) return goal
    const old=castSwing(previous,w.body(a.id+index)!.rotation)
    const n=castTurn(old,castMark(index<9?-1:1,0,0))
    const axis=castUnit(castSub(end,root))
    const radial=castUnit(castCross(axis,n))
    const turn=castCross(axis,radial)
    const theta=Math.atan2(castDot(turn,goal),castDot(radial,goal))*(1-carry)
    return castAdd(castMul(radial,Math.cos(theta)),turn,Math.sin(theta))
  }
  const rstart=castAdd(hip,hipR),lstart=castAdd(hip,hipR,-1)
  const rk=hinge(3,rstart,ra,castMark(spread,.15+fallen,.962-.675*fallen))
  const lk=hinge(6,lstart,la,castMark(-spread,.15+fallen,.962-.675*fallen))
  const rl=castJoint(rstart,ra,rk,.44,.429,true)
  const ll=castJoint(lstart,la,lk,.44,.429,true)
  const torsoQ=unwind(1,castAngles(m.twist,m.bow,m.tilt))
  const torso=castAdd(hip,castTurn(torsoQ,castMark(0,.114,0)))
  const crown=castAdd(torso,castTurn(torsoQ,castMark(0,.54,.021)))
  const headQ=unwind(2,castAngles(m.glance+.249*m.twist,m.nod+.236*m.bow*(1-fallen),m.tilt*.53))
  const chest=castAdd(torso,castTurn(torsoQ,castMark(0,.286,.031)))
  const center=castAdd(torso,castTurn(torsoQ,castMark(0,.392,.002)))
  const sockets=castTurn(torsoQ,castMark(smith?.236:warden?.228:cantor?.192:.204,0,0))
  const shoulderR=castAdd(center,sockets), shoulderL=castAdd(center,sockets,-1)
  put(0,hip,hipQ)
  put(1,torso,torsoQ)
  put(2,crown,headQ)
  put(3,rstart,rl.near)
  put(4,rl.bend,rl.far)
  put(5,rl.end,unwind(5,castAngles(m.rt.yaw,m.rt.pitch,m.rt.roll)))
  put(6,lstart,ll.near)
  put(7,ll.bend,ll.far)
  put(8,ll.end,unwind(8,castAngles(m.lt.yaw,m.lt.pitch,m.lt.roll)))

  const flight=unwind(11,castAngles(m.yaw,m.pitch,m.roll))
  const blade=castTurn(flight,castMark(0,0,1))
  let hand=m.right
  let left=m.left
  const both=pike||smith?(a.action==='dead'?1-castEase(.047,.339,a.t):1):m.brace
  let distance=smith?-.194:-.127
  if(both>0) {
    // A sliding forward grip. Intersect the actual shaft with the sphere
    // of reachable glove positions. If no such grip is available shift
    // the whole tool to keep both wrists seated against it.
    if(pike) {
      const v=castSub(hand,shoulderL)
      const d=castDot(v,blade)
      const room=Math.sqrt(Math.max(0,.676*.676-castDot(v,v)+d*d))
      const ideal=a.action==='thrust'?.779-.401*castEase(.297,.473,a.t)*(1-castEase(.573,.764,a.t)):
        .66-.23*castEase(.27,.473,a.t)*(1-castEase(.569,.754,a.t))
      distance=castLimit(ideal,Math.max(.165,-d-room),Math.max(.165,-d+room))
      if(carry) {
        const previous=castLen(castSub(w.body(a.id+14)!.position,w.body(a.id+11)!.position))/scale
        distance=castLerp(distance,previous,carry)
      }
    }
    const original=hand
    const other=castAdd(shoulderL,blade,-distance)
    for(let i=0;i<(smith?9:5);i++) {
      let reach=castSub(hand,other)
      if(castDot(reach,reach)>.463761) hand=castAdd(other,castUnit(reach),.681)
      reach=castSub(hand,shoulderR)
      if(castDot(reach,reach)>.463761) hand=castAdd(shoulderR,castUnit(reach),.681)
    }
    hand=castMix(original,hand,both)
  }
  const rPole=hinge(9,shoulderR,hand,castElbow(1,shoulderR,hand,m.elbow))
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
  if(farewell) lPole=castMix(lPole,castTurn(farewell,castMark(0,1,0)),.548*castEase(.24,.57,a.t))
  if(both>0&&!pike) {
    const over=castEase(1.263,1.618,left.y)
    lPole=castMix(lPole,castMark(-1,-.28,1.337),both*over)
  }
  lPole=hinge(12,shoulderL,left,lPole)
  const armL=castJoint(shoulderL,left,lPole,.324,.365,false,.079*fallen)
  const palm=armL.end
  const guardQ=unwind(14,castAngles(m.guard,m.guardLift,m.guardCant))
  let offQ=warden?guardQ:both>0?castBlendQ(armL.far,flight,both):armL.far
  if(accord) offQ=castAccordPalm(a,armL,accord)
  if(farewell) {
    const turn=castEase(.052,.396,a.t)
    offQ=castWrist(armL,castBlendQ(armL.far,farewell,turn))
  }
  if(sluice) {
    const turn=.294+.706*castEase(.007,.164,a.t)-.769*castEase(.893,1,a.t)
    offQ=castWrist(armL,castBlendQ(armL.far,sluice,turn))
  }
  if((ora||cantor)&&a.action==='call') {
    const raised=castEase(ora?.368:.285,.481,a.t)*(1-castEase(.704,.79,a.t))
    offQ=castBlendQ(armL.far,castAngles(1.47,2.994,-.151),raised)
  }
  if(carry&&!warden) offQ=unwind(14,offQ)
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
  if(cantor) {
    const liftR=castEase(-.13,.25,armR.bend.y-shoulderR.y)
    const liftL=castEase(-.13,.25,armL.bend.y-shoulderL.y)
    put(15,shoulderR,castSwing(torsoQ,castAngles(0,-.121,.224+.276*liftR)))
    put(16,shoulderL,castSwing(torsoQ,castAngles(0,-.121,-.224-.276*liftL)))
  } else {
    put(15,shoulderR,castDown(shoulderR,castMix(baseR,armR.bend,.436),across))
    put(16,shoulderL,castDown(shoulderL,castMix(baseL,armL.bend,.436),across))
  }

  // Long cut panels trail through a broad arc. Shorter upper folds have
  // a quicker response. They move about overlapping seams at the waist.
  const dressed=diver||ora
  const hasState=dressed&&typeof w.value==="function"
  const jointed=hasState&&w.value(key+'time')===w.tick-1
  const delta=jointed?heading-w.value(key+'heading'):0
  const turning=castLimit(Math.atan2(Math.sin(delta),Math.cos(delta)),-.41,.41)
  if(hasState) {
    w.set(key+'time',w.tick)
    w.set(key+'heading',heading)
  }
  for(let side=-1;side<=1;side+=2) {
    const id=side===1?17:19
    const code=key+(side===1?'r':'l')
    const wave=time*3.871+side*1.236+cycle*castTau
    const flutter=(.049+.069*walk)*Math.sin(wave)+.038*Math.sin(time*2.067)
    const wind=.042*Math.cos(heading)+.019*Math.sin(heading)
    const sway=.123*a.lean-.252*dx*walk-.109*m.twist+side*(.033+.031*walk)+wind+.49*turning
    const drape=.119+m.dress+flutter+.057*walk
    const trail=dressed?castLag(w,code+'p',drape,121,13.8,jointed):drape
    const plumb=dressed?castLag(w,code+'b',sway,154,14.4,jointed):sway
    const hook=castAdd(torso,castTurn(torsoQ,castMark(.097*side,.074,ora?-.218:diver?-.215:smith?-.186:-.126)))
    const capQ=castAngles(.68*m.twist,-.39*trail-.68*drape-.121+flutter-.941*fallen,.626*sway)

    const clearance=(diver?.226:.069)*fallen
    put(id,hook.y<clearance?castMark(hook.x,clearance,-hook.z):hook,capQ)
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
  if(smith||cantor) {
    const tab=castAdd(hip,castTurn(hipQ,castMark(0,.072,smith?.178:.159)))
    const sweep=Math.max(.083+walk*(.267+.154*Math.cos(2*cycle*castTau-.641)),
                         Math.acos(castLimit((tab.y-.069)/(smith?.594:.792))))
    put(21,tab,castAngles(.232*m.twist,sweep,m.tilt*.213+.024*Math.sin(time*2.166)))
    if(typeof w.value==='function'){
      const pulse=smith?.93+.045*Math.sin(time*11)+.029*Math.sin(time*29):.87+.13*Math.sin(time*5.79)
      const glow=(smith?.281:.181)+(smith?.721:.832)*m.charge
      w.set(key+'lume',castLimit(glow*pulse*(1-.922*fallen)))
    }
  }
  if(ora) {
    const fury=accord?0:farewell?.18*(1-castEase(.394,.839,a.t)):
      a.action==='rage'?castEase(.303,.613,a.t):(a.phase===2?1:0)
    put(27,crown,headQ)
    const tab=castAdd(hip,castTurn(hipQ,castMark(0,.061,.142)))
    const sweep=Math.max(.098+walk*(.274+.134*Math.cos(2*cycle*castTau-.83)),
                         Math.acos(castLimit((tab.y-.063)/.813)))
    put(28,tab,castAngles(.232*m.twist,sweep,m.tilt*.183+.033*Math.sin(time*1.963)))
    if(hasState) {
      const pulse=.83+.17*Math.sin(time*6.272)
      const dim=farewell?.036+.95*(castEase(0,.229,a.t)-castEase(.483,.882,a.t)):
        accord?.139+.769*(castEase(.156,.47,a.t)-castEase(.603,.983,a.t)):1-.974*Math.max(m.fall,m.kneel)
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
