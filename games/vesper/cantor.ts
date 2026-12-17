// Coordinates are local to the foot of the altar. The Cantor faces -Z.
// A full footfall cycle moves 5.2 metres on the level Summit tiles.
function canV(x:number,y:number,z:number):Vec3 { return {x,y,z} }
function canAdd(a:Vec3,b:Vec3,k=1):Vec3 {return canV(a.x+k*b.x,a.y+k*b.y,a.z+k*b.z)}
function canLerp(a:Vec3,b:Vec3,k:number):Vec3 {return canAdd(a,canAdd(b,a,-1),k)}
function canDot(a:Vec3,b:Vec3) {return a.x*b.x+a.y*b.y+a.z*b.z}
function canLength(v:Vec3) {return Math.sqrt(canDot(v,v))}
function canUnit(v:Vec3) {
  const d=Math.max(1e-8,canLength(v))
  return canV(v.x/d,v.y/d,v.z/d)
}
function canCross(a:Vec3,b:Vec3) {
  return canV(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x)
}
function canMul(a:Quat,b:Quat):Quat {
  return {x:a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y,
          y:a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x,
          z:a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w,
          w:a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z}
}
function canEuler(pitch=0,yaw=0,roll=0):Quat {
  const x=Math.sin(pitch*.5), y=Math.sin(yaw*.5), z=Math.sin(roll*.5)
  const a=Math.cos(pitch*.5), b=Math.cos(yaw*.5), c=Math.cos(roll*.5)
  return {x:b*x*c+y*a*z,y:y*a*c-b*x*z,z:b*a*z-y*x*c,w:b*a*c+y*x*z}
}
function canRot(q:Quat,v:Vec3):Vec3 {
  const d=canCross(q,v)
  return canAdd(canAdd(v,d,2*q.w),canCross(q,d),2)
}
function canDown(v:Vec3):Quat {
  const a=canUnit(v), w=1-a.y, d=Math.sqrt(2*w)
  return d<1e-5 ? {x:1,y:0,z:0,w:0} : {x:-a.z/d,y:0,z:a.x/d,w:w/d}
}
function canRamp(v:number,a:number,b:number) {
  const q=Math.max(0,Math.min(1,(v-a)/(b-a)))
  return q*q*(3-2*q)
}

// Elevate a hanging panel until the outer hem clears the tiles. The hem
// is 'drop' below its pivot and flares away from the body by 'outward'.
function canDrape(y:number,drop:number,outward:number,wave:number) {
  const ratio=Math.max(0,Math.min(1,y/Math.sqrt(drop*drop+outward*outward)))
  return Math.max(wave,Math.acos(ratio)-Math.atan2(outward,drop))
}

// The lining carries the last visual bearing through a sudden change
// of rite. Decisions, aim and range still use the gameplay heading.
function canRig(w:World,p:Vec3,yaw:number) {
  const prior=w.body(399)!, previous=prior.position
  const nearby=w.tick>0 && canLength(canAdd(previous,p,-1))<.55
  const desired=canEuler(0,yaw)
  const root=nearby?pilLimit(prior.rotation,desired,.086):desired
  const inverse={x:-root.x,y:-root.y,z:-root.z,w:root.w}
  const turn=canRot(canMul(inverse,prior.rotation),canV(0,0,1))
  const spin=nearby?-Math.atan2(turn.x,turn.z):0
  function pose(id:number,at:Vec3,local:Quat){
    const part=w.body(id)!,v=canAdd(p,canRot(root,at)),q=canMul(root,local)
    part.place(v.x,v.y,v.z)
    part.turn(q.x,q.y,q.z,q.w)
    return v
  }
  const last=(id:number)=>canRot(inverse,canAdd(w.body(id)!.position,p,-1))
  const angle=(id:number)=>canMul(inverse,w.body(id)!.rotation)
  const trail=(id:number,v:Vec3,amount:number,limit:number)=>{
    if(!nearby)return v
    const a=canRot(inverse,canAdd(w.body(id)!.position,previous,-1))
    const b=canAdd(v,a,-1)
    return canAdd(a,b,Math.min(amount,limit/Math.max(.00001,canLength(b))))
  }
  const follow=(id:number,q:Quat,response:number,limit:number)=>{
    if(!nearby)return q
    const a=angle(id)
    return pilLimit(a,pilTurn(a,q,response),limit)
  }
  // Suppress axial flips as the wrist passes above an elbow. Recover the
  // neutral roll after the crossing without changing the solved endpoint.
  const link=(id:number,dir:Vec3)=>{
    const neutral=canDown(dir)
    if(!nearby)return neutral
    const a=angle(id)
    const rel=canMul({x:-neutral.x,y:-neutral.y,z:-neutral.z,w:neutral.w},a)
    const sign=rel.w<0?-1:1
    const twist=2*Math.atan2(sign*rel.y,sign*rel.w)
    const rate=.082*canRamp(1-canUnit(dir).y,.053,.72)
    return canMul(neutral,canEuler(0,twist-Math.max(-rate,Math.min(rate,twist))))
  }
  // A soft edge may lag a sudden arm movement while there is space
  // beneath it. Keep the known clear drape when it nears the floor.
  const hang=(id:number,target:Quat,y:number,h:number,w:number,d:number)=>{
    const q=follow(id,target,.624,.211)
    const x=2*(q.x*q.y+q.w*q.z)
    const up=1-2*(q.x*q.x+q.z*q.z)
    const z=2*(q.y*q.z-q.x*q.w)
    return y-h*Math.max(0,up)-w*Math.abs(x)-d*Math.abs(z)>.035 ? q : target
  }
  return {pose,last,angle,follow,trail,link,hang,spin,nearby}
}

