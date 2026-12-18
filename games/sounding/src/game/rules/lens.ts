/** A shoulder camera shortens on first contact, then eases out. A close
 * obstruction raises the pivot over the shoulder and keeps looking ahead.
 * The view and focus requests use the same metre scale as the weapons.
 */
function shot(g:Tide,from:Vec3,to:Vec3,iris:number=0,fov:number=53) {
  g.s.dof=Math.max(.31,gap(from,to))
  g.s.iris=iris
  g.eye=from; g.lookAt=to
  g.w.view(1)!.look(from,to,fov)
}
// Keep a short boom out of the diver, including on the way round a post.
// Try the direct path, the space above the shoulder, then either side.
// A clear view takes priority when none of the short steps will fit.
function settleFree(g:Tide,from:Vec3,body:Vec3,manual:number) {
  const {p,eye:old}=g
  const radius=gap(old,body)
  const step=Math.max(manual*radius,Math.min(.33,radius*.102))
  if(from.y<p.y+.1) from=point(from.x,p.y+.1,from.z)
  if(gap(old,from)<=step && blocked(g,old,from,.06)>=1) return from
  const arc=bearing(body,old),over=above(body,1.55)
  for(const q of [from,over,offset(old,arc,0,1,.45),offset(old,arc,0,-1,.45)]) {
    const pace=q===from||q===over?step:.25
    let eye=midway(old,q,unit(pace/Math.max(.001,gap(old,q))))
    const reach=gap(eye,body)
    if(reach<.84) eye=midway(body,eye,.84/Math.max(.001,reach))
    const deck=deckAt(eye.x,eye.y,eye.z,1.6)
    const floor=deck>=0?heightAt(FLOORS[deck],eye.x,eye.z)+.25:p.y+.1
    eye=above(eye,Math.max(0,floor-eye.y,p.y+.1-eye.y))
    if(gap(eye,body)>.68 && blocked(g,old,eye,.06)>=1 &&
       blocked(g,body,eye,.1)>=1 && blocked(g,above(p,1.58),eye,.09)>=1 &&
       floorClip(body,eye)>=1) return eye
  }
  return from
}
// A film can hand back a nearby lock, as when the tide rises.
// Preserve that glide while still cutting back from distant scenes.
function continuousView(g:Tide,from:Vec3) {
  return g.w.value('mode')===Mode.explore || (g.s.aim!==0 && gap(g.eye,from)<=3.1)
}
// A short boom magnifies every step of the eye. Bound the pan as well
// as the travel, with room for a deliberate turn of the mouse or stick.
// The requested yaw and pitch still drive movement and attacks immediately.
function playShot(g:Tide,from:Vec3,to:Vec3,fov:number=53) {
  const {s,p,w}=g
  if(s.mode!==Mode.explore || !continuousView(g,from) || (crossing(g) && p.t>=30))
    return shot(g,from,to,0,fov)
  const v=w.view(1)!,previous=w.value('aim')
  const yaw=radians(s.yaw-w.value('yaw')),pitch=s.pitch-w.value('pitch')
  const manual=s.aim||previous?0:Math.sqrt(yaw*yaw+pitch*pitch)
  const body=above(p,1.04)
  if(!s.aim) from=settleFree(g,from,body,manual)
  // Compare the old and new axes at the same focus distance. Ease into
  // a fresh lock only while both actors stay inside the composition.
  const span=Math.max(.001,gap(from,to))
  const k=span/Math.max(.001,gap(v.position,v.target))
  const prev=point(from.x+(v.target.x-v.position.x)*k,
                   from.y+(v.target.y-v.position.y)*k,
                   from.z+(v.target.z-v.position.z)*k)
  // A low sidestep takes the helmet to one side. Near the deck,
  // bias the pan towards the live pose while keeping the shoulders in.
  if(!s.aim && p.act===Act.dodge && p.frame && s.pitch<-.3) {
    const focus=midway(p.frame.head,p.frame.chest,.4)
    const posed=midway(from,focus,span/Math.max(.001,gap(from,focus)))
    to=midway(to,posed,.52*spanTime(-s.pitch,.3,.7))
  }
  const turn=gap(to,prev)/span
  const budget=s.aim===previous?Math.max(.111,manual):.058
  if(turn>budget && turn<1.6) {
    const pan=midway(prev,to,budget/turn)
    const reach=gap(from,pan)
    const framed=(q:Vec3)=>gap(pan,midway(from,q,reach/Math.max(.001,gap(from,q))))<reach*.56
    if(!s.aim || (framed(body) && framed(chest(g.actors[s.aim])))) to=pan
  }
  if(!s.aim && !s.target_lock) {
    // Leave room above and below the centre for the helmet and harness.
    const centre=above(p,1.3),range=gap(from,centre),reach=gap(from,to)
    const axis=midway(from,centre,reach/Math.max(.001,range))
    const error=gap(axis,to)/Math.max(.001,reach)
    const room=Math.max(.01,.44-.31/Math.max(.5,range))
    if(error>room) to=midway(axis,to,room/error)
    fov=Math.max(fov,53+15*(1-spanTime(range,1,2.4)))
  }
  shot(g,from,to,0,toward(v.fov,fov,1))
}
function clearShot(g:Tide,eye:Vec3,focus:Vec3,iris:number=0) {
  const scale=blocked(g,focus,eye,.23)
  if(scale<.22) shot(g,offset(focus,g.p.yaw,-1.7,.73,1.08),focus,iris)
  else shot(g,midway(focus,eye,scale),focus,iris)
}
function floorClip(a:Vec3,b:Vec3) {
  // The font throws eight opaque streams above the waterline. Keep
  // the lens clear of the spray without turning water into a solid.
  const [x,y,z,r]=FEATURES.pool,spill=r-.89
  for(let i=1;i<=12;i++) {
    const t=i/12
    const q=midway(a,b,t)
    const dx=q.x-x,dz=q.z-z
    if(q.y>=y && q.y<y+2.52 && dx*dx+dz*dz<spill*spill) return (i-1)/12
    const deck=deckAt(q.x,q.y,q.z,1.6)
    if(deck>=0 && q.y-heightAt(FLOORS[deck],q.x,q.z)<.24) return (i-1)/12
  }
  return 1
}
// When backing up to the face of a tall wall, a short boom would see
// little beyond the boots. Slide along that face for an oblique view.
// During release, keep some of the duel angle until the eye catches up.
function wallView(g:Tide,from:Vec3,to:Vec3) {
  const {s,p}=g
  if(s.mode!==Mode.explore || s.pitch<-.24 || s.pitch>.65) return false
  const length=Math.min(s.cam,dist2(p,from))
  // Let the lens close gradually while the boom clears the corner.
  const settle=Math.max(0,unit((g.w.view(1)!.fov-53)/8)-.061)
  const release=Math.max(settle,spanTime(Math.max(Math.abs(s.orbit),s.target_lock),0,.39))
  let amount=(1-spanTime(length,1.42,2.78))*spanTime(s.pitch,-.24,.04)*(1-spanTime(s.pitch,.42,.65))
  if(amount<=0 && release<=0) return false
  const centre=above(p,1.11),head=above(p,1.58)
  const yaw=s.yaw-s.target_lock*.35
  const forward=Math.sin(yaw),north=-Math.cos(yaw)
  const ideal=offset(centre,yaw,-2.62,0,1.36)
  const amountFree=blocked(g,centre,ideal,.22)
  if(amountFree>=1 && release<=0) return false
  const near=midway(centre,ideal,amountFree*.94)
  let winner=from,merit=-Infinity
  for(const sign of [-1,1]) for(const dir of [0,1]) {
    const goal=point(dir?near.x+forward*.75:centre.x+sign*2.7,ideal.y,dir?centre.z+sign*2.7:near.z+north*.75)
    const a=blocked(g,centre,goal,.20)
    const eye=midway(centre,goal,a)
    const width=dist2(eye,centre)
    if(width<2.32 || blocked(g,head,eye,.13)<1 || floorClip(centre,eye)<1) continue
    const front=(centre.x-eye.x)*forward+(centre.z-eye.z)*north
    const score=front+.23*width-Math.min(3.8,gap(eye,g.eye))*.25
    if(score>merit) { winner=eye; merit=score }
  }
  amount*=spanTime(merit,.17,1.36)*(1-spanTime(amountFree,.79,1))
  if(amount<=0 && release<=0) return false
  const eye=midway(from,winner,amount)
  const change=gap(g.eye,eye)
  if(blocked(g,centre,eye,.1)<1 || blocked(g,head,eye,.09)<1 || floorClip(centre,eye)<1) return false
  const facing=dist2(eye,centre)>2.05?steer(bearing(eye,centre),yaw,1.54):yaw
  const mark=offset(centre,facing,5,0,-Math.tan(s.pitch)*3)
  const a=gap(eye,centre),b=gap(eye,mark)
  const centreline=midway(centre,mark,a/Math.max(.001,a+b))
  const aim=midway(to,centreline,Math.max(release,amount))
  const dist=gap(eye,aim)
  const core=midway(eye,centre,dist/Math.max(.001,a))
  const error=gap(aim,core)/Math.max(.001,dist)
  const motion=spanTime(change,.38,1.8)
  const steep=spanTime(Math.abs(eye.y-centre.y)/Math.max(.001,a),.54,.8)
  const squeeze=spanTime(Math.abs(eye.y-centre.y)/Math.max(.001,a),.4,.65)*motion*spanTime(settle,0,.24)
  const angle=blend(.58,.368+.24*squeeze,steep)
  const correction=unit(1-angle/Math.max(.001,error))
  playShot(g,eye,midway(aim,core,correction),53+8*Math.max(amount,settle,motion)+17*squeeze)
  return true
}
// The shoulder pivot can peek around a thin jamb before the diver can.
// Check the actual sightline. Limit the angle between aim and torso after
// shortening the camera. This preserves manual look-up even near the floor.
function freeView(g:Tide,from:Vec3,to:Vec3,cut:boolean) {
  const centre=above(g.p,1.08)
  const contact=blocked(g,centre,from,.12)
  let eye=contact>=1?from:midway(centre,from,contact*.93)
  if(!cut && wallView(g,eye,to)) return
  const rise=(1-spanTime(dist2(eye,centre),.60,.84))*
             (1-spanTime(gap(eye,centre),.91,1.24))
  if(rise>0) {
    const over=above(eye,Math.max(1.55,1.94+centre.y-eye.y)*rise)
    const overLine=blocked(g,centre,over,.16)
    eye=midway(centre,over,overLine)
    if(overLine<1 && gap(eye,centre)<.94) {
      const open=above(centre,1.76)
      const lifted=midway(centre,open,blocked(g,centre,open,.16))
      eye=midway(eye,lifted,1-spanTime(gap(eye,centre),.66,.94))
    }
  }
  const a=gap(eye,to),b=gap(eye,centre)
  const core=midway(eye,centre,a/Math.max(.0001,b))
  const error=gap(core,to)/Math.max(.0001,a)
  const correct=unit(1-.29/Math.max(.0001,error))
  playShot(g,eye,midway(to,core,correct))
}
// A railing can be low enough to see the other fighter, yet high enough
// to pin the lens to the player's back. Check the boom and both sightlines
// from a few neighbouring directions before resorting to an overhead shot.
// The correction affects the picture only. Dodges still follow the lock.
function duelArc(g:Tide,lock:Fighter,centre:Vec3,axis:number,pitch:number,span:number) {
  const {s,p}=g
  const body=above(p,1.04),head=above(p,1.58),goal=chest(lock)
  const stride=point(body.x+p.vx*.12,body.y,body.z+p.vz*.12)
  const anticipate=dist2(stride,body)>.45 && blocked(g,body,stride,.24)===1
  const lift=Math.sin(pitch)*span,reach=-Math.cos(pitch)*span
  const merit=(arc:number)=>{
    const yaw=axis+arc
    const side=offset(centre,yaw,0,.09)
    if(blocked(g,centre,side,.37)<1) return -4
    const spot=offset(side,yaw,reach,0,lift)
    const fraction=Math.min(blocked(g,side,spot,.37),floorClip(side,spot))
    const eye=midway(side,spot,fraction)
    const mask=blocked(g,body,eye,.24)<1 || blocked(g,head,eye,.24)<1 || blocked(g,goal,eye,.09)<1
    const approaching=anticipate && blocked(g,stride,eye,.33)<1
    // The bisector fits a smaller arc than the whole 83° horizontal field
    // so the blade, cloak and a wide enemy silhouette have room to move.
    const a=gap(eye,body),b=gap(eye,goal),c=gap(body,goal)
    const cosine=(a*a+b*b-c*c)/Math.max(.001,2*a*b)
    const crop=1-spanTime(cosine,.19,.56)
    const stacked=1-spanTime(Math.abs(arc-s.target_lock),.21,.66)
    return Math.min(3.84,span*fraction)-stacked*.61-(mask?2.45:0)-
           Math.abs(arc)*.38-Math.abs(arc-s.orbit)*.6-(approaching?1.32:0)-crop*.17
  }
  const home=merit(0)
  if(home>3.53 && !anticipate) return toward(s.orbit,0,.032)
  let best=0,score=home
  for(const arc of [s.orbit,.24,-.24,.49,-.49,.78,-.78,1.03,-1.03,1.49,-1.34,1.76,1.93,2.2]) {
    const value=merit(arc)
    if(value>score) { score=value; best=arc }
  }
  return toward(s.orbit,best,p.act===Act.dodge?.217:.115)
}
// A narrow pier can pass between the shoulder and the lens as the diver
// rounds a corner. Retract the lateral offset before shortening the boom.
function shoulderRoom(g:Tide,pivot:Vec3,yaw:number,dir:Vec3,span:number,request:number) {
  const room=(shift:number)=>{
    const start=offset(pivot,yaw,0,shift)
    if(blocked(g,pivot,start,.249)<1) return 0
    const end=point(start.x-dir.x*span,start.y-dir.y*span,start.z-dir.z*span)
    return span*blocked(g,start,end,.42)
  }
  const full=room(request)
  if(full>=2.78) return request
  let best=request,score=full
  for(const shift of [.27,0,-.27,-.54,-.84]) {
    const space=room(shift)-Math.abs(shift-request)*.62
    if(space>score) { score=space; best=shift }
  }
  return best
}
// The pivot is ahead of the diver. A clear ray to that pivot can still
// pass through a column on its way to the helmet. When the shot is lost,
// step around the two fighters from the last clear side of the column.
function openDuel(g:Tide,eye:Vec3,player:Vec3,foe:Vec3) {
  const centre=midway(player,foe,.37)
  const high=above(player,.41),low=above(player,-.14)
  const c=gap(player,foe)
  const quality=(q:Vec3)=>{
    const a=gap(q,player),b=gap(q,foe)
    if(a<1.78 || b<1.78 || a*a+b*b-c*c<a*b*.76 ||
       Math.abs(player.y-q.y)>a*.74 || Math.abs(foe.y-q.y)>b*.79) return -1
    if(blocked(g,q,low,.13)<1 || blocked(g,q,high,.13)<1 ||
       blocked(g,q,foe,.09)<1 || floorClip(player,q)<1) return -1
    return Math.min(a,b,3.8)
  }
  if(quality(eye)>0) return eye
  // When the pair drifts towards the horizontal limits, gain a little
  // height on this side before searching the other side of a post.
  if(gap(g.eye,centre)<5.2) {
    for(const rise of [0,.28,.53]) {
      const higher=above(g.eye,rise)
      if(higher.y-player.y<=2.65 && quality(higher)>0) return higher
    }
  }
  const heading=bearing(centre,g.eye)
  let best=eye,score=-Infinity
  for(const arc of [0,.16,-.16,.35,-.35,.61,-.61,.91,-.91,1.22,-1.22,1.65,-1.65,2.1,-2.1,2.57,-2.57,3.14]) {
    const far=offset(centre,heading+arc,4.27,0,1.38)
    const length=blocked(g,centre,far,.29)
    const side=midway(centre,far,length)
    const room=quality(side)
    if(room<0) continue
    const merit=room-Math.min(7,gap(side,g.eye))*.79-gap(side,eye)*.15
    if(merit>score) { score=merit; best=side }
  }
  return best
}
// If a direct step would cut the corner of a pillar, pull in and up
// before extending again. Keep both sight lines on the way round.
function settleDuel(g:Tide,eye:Vec3,player:Vec3,foe:Vec3) {
  const delta=gap(eye,g.eye)
  if(delta<.15 || !continuousView(g,eye)) return eye
  const pace=g.s.aim===g.w.value('aim')?.101:.062
  const speed=Math.min(.39,pace*Math.min(gap(g.eye,player),gap(g.eye,foe)))
  const centre=above(midway(player,foe,.32),2.27)
  for(const amount of [0,.38,.72,1]) {
    const next=midway(eye,centre,amount)
    const eased=midway(g.eye,next,Math.min(.60,speed/Math.max(.001,gap(g.eye,next))))
    const a=gap(eased,player),b=gap(eased,foe),c=gap(player,foe)
    if(a<1.6 || b<1.6 || a*a+b*b-c*c<a*b*.76 ||
       blocked(g,g.eye,eased,.08)<1 ||
       blocked(g,eased,above(player,-.13),.15)<1 ||
       blocked(g,eased,above(player,.41),.15)<1 ||
       blocked(g,eased,foe,.10)<1 || floorClip(player,eased)<1) continue
    return eased
  }
  return eye
}
function follow(g:Tide,cut:boolean=false) {
  const {s,p}=g
  const lock=live(g,s.aim)?g.actors[s.aim]:undefined
  const sprint=Math.sqrt(p.vx*p.vx+p.vz*p.vz)>4.4 && ready(p)
  // Open the shot before the red crescent reaches the top of the arc.
  // The full boom still checks the walls. Keep the floor and boots in
  // view so the diver can judge the moment to step under the hook.
  const overhead=lock && boss(lock) && lock.act===Act.strike
    ?spanTime(fraction(lock),0,.278)*(1-spanTime(fraction(lock),.496,.866)):0
  const inFlight=crossing(g)
  const travel=inFlight?spanTime(p.t,4,26)*(1-spanTime(p.t,p.total-27,p.total)):0
  const free=sprint?3.89:3.47
  const span=s.mode===Mode.falling||s.mode===Mode.retry?4.22:
    inFlight?blend(free,4.69,travel):lock&&boss(lock)?4.72+1.25*overhead:lock?4.22:free
  const offsetY=s.mode===Mode.retry||s.mode===Mode.falling?.74:lock?1.29:1.26
  const h=p.y+offsetY
  s.camera_y=Math.abs(s.camera_y-h)>1.65?h:blend(s.camera_y,h,inFlight?.27:.24)
  const bob=ready(p)?Math.sin(p.gait*TAU_TIDE/1.16)*.017*unit(Math.sqrt(p.vx*p.vx+p.vz*p.vz)/3):0
  // At sword distance a camera directly behind the player would put one
  // silhouette over the other. Arc around a pivot inside the duel. Movement
  // still uses the line to the opponent, preserving radial dodge controls.
  const range=lock?dist2(p,lock):0
  const factor=lock?1-spanTime(range,1.9,8.35):0
  const framing=lock?.128+factor*.93:0
  s.target_lock=toward(s.target_lock,framing,.045)
  const root=point(p.x,s.camera_y+bob,p.z)
  const leadIn=lock?Math.min(range*.42,1.33)*factor:0
  const pivot=offset(root,s.yaw,leadIn)
  const pitch=s.mode===Mode.retry||s.mode===Mode.falling?.42:s.pitch+s.target_lock*.091
  const axis=s.yaw-s.target_lock
  s.orbit=lock&&!inFlight?duelArc(g,lock,pivot,axis,pitch,span):toward(s.orbit,0,.064)
  const yaw=axis+s.orbit
  const direction=point(Math.sin(yaw)*Math.cos(pitch),-Math.sin(pitch),-Math.cos(yaw)*Math.cos(pitch))
  const shoulder=lock?.09:inFlight||pitch<-.45||pitch>.67?.54:shoulderRoom(g,pivot,yaw,direction,span,.54)
  const available=blocked(g,pivot,offset(pivot,yaw,0,shoulder),.27)
  s.side=toward(s.side,shoulder*available,shoulder<s.side?.173:.079)
  s.side*=blocked(g,pivot,offset(pivot,yaw,0,s.side),.249)
  const side=offset(pivot,yaw,0,s.side)
  const ideal=point(side.x-direction.x*span,side.y-direction.y*span,side.z-direction.z*span)
  const clipped=span*Math.min(blocked(g,side,ideal,lock?.42:.243),floorClip(side,ideal))
  s.cam=Math.min(clipped,toward(s.cam,span,clipped>s.cam?.083:.22))
  const tuck=1-spanTime(s.cam,.43,2.24)
  const tight=lock?1-spanTime(s.cam,1.34,3.14):0
  // At close quarters the back of the diver can fill the lens. Gain
  // elevation and aim towards the floor just in front of the boots.
  const tucked=midway(side,root,tuck*.79)
  const sky=lock?0:spanTime(-pitch,.07,.63)*spanTime(s.cam,.54,1.09)
  const high=above(tucked,Math.max(1.74*tuck*(1-sky),1.94*tight))
  const eye=point(high.x-direction.x*s.cam,high.y-direction.y*s.cam,high.z-direction.z*s.cam)
  const safe=midway(tucked,eye,blocked(g,tucked,eye,.16))
  const lead=blend(lock?Math.max(1.48,Math.min(3.21,dist2(p,lock)*.45)):2.32,.56,tuck)
  const focus=point(tucked.x+direction.x*lead,tucked.y+direction.y*lead-.37*tuck,tucked.z+direction.z*lead)
  const t=g.w.tick
  const bounce=offset(safe,yaw,Math.sin(t*2.7)*s.shake*.46,Math.sin(t*3.1)*s.shake,Math.cos(t*2.49)*s.shake*.79)
  if(inFlight) {
    // Stay between the jambs until the eye has passed the first arch.
    // The diver can launch from either edge and several metres back.
    const ring=castGoal(g),sign=s.hook===-1?1:-1
    const run=(p.x-ring.x)*sign
    const across=spanTime(run,-4.95,-.22)*(1-spanTime(run,-.22,2.1))
    const to=midway(above(p,1.08),ring,.34)
    const chase=point(p.x-4.43*sign,p.y+1.72+across*.64,ring.z+sign*(1.72+across*2.7))
    const wide=midway(bounce,chase,travel)
    // At a glancing launch the diver may brush a pier. Check the full
    // sightline and give the lens extra clearance beyond the shoulder.
    const clear=blocked(g,midway(pivot,wide,.12),wide,.23)
    let flightEye=clear>=1?wide:midway(bounce,wide,unit(clear-.32))
    if(blocked(g,above(p,1.28),flightEye,.065)<1) flightEye=bounce
    playShot(g,flightEye,midway(focus,to,travel))
  } else if(lock) {
    // When looking down from a wall, angularly centre the visible torsos.
    // Equal distances in world space would bias the view to the far fighter.
    const leadTarget=chest(lock),playerTarget=above(p,1.17)
    const clear=openDuel(g,bounce,playerTarget,leadTarget)
    let position=clear
    const across=midway(playerTarget,leadTarget,.5)
    const lateral=Math.abs(Math.sin(bearing(across,position)-bearing(playerTarget,leadTarget)))
    const reverse=spanTime(gap(position,playerTarget)-gap(position,leadTarget),0,.87)
    const high=(1-spanTime(lateral,.17,.57))*(1-spanTime(range,1.97,3.63))*reverse
    if(high>0) {
      // When the camera is behind the opponent, the shield can hide the
      // diver. Use the open side of the line between their shoulders.
      const axis=bearing(playerTarget,leadTarget)
      let merit=-Infinity,side=position
      for(const sign of [-1,1]) {
        const far=offset(across,axis,1.19,sign*3.57,1.51)
        const peek=midway(across,far,blocked(g,across,far,.29))
        const width=dist2(peek,across)
        if(width<1.38 || blocked(g,playerTarget,peek,.1)<1 || blocked(g,leadTarget,peek,.1)<1) continue
        const score=Math.min(width,2.67)-gap(peek,g.eye)*.43
        if(score>merit) { side=peek; merit=score }
      }
      if(side!==position) {
        const sideView=above(side,Math.max(0,across.y+2.41-side.y))
        const moved=midway(position,sideView,.54*high)
        const raised=point(moved.x,blend(position.y,sideView.y,high),moved.z)
        if(blocked(g,above(playerTarget,-.13),raised,.12)>=1 &&
           blocked(g,above(playerTarget,.41),raised,.12)>=1 &&
           blocked(g,leadTarget,raised,.1)>=1) position=raised
      }
    }
    position=settleDuel(g,position,playerTarget,leadTarget)
    // A turn in progress must not become the next orbit request.
    if(clear!==bounce && position===clear) {
      s.orbit=radians(bearing(position,pivot)-axis)
      s.cam=Math.min(span,gap(position,pivot))
    }
    const a=gap(position,playerTarget),b=gap(position,leadTarget)
    const framed=midway(playerTarget,leadTarget,a/Math.max(.001,a+b))
    // At arm's length leave room for a diving roll or raised helmet.
    const close=1-spanTime(Math.min(a,b),1.9,3.22)
    playShot(g,position,above(framed,.66*overhead),53+Math.max(7.5*overhead,14*close))
  } else freeView(g,bounce,focus,cut)
}
