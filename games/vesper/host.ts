// Share the Cantor's foot-space vectors, quaternions and Hermite ramps.
// Each class owns one contiguous range of IDs within its one hundred.
type HostPose = (id:number,p:Vec3,q:Quat)=>void

function hostChain(pose:HostPose,upper:number,lower:number,a:Vec3,wanted:Vec3,
                   pole:Vec3,first:number,second:number) {
  const d=canAdd(wanted,a,-1)
  const reach=canUnit(d), length=Math.max(.086,Math.min(first+second-.002,canLength(d)))
  const b=canAdd(a,reach,length)
  const axis=canUnit(canAdd(pole,reach,-canDot(pole,reach)))
  const along=(length*length+first*first-second*second)/(2*length)
  const joint=canAdd(canAdd(a,reach,along),axis,Math.sqrt(Math.max(0,first*first-along*along)))
  pose(upper,a,canDown(canAdd(joint,a,-1)))
  pose(lower,joint,canDown(canAdd(b,joint,-1)))
  return {end:b,joint}
}

// The planted foot travels back at the speed of the root. The other
// foot swings forward above the floor during the first half of a cycle.
function hostStep(phase:number,stride:number) {
  const a=phase-2*Math.PI*Math.floor(phase/(2*Math.PI))
  const swing=a<Math.PI ? Math.sin(a) : 0
  const slide=a<Math.PI ? 1-2*canRamp(a,0,Math.PI) : -1+2*(a-Math.PI)/Math.PI
  return {lift:swing,z:stride*slide*.25}
}

function hostHound(pose:HostPose,time:number,phase:number,run:number,t:number,
                   leap:boolean,hurt:number,down:number) {
  const sin=Math.sin,cos=Math.cos,pi=Math.PI
  const ramp=(a:number,b:number)=>canRamp(t,a,b)
  const fold=leap ? ramp(0,.202)*(1-ramp(.228,.373)) : 0
  const fly=leap ? ramp(.221,.494)*(1-ramp(.572,.792)) : 0
  const land=leap ? ramp(.623,.774)*(1-ramp(.786,.996)) : 0
  const bite=leap ? ramp(.062,.416)*(1-ramp(.507,.585)) : 0
  const alive=1-down
  const breath=.022*sin(time*3.1)*alive
  const low=.149*fold+.111*land+.341*down
  const body=canV(.043*run*sin(phase)+.197*down,
                  .593+.519*fly+.141*hurt+breath-low-.164*run*Math.abs(cos(phase)),
                  -.069*(1-run)-.143*fly+.107*fold+.076*hurt)
  const spine=canEuler(.028+.14*fly-.165*land+.26*hurt+.114*run*sin(phase*2),
                       .076*sin(phase)*run+.093*fold,.064*sin(2*time)*alive-1.42*down)
  const rib=(x:number,y:number,z:number)=>canAdd(body,canRot(spine,canV(x,y,z)))
  pose(0,body,spine)
  const head=rib(0,.039+.021*sin(time*2.6)*alive,-.439)
  const jaws=canMul(spine,canEuler(-.133+.27*fold+.237*bite+.127*hurt+.106*down,
                                    .119*sin(time*1.61)*alive,.117*sin(time*2.11)*alive+.41*hurt))
  pose(1,head,jaws)
  const hinge=canAdd(head,canRot(jaws,canV(0,-.039,-.093)))
  pose(2,hinge,canMul(jaws,canEuler(-.118-.637*bite-.124*run-.282*down-.041*sin(3.21*time)*alive)))
  const pelvis=rib(0,.047,.357)
  pose(3,pelvis,canMul(spine,canEuler(0,-.138*sin(phase)*run)))
  for(let k=0;k<4;k++){
    const s=k%2 ? 1 : -1, fore=k<2, sign=fore ? -1 : 1
    const base=fore ? rib(s*.153,.056,-.284) : rib(s*.133,.081,.345)
    const cycle=hostStep(phase+(k%2+Number(!fore))*pi,2.8)
    const x=s*(.175+.089*fold+.133*land+.189*down+.113*fly)
    const foot=canV(x,.067+run*.193*cycle.lift+fly*(fore?.671:.376),
                    (fore ? -.284 : .345)+cycle.z*run+sign*(.61*fly+.243*down+.091*fold))
    const knee=canV(s*(.381+.43*down),.183+1.311*down-.21*fly,-sign*1.176)
    const solved=hostChain(pose,4+k,8+k,base,foot,knee,.446,.434)
    pose(12+k,solved.end,canEuler(.177*cycle.lift*run-.264*fly,
                                  -s*(.158+.47*down),s*.27*fly))
  }
  const knot=canAdd(pelvis,canRot(spine,canV(0,.039,.114)))
  const tail=canEuler(-.261-.414*fold+.412*fly+.096*sin(phase)*run,
                      .388*sin(2.34*time)*alive+1.12*down)
  pose(16,knot,tail)
  pose(17,canAdd(knot,canRot(tail,canV(0,.061,.428))),
       canEuler(.138+.243*sin(2.7*time)*alive-.476*fly,1.02*sin(2.34*time-.716)*alive+1.587*down))
}