type CanRig=ReturnType<typeof canRig>

// A planted sole stays fixed in world coordinates. During the free half
// of its cycle the shoe arcs over the ground, including the first step
// after a pause and the last part of a stride interrupted by a gesture.
function canStep(r:CanRig,i:number,phase:number,speed:number,end:number) {
  const id=318+i,s=i?1:-1,pi=Math.PI
  const a=phase/(2*pi)+i*.5,u=a-Math.floor(a+.5)
  const move=speed>.011 && end<.4
  // Shorter transfers around a tight bend. Otherwise the blocked
  // trailing foot would remain crossed until the next complete cycle.
  const bend=move&&Math.abs(r.spin)>.012
  const stand=!move||bend||Math.abs(u)<.261
  const v=stand?0:((u<0?u+1:u)-.261)/.478
  const h=Math.sin(pi*v)**2
  const span=1.357
  const stride=stand?5.2*u:span*(1-2*v*v*(3-2*v))+.521*v*(1-v)*(1-2*v)
  const goal=bend?canV(s*.433,0,-.394):
      canV(s*(.381+.081*h+.167*end),.311*h,(move?stride:.016)+.22*end)
  const pitch=h*(-.59+.911*v)
  let shoe=canEuler(pitch,-s*.119-.121*s*end+(bend?4.51*r.spin:0)),x=goal.x,z=goal.z,y=goal.y
  if(r.nearby){
    const prior=r.last(id), q=r.angle(id)
    const grounded=prior.y<-.0285
    const reach=prior.x*s>.232 && prior.x*s<.607 && Math.abs(prior.z)<(bend?.487:move?1.423:.597)
    const straight=Math.abs(q.y)<(bend?.193:.235)
    if(stand && grounded && reach && straight)return {p:prior,q,grounded:true}
    const dx=x-prior.x,dz=z-prior.z,d=Math.hypot(dx,dz)
    const k=Math.min(1,(move?.204:.164)/Math.max(.00001,d))
    x=prior.x+dx*k
    z=prior.z+dz*k
    const desired=shoe
    shoe=pilLimit(q,desired,.165)
    const remaining=d*(1-k)
    const turning=1-Math.abs(shoe.x*desired.x+shoe.y*desired.y+shoe.z*desired.z+shoe.w*desired.w)
    if(remaining>.001 || turning>.001)
      y=Math.max(y,.094*canRamp(remaining,0,.191)+.075*canRamp(turning,0,.017))
    y=Math.min(prior.y+.106,Math.max(prior.y-.073,y))
    if(!stand || grounded || remaining>.001 || turning>.001 || y>.0001)y=Math.max(.018,y)
  }
  const up=canRot(shoe,canV(0,1,0)).y
  const slope=canRot(shoe,canV(0,0,1)).y
  const lift=Math.max(.444*slope,-.294*slope)-.029*up
  return {p:canV(x,Math.max(0,y)+lift,z),q:shoe,grounded:y<.0001 && lift<-.0285}
}

