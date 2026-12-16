// Coordinates are local to the foot of the altar. The Cantor faces -Z.
// A full footfall cycle moves 5.2 metres. All phases can be sampled directly.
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

function cantor(w:World,p:Vec3,yaw:number,time:number,phase:number,speed:number,
                action:string,t:number,awoken:number,vitality:number):void {
  const pi=Math.PI, sin=Math.sin, cos=Math.cos
  const root=canEuler(0,yaw)
  const pose=(id:number,at:Vec3,local:Quat)=>{
    const part=w.body(id)!, v=canAdd(p,canRot(root,at)), q=canMul(root,local)
    part.place(v.x,v.y,v.z)
    part.turn(q.x,q.y,q.z,q.w)
  }
  const ramp=(a:number,b:number)=>canRamp(t,a,b)
  const hold=(a:number,b:number,c:number,d:number)=>ramp(a,b)*(1-ramp(c,d))
  const waking=action==="awaken", changing=action==="change", dying=action==="die"
  const sleep=action==="dormant" ? 1 : waking ? 1-ramp(.14,.74) : 0
  const lift=waking ? hold(.36,.697,.733,.989) : 0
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
  const high=action==="slam" ? hold(.019,.348,.435,.629) : 0
  const hit=action==="slam" ? hold(.435,.64,.71,.99) : 0
  const recoil=action==="slam" ? hold(.64,.711,.742,.851) : 0
  const alive=1-dead, stride=canRamp(speed,0,2.4)*alive
  const step=sin(phase), walk=stride*step, rise=stride*sin(phase*2-.76)
  const breath=sin(time*1.72+.35)*alive, sway=sin(time*.88)*alive
  const pulse=sin(time*2.7+.3)*alive, tremor=(1-vitality)*sin(time*15.3)*alive
  const crown=.24*lift+.17*rain+.24*high+.31*burst+.11*gasp
  const stoop=.975*sleep+.244*peel+1.07*hit+.247*slash+.075*wind+.171*hurt
  const side=.044*sway+.112*walk+.26*hurt-.32*wind+.473*slash*(1-2*cross)
  const chest=canV(side,3.265+.071*breath+.055*rise+crown-stoop-1.446*end-.798*collapse,
                   .02+.118*sleep-.17*stride-.34*hit-.126*slash+.14*hurt-.54*collapse)
  const tilt=-.073-.273*sleep-.1*stride+.117*lift+.23*high-.49*hit+.136*recoil
             -.169*slash+.271*hurt+.235*burst-.23*peel+.134*rain+.38*gasp-.904*collapse
  const twist=.063*sway+.16*stride*cos(phase)-.703*wind+.99*slash*(2*cross-1)+.26*hurt
  const roll=.036*breath+.048*walk+.091*slash-.208*hurt+.13*end
  const spine=canEuler(tilt,twist,roll)
  const rib=(x:number,y:number,z:number)=>canAdd(chest,canRot(spine,canV(x,y,z)))
  pose(300,chest,spine)

  // The head moves first during the awakening. Its two escapements turn
  // independently as the load transfers from porcelain to the furnace.
  const wakeHead=waking ? hold(.094,.256,.396,.675) : 0
  const look=-.128-.392*sleep+.426*wakeHead+.231*lift+.308*rain-.307*peel+
             .547*burst+.139*high-.233*hit-.25*hurt+.39*gasp-.16*collapse
  const head=canMul(spine,canEuler(look+.033*breath+.019*tremor,
                 -.58*twist+.091*sin(.78*time)*alive,.054*sway+.226*wakeHead-.271*hurt))
  const face=rib(0,.967+.036*pulse,-.246)
  const focus=(x:number,y:number,z:number)=>canAdd(face,canRot(head,canV(x,y,z)))
  pose(301,face,head)
  pose(390,focus(0,0,dying ? .42*ramp(.481,.784) : 0),head)
  pose(306,face,head)
  const drive=time*.086
  const whirl=changing ? 2*pi*ramp(.251,.986) : 0
  const clock=canMul(spine,canEuler(.119+.084*breath,.103*sway-.21*twist))
  const orbit=rib(0,1.008,.314)
  pose(304,orbit,canMul(clock,canEuler(0,0,drive+whirl)))
  pose(305,rib(0,1.008,.245),canMul(clock,canEuler(0,0,-1.92*drive-2*whirl+.12*sin(time*1.66)*alive)))

  const coat=canV(side*.48,2.495+.018*rise-.48*sleep-.324*hit-.818*end-1.117*collapse,
                  .034+.11*stride+.178*collapse)
  const belt=canEuler(0,.32*twist)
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

  for(let i=0;i<2;i++){
    const s=i ? 1 : -1
    const shake=sin(2.19*time+i*2.13)*alive
    const footPhase=(phase+i*pi)%(2*pi)
    const swing=footPhase<pi ? sin(footPhase) : 0
    // During stance the offset increases at exactly the speed of the root.
    const run=footPhase<pi ? 1-2*canRamp(footPhase,0,pi) : -1+2*(footPhase-pi)/pi
    pose(318+i,canV(s*.372,.26*swing*stride-.029,.016+1.3*stride*run),
         canEuler(.263*swing*stride,-s*.13-.041*walk))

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
    pose(302+i,porcelain,{x:q.x/n,y:q.y/n,z:q.z/n,w:q.w/n})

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
      pose(350+3*i+k,hinge,q)
    }
    const pipeAngle=.389+.076*shake+.173*opening+.408*torn+.475*collapse
    const organ=canMul(spine,canEuler(-.071+.058*sway,s*.15,-s*pipeAngle))
    const support=rib(.847*s,.317,.346)
    pose(356+i,support,organ)
    const hanger=canAdd(support,canRot(organ,canV(s*.466,.64,-.145)))
    pose(358+i,hanger,canEuler(.164*stride+.18*shake+.431*hit,.39*twist,s*(.104+.082*shake)))

    // Solve the elbow from a wrist target. Keep the two bone lengths fixed
    // even during the turn across the player or the two-handed impact.
    const shoulder=rib(.823*s,.269,.012)
    const breathing=.128*shake+.099*sway*s
    let at=canV(s*(1.523+.072*shake)+.087*walk,1.617+breathing+.302*i,
                -.853+.353*s*stride*cos(phase)-.116*i)
    const aim=(target:Vec3,a:number)=>{at=canLerp(at,target,a)}
    aim(canV(s*.239,1.432+.191*i,-1.34),sleep)
    aim(canV(s*2.904,4.104+.207*i,-.946),lift)
    aim(canV(s*1.78,5.628+.131*shake,-1.114),rain)
    aim(canV(s*.765,5.766,-.679),Math.min(1,high+hit))
    aim(canV(s*.866,.184+.112*recoil,-2.16),hit)
    at=canV(at.x,at.y,at.z-1.641*4*high*(1-high)+1.018*4*rain*(1-rain))
    if(i){
      const arc=1.437-2.805*cross
      aim(canV(2.919,2.964,.538),wind)
      aim(canV(3.128*sin(arc),1.441+.23*sin(2*pi*cross),-2.862*cos(arc)-.318),slash)
    }else{
      aim(canV(-.627,2.447,-1.283),wind)
      aim(canV(-1.983,2.688,1.543),slash)
    }
    aim(canV(s*(1.631+.646*i),2.672,.57),hurt)
    aim(focus(s*.452,-.074,-.42),peel)
    at=canV(at.x,at.y,at.z-.94*4*peel*(1-peel))
    aim(canV(s*3.401,3.97+.16*i,-1.132),burst)
    aim(canV(s*.641,4.814,-1.837),gasp)
    aim(canV(s*1.636,.184,-1.891-.284*i),end)
    const spread=lift+rain+burst+gasp
    const flat=1-(1-hit)**2*(1-end)**2
    const pitch=.314+.133*shake+.554*sleep+1.291*lift+2.339*rain+2.388*high+
                1.029*slash+2.489*peel+1.278*burst+1.76*gasp
    const twistHand=s*(.448+.148*sway-.47*rain-.47*high-.61*peel)
    const palm=canMul(canEuler(pitch*(1-flat)+pi*.5*flat,-s*.157+.347*slash,
                               s*(.124+.47*spread-.66*sleep)*(1-flat)),
                      canEuler(0,twistHand*(1-flat)+s*pi*flat))
    const socket=canRot(palm,canV(0,.236,0))
    const wanted=canAdd(canAdd(at,socket),shoulder,-1)
    const reach=canUnit(wanted), extent=Math.max(.31,Math.min(2.741,canLength(wanted)))
    const wrist=canAdd(shoulder,reach,extent)
    const hand=canAdd(wrist,socket,-1)
    const hint=canV(s*(1.46+.55*rain),.23+.46*hit-.94*peel,1.041-.51*peel)
    const sideAxis=canUnit(canAdd(hint,reach,-canDot(hint,reach)))
    const along=(extent*extent+1.337*1.337-1.419*1.419)/(2*extent)
    const elbow=canAdd(canAdd(shoulder,reach,along),sideAxis,Math.sqrt(Math.max(0,1.337*1.337-along*along)))
    pose(312+i,shoulder,canDown(canAdd(elbow,shoulder,-1)))
    pose(314+i,elbow,canDown(canAdd(wrist,elbow,-1)))
    pose(310+i,hand,palm)
    const swingCloth=.2*shake-.343*stride-.57*slash
    const pendulum=canDrape(elbow.y-.139,1.379,-.303,.19+.106*breath+.401*hit+.96*collapse)
    pose(316+i,elbow,canEuler(swingCloth,.44*s,s*pendulum))

    // Each of the ten fingers has a separate knuckle, middle and tip.
    for(let k=0;k<5;k++){
      const thumb=k===4
      const chord=sin(2.798*time+1.48*k+i*1.83)*alive
      const fan=thumb ? -.889 : (k-1.5)*(.196+.189*spread+.056*wind)
      const grip=(.301+.086*chord+.114*sleep+.076*k+.384*wind+.354*peel+
                  .574*high+.13*hurt-.255*spread)*(1-flat)
      const local=thumb ? canV(-s*.168,.028,-.044) : canV(s*(k-1.5)*.117,-.185,-.022)
      let joint=canAdd(hand,canRot(palm,local)), finger=palm
      for(let j=0;j<3;j++){
        finger=canMul(finger,canEuler(grip*(j===1 ? 1.22 : .64),0,j===0 ? s*fan : 0))
        pose(320+i*15+k*3+j,joint,finger)
        joint=canAdd(joint,canRot(finger,canV(0,j===0 ? -.286 : -.211,.008)))
      }
    }
  }
}