function host(w:World,i:number,kind:string,p:Vec3,yaw:number,time:number,phase:number,
              speed:number,action:string,t:number,flash:number):void {
  const root=canEuler(0,yaw)
  const pose:HostPose=(id,at,q)=>{
    const part=w.body(10000+i*100+id)!, v=canAdd(p,canRot(root,at)), face=canMul(root,q)
    part.place(v.x,v.y,v.z)
    part.turn(face.x,face.y,face.z,face.w)
  }
  const sin=Math.sin,cos=Math.cos,pi=Math.PI
  const ramp=(a:number,b:number)=>canRamp(t,a,b)
  const hold=(a:number,b:number,c:number,d:number)=>ramp(a,b)*(1-ramp(c,d))
  const clock=time+1.379*i
  const down=action==="fade" ? ramp(.038,.849) : 0
  const alive=1-down
  const hurt=action==="hurt" ? hold(0,.331,.369,1) : .144*flash*alive
  const run=action==="run" ? canRamp(speed,0,.52) : 0
  if(kind==="hound"){
    hostHound(pose,clock,phase,run,t,action==="leap",hurt,down)
    return
  }

  const heavy=kind==="beadle", singer=kind==="singer"
  const wind=action==="sweep" ? hold(0,.279,.337,.549) : 0
  const sweep=action==="sweep" ? hold(.279,.494,.679,1) : 0
  const cross=action==="sweep" ? ramp(.343,.765) : 0
  const lift=action==="slam" ? hold(.016,.378,.451,.64) : 0
  const smash=action==="slam" ? hold(.451,.64,.707,.996) : 0
  const rain=action==="rain" ? hold(.009,.584,.711,.973) : 0
  const release=action==="rain" ? hold(.563,.673,.726,.891) : 0
  const beat=sin(clock*2.13)*alive, sway=sin(clock*1.331)*alive
  const walk=run*sin(phase), weight=run*cos(phase)
  const lean=heavy ? -.064 : singer ? -.061 : -.237
  const low=heavy ? .472*smash+.142*sweep : .101*sweep
  const crouch=(heavy?.067:.048)*Math.abs(weight)+.07*wind+low
  const hip=canV((heavy?.087:.052)*walk+.066*hurt+.044*down,
                 (heavy?1.156:.868)+.018*beat-crouch-down*(heavy?.819:.553),
                 .011+.076*wind+.037*hurt-.083*smash)
  const chest=singer ? canV(.091*sway,1.782+.088*beat+.187*rain-.979*down,
                            .039-.156*run+.063*hurt) :
              canAdd(hip,canV(.061*sway-.113*wind+.096*sweep*(1-2*cross),
                              (heavy?.532:.352)+.076*lift+.043*hurt+.113*down,
                              -.017-.072*run-.111*sweep-.266*smash+.139*hurt+.244*down))
  const twist=.091*sway+.171*weight-.664*wind+1.125*sweep*(2*cross-1)+.198*hurt
  const spine=canEuler(lean-.109*run+.033*beat-.154*sweep+.211*lift-.516*smash+
                       .119*rain+.348*hurt+(singer?-.49:1.027)*down,
                       twist,.084*walk-.171*hurt+.031*sway+.184*down)
  const rib=(x:number,y:number,z:number)=>canAdd(chest,canRot(spine,canV(x,y,z)))
  const head=heavy ? rib(0,.462,-.119) : singer ? rib(0,.545,-.047) : rib(0,.444,-.117)
  const face=canMul(spine,canEuler((heavy?-.068:singer?-.17:.061)+.142*rain+.391*release+
                   .146*wind-.34*hurt-.33*down+.047*beat,-.73*twist+.086*sway,.083*beat+.239*hurt))
  pose(0,chest,spine)
  pose(1,head,face)

  const relic=rib(0,.011+.036*beat,-.334)
  if(heavy){
    pose(14,rib(0,.137,.338),canMul(spine,canEuler(1.11,0,clock*.673+wind*.745+lift*.974)))
    pose(15,canAdd(head,canRot(face,canV(0,.213,.042))),
         canMul(face,canEuler(.081,clock*.468-.976*wind-1.36*lift)))
  }else if(singer){
    for(let k=0;k<6;k++){
      const angle=k*pi/3, wave=.081*sin(clock*1.693+.818*k)*alive
      const knot=rib(.167*sin(angle),-.443,-.137*cos(angle))
      const trail=canDrape(knot.y-.04,1.153,.173,.091+wave-.164*run*cos(angle)+.269*rain)
      pose(8+k,knot,canEuler(trail,-angle,.076*beat))
    }
    pose(18,canAdd(head,canRot(face,canV(0,.012,.163))),
         canMul(face,canEuler(0,0,.163*clock+1.027*rain)))
  }else{
    pose(14,relic,canMul(spine,canEuler(.026*beat,0,.071*sway)))
  }

  for(let side=0;side<2;side++){
    const s=side ? 1 : -1
    const wave=sin(clock*2.816+side*2.2)*alive
    const shoulder=rib(s*(heavy?.55:singer?.281:.246),heavy?.187:singer?.232:.212,.016)
    if(!singer){
      const step=hostStep(phase+side*pi,heavy?2.4:1.8)
      const foot=canV(s*((heavy?.281:.136)+.087*wind+.123*smash+.087*down),
                      (heavy?.168:.096)+(heavy?.194:.163)*run*step.lift,
                      step.z*run+s*.12*sweep+.35*down)
      const socket=canAdd(hip,canV(s*(heavy?.242:.119),0,0))
      const leg=hostChain(pose,10+side,12+side,socket,foot,canV(s*(.216+.438*down),.1+.77*down,-1.28+.491*down),
                          heavy?.602:.457,heavy?.581:.441)
      pose(8+side,leg.end,canEuler(.238*run*step.lift,-s*(.136+.156*down)))
      const knot=canAdd(hip,canV(s*(heavy?.219:.138),heavy?.031:.053,heavy?-.26:-.227))
      const cloth=canDrape(knot.y-.054,heavy?.814:.887,.097,.14+.344*run*step.lift+.336*run*Math.max(0,-step.z)+.081*wave)
      pose((heavy?18:15)+side,knot,canEuler(cloth,-s*.439,s*.084*wave))
      if(heavy){
        pose(16+side,shoulder,canMul(spine,canEuler(.081*wave-.224*lift,
                                          .171*wave,s*(.226+.232*lift+.094*wind))))
      }
    }else{
      const knot=canAdd(head,canRot(face,canV(s*.141,.204,.089)))
      const trail=canDrape(knot.y-.024,1.647,.263,.173+.272*run+.077*wave+.154*rain)
      pose(14+side,knot,canEuler(-trail,s*.448,s*(.143+.034*wave+.217*rain)))
    }

    // One arm guards the relic. The other crosses the target at mid-sweep.
    let at=heavy ? canV(s*.746,.912+.076*wave,-.492+.367*s*weight) :
           singer ? canV(s*(.673+.048*beat),1.348+.133*wave,-.227-.111*run) :
           canAdd(relic,canRot(spine,canV(s*.168,-.073+.028*wave,-.021)))
    const aim=(target:Vec3,k:number)=>{at=canLerp(at,target,k)}
    if(side===1){
      const arc=1.39-(heavy?2.617:3.022)*cross
      const reach=heavy?1.89:1.324
      aim(canV(reach*.784,heavy?1.93:1.588,.463),wind)
      aim(canV(reach*sin(arc),heavy?1.196:1.097,-reach*cos(arc)-.156),sweep)
    }else if(heavy){
      aim(canV(-.511,1.57,-.876),wind)
      aim(canV(-1.156,1.71,.688),sweep)
      at=canV(at.x-2.541*sweep*(1-sweep),at.y,at.z)
    }
    if(heavy){
      aim(canV(s*.547,2.939,-.474),Math.min(1,lift+smash))
      aim(canV(s*.491,.241,-1.134),smash)
      at=canV(at.x,at.y,at.z-4.047*lift*(1-lift))
    }
    if(singer){
      aim(canV(s*.609,2.982+.051*wave,-.388),rain)
      aim(canV(s*.908,2.586,-.803),release)
      at=canV(at.x,at.y,at.z-2.21*rain*(1-rain))
    }
    aim(canV(s*(heavy?1.136:.778),heavy?1.37:singer?1.45:1.049,singer?-.048:-.212),hurt)
    at=canV(at.x,at.y,at.z-.587*hurt*(1-hurt))
    aim(canV(s*(heavy?.936:.513),heavy?.241:.127,-.351-.145*side),down)
    const pitch=heavy ? .184+.317*wave+1.594*lift+.42*sweep :
                singer ? .384+.236*wave+2.331*rain-.377*release :
                2.156+.139*wave-.976*wind-1.087*sweep
    const flat=1-(1-down)**2*(1-smash)**2
    const hand=canEuler(pitch*(1-flat)+(heavy?0:pi*.5)*flat,
                        -s*(heavy?.131:singer?.361:.719),s*(singer?.47+.354*rain:.095)*(1-flat))
    const socket=canRot(hand,canV(0,heavy?.138:.045,0))
    const pole=canV(s*(heavy?1.15:.92),singer?.079:-.483,1.177)
    const arm=hostChain(pose,4+side,6+side,shoulder,canAdd(at,socket),pole,
                        heavy?.673:singer?.493:.453,heavy?.719:singer?.548:.476)
    pose(2+side,canAdd(arm.end,socket,-1),hand)
    if(singer){
      const drape=canDrape(arm.joint.y-.051,.806,.048,.193+.143*wave+.237*rain)
      pose(16+side,arm.joint,canEuler(-drape,s*.394,s*.193))
    }
  }
}