function canFeet(r:CanRig,phase:number,speed:number,end:number){
  const a=canStep(r,0,phase,speed,end), b=canStep(r,1,phase,speed,end)
  if(r.nearby && !a.grounded && !b.grounded){
    // Share load before recovering the trailing foot. Interrupted steps
    // and standing pivots can otherwise leave both shoes in the air.
    const left=r.last(318),right=r.last(319)
    const cost=(v:Vec3,s:number)=>Math.abs(v.z)+3*Math.max(0,.35-s*v.x)
    const keepLeft=left.y<-.0285 && (right.y>-.0285 || cost(left,-1)<cost(right,1))
    // Plant early if the next turn or a late gait change would draw
    // the stance leg across the other knee. The moving foot must already
    // be over a possible foothold and the previous contact stays put.
    const save=(q:Vec3,s:number)=>Math.abs(q.z)>1.257 || q.x*s<.21
    const ready=(q:Vec3,s:number)=>q.y>-.0285 && q.y<.103 && q.x*s>.196 && Math.abs(q.z)<1.399
    if(keepLeft){
      a.p=left; a.q=r.angle(318)
      if(save(left,-1)&&ready(right,1)){b.p=canV(right.x,-.029,right.z);b.q=canEuler(0,-.119)}
    }else if(right.y<-.0285){
      b.p=right; b.q=r.angle(319)
      if(save(right,1)&&ready(left,-1)){a.p=canV(left.x,-.029,left.z);a.q=canEuler(0,.119)}
    }
  }
  r.pose(318,a.p,a.q)
  r.pose(319,b.p,b.q)
}


function cantor(w:World,p:Vec3,yaw:number,time:number,phase:number,speed:number,
                action:string,t:number,awoken:number,vitality:number):Vec3 {
  const pi=Math.PI, sin=Math.sin, cos=Math.cos
  const rig=canRig(w,p,yaw)
  const {pose,trail,follow}=rig
  pose(399,canV(0,0,0),canEuler())
  const ramp=(a:number,b:number)=>canRamp(t,a,b)
  const hold=(a:number,b:number,c:number,d:number)=>ramp(a,b)*(1-ramp(c,d))
  const waking=action==="awaken", changing=action==="change", dying=action==="die"
  const sleep=action==="dormant" ? 1 : waking ? 1-ramp(.14,.74) : 0
  const lift=waking ? hold(.36,.697,.733,.989) : 0
  const address=waking ? hold(.252,.379,.488,.643) : 0
  const answer=waking ? hold(.477,.553,.619,.737) : 0
  const strain=changing ? hold(.138,.263,.335,.436) : 0
  const torn=changing ? ramp(.362,.705) : awoken
  const peel=changing ? hold(.044,.276,.353,.506) : 0
  const burst=changing ? hold(.383,.552,.676,.988) : 0
  const end=dying ? ramp(.18,.92) : 0
  const collapse=dying ? ramp(.431,.893) : 0
  const gasp=dying ? hold(.001,.158,.217,.437) : 0
  const dead=dying ? ramp(.78,.986) : 0
  const hurt=action==="hurt" ? hold(0,.27,.325,1) : 0
  const rain=action==="rain" ? hold(.011,.423,.709,.98) : 0
  const wind=action==="sweep" ? hold(0,.297,.345,.57) : 0
  const slash=action==="sweep" ? hold(.28,.50,.708,1) : 0
  const cross=action==="sweep" ? ramp(.36,.76) : 0
  // Keep the arms charged until the downbeat. Carry the last part of
  // their descent into the contact frame before the bells spring back.
  const drop=Math.max(0,Math.min(1,(t-.413)/.221))
  const fall=drop*drop*(2-drop)
  const high=action==="slam" ? ramp(.019,.348)*(1-fall) : 0
  const hit=action==="slam" ? fall*(1-ramp(.71,.99)) : 0
  const recoil=action==="slam" ? hold(.64,.711,.742,.851) : 0
  const alive=1-dead, stride=canRamp(speed,0,2.4)*alive
  const step=sin(phase), walk=stride*step, rise=stride*sin(phase*2-.76)
  const breath=sin(time*1.72+.35)*alive, sway=sin(time*.88)*alive
  const pulse=sin(time*2.7+.3)*alive, tremor=(1-vitality)*sin(time*15.3)*alive
  const crown=.24*lift+.17*rain+.24*high+.31*burst+.11*gasp
  const stoop=.975*sleep+.244*peel+1.07*hit+.247*slash+.075*wind+.171*hurt
  const side=.044*sway+.112*walk+.26*hurt-.32*wind+.473*slash*(1-2*cross)
  const chest=trail(300,canV(side-.113*address,3.265+.071*breath+.055*rise+crown-stoop-1.446*end-.798*collapse,
                   .02+.118*sleep-.17*stride-.34*hit-.126*slash+.14*hurt-.54*collapse-.094*address),.792,.144)
  const tilt=-.073-.273*sleep-.1*stride+.117*lift+.23*high-.49*hit+.136*recoil
             -.169*slash+.271*hurt+.235*burst-.23*peel+.134*rain+.38*gasp-.904*collapse
  const twist=.063*sway+.16*stride*cos(phase)-.703*wind+.99*slash*(2*cross-1)+.26*hurt
  const roll=.036*breath+.048*walk+.091*slash-.208*hurt+.13*end
  const spine=follow(300,canEuler(tilt-.057*address+.037*answer,twist-.121*address,
                          roll+.05*address-.074*strain),.814,.104)
  const rib=(x:number,y:number,z:number)=>canAdd(chest,canRot(spine,canV(x,y,z)))
  pose(300,chest,spine)

  // The head moves first during the awakening. Its two escapements turn
  // independently as the load transfers from porcelain to the furnace.
  const wakeHead=waking ? hold(.094,.256,.396,.675) : 0
  const look=-.128-.392*sleep+.426*wakeHead+.231*lift+.308*rain-.307*peel+
             .547*burst+.139*high-.233*hit-.25*hurt+.39*gasp-.16*collapse
  const head=follow(301,canMul(spine,canEuler(look+.033*breath+.019*tremor+
                 .068*address-.076*answer+.213*strain+.019*strain*sin(time*18.6),
                 -.58*twist+.091*sin(.78*time)*alive+.061*address+.027*answer,
                 .054*sway+.226*wakeHead-.271*hurt+.081*address-.089*answer+.147*strain)),.813,.114)
  const face=rib(0,.967+.036*pulse,-.246)
  const focus=(x:number,y:number,z:number)=>canAdd(face,canRot(head,canV(x,y,z)))
  pose(301,face,head)
  pose(390,focus(0,0,dying ? .42*ramp(.481,.784) : 0),head)
  pose(306,face,head)
  const drive=time*.086
  const whirl=changing ? 2*pi*ramp(.251,.986) : 0
  const clock=canMul(spine,canEuler(.119+.084*breath,.103*sway-.21*twist))
  const orbit=rib(0,1.008,.314)
  pose(304,orbit,follow(304,canMul(clock,canEuler(0,0,drive+whirl)),alive,.151))
  pose(305,rib(0,1.008,.245),follow(305,canMul(clock,canEuler(0,0,-1.92*drive-2*whirl+.12*sin(time*1.66)*alive)),alive,.172))

  const coat=trail(307,canV(side*.48,2.495+.018*rise-.48*sleep-.324*hit-.818*end-1.117*collapse,
                  .034+.11*stride+.178*collapse),.662,.074)
  const belt=follow(307,canEuler(0,.32*twist),.631,.065)
  pose(307,coat,belt)
  for(let i=0;i<12;i++){
    const a=pi*i/6
    const base=canAdd(coat,canRot(belt,canV(.519*sin(a),0,-.476*cos(a))))
    const trail=.042*sin(2*time+3*a)*alive+.081*stride-.11*lift-.13*burst
    const pitch=trail*cos(a)+.082+.058*sin(3*a)*walk+.17*end
    const billow=.058*sin(a+1.38*time)*alive+.045*walk
    const spread=canDrape(base.y-.034,2.475,.514,.013+.4*pitch)
    const outer=canDrape(base.y-.043,2.425,.677,pitch)
    pose(378+i,base,canMul(belt,canEuler(spread,-a)))
    pose(360+i,base,canMul(belt,canEuler(Math.max(spread,outer),-a,billow)))
  }
  for(let i=0;i<6;i++){
    const s=i<3 ? -1 : 1, k=i%3
    const flutter=sin(2.05*time+i*1.77)*alive
    const knot=rib(s*(.55+.146*k),-.176,.207+.07*k)
    const drape=canDrape(knot.y-.04,2.624,.87,.15+.2*stride+.11*flutter)
    pose(372+i,knot,canEuler(-drape,s*(.42+.13*k),s*(.15+.16*k+.068*flutter+.19*torn)))
  }

  canFeet(rig,phase,speed,end)
  let eyes=p
  for(let i=0;i<2;i++){
    const s=i ? 1 : -1
    const shake=sin(2.19*time+i*2.13)*alive

    // The broken mask sweeps out through the two hands and reassembles
    // backwards. In the second form the old face looks out from the spine.
    const release=changing ? ramp(.351,.453) : torn
    const orbitBack=changing ? ramp(.427+.013*i,.806+.037*i) : torn
    const radius=sin(pi*orbitBack)*2.726+release*(1-orbitBack)*.852
    const thrown=canAdd(face,canV(s*radius,.648*release*(1-orbitBack),
                                 -.664*release+1.91*orbitBack))
    const porcelain=canLerp(thrown,rib(0,.299,.882),orbitBack**3)
    const oldFace=canMul(spine,canEuler(.107,pi))
    const turn=canEuler(.231*release,.683*s*release,.447*s*release)
    const flight=canMul(head,turn)
    // Keep the intended turn direction on each side of the body.
    const q={x:flight.x*(1-orbitBack)+oldFace.x*s*orbitBack,
             y:flight.y*(1-orbitBack)+oldFace.y*s*orbitBack,
             z:flight.z*(1-orbitBack)+oldFace.z*s*orbitBack,
             w:flight.w*(1-orbitBack)+oldFace.w*s*orbitBack}
    const n=Math.sqrt(q.x*q.x+q.y*q.y+q.z*q.z+q.w*q.w)
    const shell={x:q.x/n,y:q.y/n,z:q.z/n,w:q.w/n}
    pose(302+i,porcelain,shell)

    // The first eye opens just before the second. Both follow the
    // pilgrim during the address and release him as the shutters peel.
    const gaze=canAdd(porcelain,canRot(shell,canV(s*.181,.084,-.291)))
    const open=waking?ramp(.083+.037*i,.164+.045*i):1
    const blink=waking?hold(.288,.303,.312,.345):changing?hold(.142,.167,.178,.204):0
    const squint=.171*strain+.123*answer+.188*hurt+.185*high+.143*wind
    const wide=(1-dead)*open*(1-blink)*(.947-squint+.083*burst+.043*pulse)
    const delay=.087*sin(2.84*time+.87)*alive+.188*address-.087*answer-.174*strain
    const centre=canEuler(-.109+.116*breath+.144*wakeHead-.12*answer+.221*strain,
                          .092*s+delay+.098*strain*sin(time*5.31),-.03*s)
    const pupil=pose(308+i,gaze,canMul(shell,centre))
    eyes=i?canLerp(eyes,pupil,.5):pupil
    pose(391+i,gaze,canMul(shell,canEuler(1.901*wide,.031*s,.042*s)))
    // Ivory keys withdraw from the column of light, closing over the
    // last answering breath as the hood falls forward.
    const chorus=.041*breath+.047*sin(time*4.33+i*.47)*alive
    const widen=torn*(.242+.469*burst+.296*rain+.17*high+.226*gasp+chorus)*(1-collapse)
    const hinges=canEuler(.031*pulse,-s*widen,s*.062*widen)
    const deploy=changing ? ramp(.348,.413) : torn
    pose(393+i,focus(s*.208,0,.063-.175*deploy),canMul(head,hinges))

    // Each side unfolds as a fan on three staggered brass hinges.
    const opening=.32*lift+.28*high+.24*wind+.13*slash+.51*rain+.37*gasp+.6*burst
    for(let k=0;k<3;k++){
      const flutter=sin(time*1.929+k*1.3+i*.93)*alive
      const open=changing ? ramp(.342+.045*k,.708+.047*k) : torn
      const folded=2.838-k*.128+.021*flutter
      const spread=.633+k*.553+.045*flutter
      const angle=(folded+(spread-folded)*open-.474*opening)*(1-end)+1.55*end
      const hinge=rib(s*(.55+.107*k),.207-.087*k,.408+.143*k)
      // Fold the tallest spikes back into the train while crouching.
      const trail=(1-open)*(.478+.585*canRamp(3.622-hinge.y,0,1.413))
      const q=canMul(canEuler(.034*flutter-.176*stride-trail,.31*twist,-s*angle),
                     canEuler(0,s*(.838*(1-open)+.1+.156*flutter),0))
      pose(350+3*i+k,hinge,follow(350+3*i+k,q,.568+.053*k,.117))
    }
    const pipeAngle=.389+.076*shake+.173*opening+.408*torn+.475*collapse
    const organ=canMul(spine,canEuler(-.071+.058*sway,s*.15,-s*pipeAngle))
    const support=rib(.847*s,.317,.346)
    pose(356+i,support,organ)
    const hanger=canAdd(support,canRot(organ,canV(s*.466,.64,-.145)))
    pose(358+i,hanger,follow(358+i,canEuler(.164*stride+.18*shake+.431*hit,
         .39*twist,s*(.104+.082*shake+.22*burst)),.304,.089))

    // Solve the elbow from a wrist target. Keep the two bone lengths fixed
    // even during the turn across the player or the two-handed impact.
    const shoulder=rib(.823*s,.269,.012)
    const breathing=.128*shake+.099*sway*s
    let at=canV(s*(1.523+.072*shake)+.087*walk,1.617+breathing+.302*i,
                -.853+.353*s*stride*cos(phase)-.116*i)
    const aim=(target:Vec3,a:number)=>{at=canLerp(at,target,a)}
    aim(canV(s*.239,1.432+.191*i,-1.34),sleep)
    aim(canV(s*(.636+.216*i),1.821+.431*i,-1.569),address)
    aim(canV(s*2.904,4.104+.207*i,-.946),lift)
    aim(canV(s*1.78,5.628+.131*shake,-1.114),rain)
    aim(canV(s*.765,5.766,-.679),Math.min(1,high+hit))
    aim(canV(s*.866,.184+.112*recoil,-2.16),hit)
    const draw=high*(1-high)*(1+.397*(high-.5))
    at=canV(at.x,at.y,at.z-1.593*4*draw+1.018*4*rain*(1-rain))
    if(i){
      const arc=1.437-2.805*cross
      aim(canV(2.919,2.964,.538),wind)
      aim(canV(3.128*sin(arc),1.441+.23*sin(2*pi*cross),-2.862*cos(arc)-.318),slash)
    }else{
      aim(canV(-.627,2.447,-1.283),wind)
      aim(canV(-1.983,2.688,1.543),slash)
    }
    aim(canV(s*(1.631+.646*i),2.672,.57),hurt)
    aim(focus(s*.578,-.131,-.397),peel)
    at=canV(at.x,at.y,at.z-.94*4*peel*(1-peel))
    aim(canV(s*3.401,3.97+.16*i,-1.132),burst)
    aim(canV(s*.641,4.814,-1.837),gasp)
    aim(canV(s*1.636,.184,-1.891-.284*i),end)
    at=trail(310+i,at,.894+.106*slash,.17+.307*(hit+high)+.377*slash)
    const spread=lift+rain+burst+gasp
    const flat=1-(1-hit)**2*(1-end)**2
    const pitch=.314+.133*shake+.554*sleep+1.291*lift+2.339*rain+2.388*high+
                1.029*slash+2.489*peel+1.278*burst+1.76*gasp
    const twistHand=s*(.448+.148*sway-.47*rain-.47*high-.61*peel)
    const freeHand=canMul(canEuler(pitch*(1-flat)+pi*.5*flat,-s*.157+.347*slash,
                               s*(.124+.47*spread-.66*sleep)*(1-flat)),
                      canEuler(0,twistHand*(1-flat)+s*pi*flat))
    // Brace both thumbs against the temple fittings before releasing
    // either half of the mask. Keep this brief contact in the face frame.
    const clasp=canRamp(peel,.421,.973)
    const holdFace=canMul(head,canEuler(3.26,s*.124,s*.159))
    const palm=follow(310+i,pilTurn(freeHand,holdFace,clasp),.852,.183+.142*hit)
    const socket=canRot(palm,canV(0,.236,0))
    const wanted=canAdd(canAdd(at,socket),shoulder,-1)
    const reach=canUnit(wanted), extent=Math.max(.31,Math.min(2.741,canLength(wanted)))
    const wrist=canAdd(shoulder,reach,extent)
    const hand=canAdd(wrist,socket,-1)
    const hint=canV(s*(1.46+.55*rain),.23+.46*hit-.94*peel,1.041-.51*peel)
    const project=(b:Vec3)=>canUnit(canAdd(b,reach,-canDot(b,reach)))
    let sideAxis=project(hint)
    if(rig.nearby){
      // A wrist crossing the shoulder line must not send the elbow
      // through the chest or turn the organ arm inside out.
      const prior=project(canRot(rig.angle(312+i),canV(0,-1,0)))
      if(canDot(prior,sideAxis)<.986 && canDot(prior,prior)>.999){
        const normal=canCross(reach,prior)
        const sign=canDot(normal,sideAxis)<0?-1:1
        sideAxis=canUnit(canAdd(prior,normal,sign*.166))
      }
    }
    const along=(extent*extent+1.337*1.337-1.419*1.419)/(2*extent)
    const elbow=canAdd(canAdd(shoulder,reach,along),sideAxis,Math.sqrt(Math.max(0,1.337*1.337-along*along)))
    const forearm=rig.link(314+i,canAdd(wrist,elbow,-1))
    pose(312+i,shoulder,rig.link(312+i,canAdd(elbow,shoulder,-1)))
    pose(314+i,elbow,forearm)
    pose(310+i,hand,palm)
    const swingCloth=.2*shake-.343*stride-.57*slash
    const pendulum=canDrape(elbow.y-.139,1.379,-.303,.19+.106*breath+.401*hit+.96*collapse)
    pose(316+i,elbow,rig.hang(316+i,canEuler(swingCloth,.44*s,s*pendulum),
                            elbow.y,1.336,.377,.337))

    // Two bias-cut silk lengths share the lower edge of a jewelled
    // knot on each wrist. Their second hinge trails the heavier cuff.
    const knot=canAdd(elbow,canRot(forearm,canV(0,-1.193,-.132)))
    const windward=.18+.104*breath+.166*stride+.427*slash+.181*wind
    const back=canDrape(knot.y-.131,1.374,.169,.091)
    const first=canDrape(knot.y-.113,.677,.067,Math.max(windward,back-.166))
    const lateral=.28*s+.324*shake-.731*slash
    const sash=rig.hang(395+i,canEuler(-first,lateral,s*.066*alive),
                        knot.y,.702,.216,.191)
    const hinge=canAdd(knot,canRot(sash,canV(0,-.655,.147)))
    const loose=.267+.193*shake+.546*slash+.121*wind+.353*stride
    const second=canDrape(hinge.y-.132,.763,.046,Math.max(first-.41,loose))
    const fringe=rig.hang(397+i,canEuler(-second,lateral+.092*s+.148*sway-.136*shake,s*.117*alive),
                          hinge.y,.769,.248,.239)
    pose(395+i,knot,sash)
    pose(397+i,hinge,fringe)

    // Each of the ten fingers has a separate knuckle, middle and tip.
    for(let k=0;k<5;k++){
      const thumb=k===4
      const chord=sin(2.798*time+1.48*k+i*1.83)*alive
      const trill=sin(time*5.077+k*1.77+i*3.14)*alive
      const fan=thumb ? pilBlend(-.831-.091*chord,-.22,clasp):
                (k-1.5)*(.153+.173*spread+.056*wind)+.044*trill
      const press=(.221+.103*chord+.042*trill+.19*sleep+.093*k+.413*wind+
                  .159*peel+.478*high+.093*hurt-.247*spread)
      const free=(press+(k===0?-.199:.187*trill)*address+.169*trill*strain-
                  (k===1?.147:0)*answer)*(1-flat)
      const grip=pilBlend(free,thumb?.109:.171+.094*k+.033*trill,clasp)
      const local=thumb ? canV(-s*.168,.028,-.044) : canV(s*(k-1.5)*.117,-.185,-.022)
      let joint=canAdd(hand,canRot(palm,local)), finger=palm
      for(let j=0;j<3;j++){
        const id=320+i*15+k*3+j
        const thumbTurn=thumb&&j===0?s*pilBlend(.669,.391,clasp)*(1-flat):0
        const bend=grip*(j===1?1.136:j===0?.648:.581)
        finger=follow(id,canMul(finger,canEuler(bend,thumbTurn,j===0?s*fan:0)),.932,.365)
        pose(id,joint,finger)
        const length=thumb?(j===0?.204:.165):(j===0?.286:.211)
        joint=canAdd(joint,canRot(finger,canV(0,-length,.008)))
      }
    }
  }
  return eyes
}
