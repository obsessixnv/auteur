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
function clearShot(g:Tide,eye:Vec3,focus:Vec3,iris:number=0) {
  const scale=blocked(g,focus,eye,.23)
  if(scale<.22) shot(g,offset(focus,g.p.yaw,-1.7,.73,1.08),focus,iris)
  else shot(g,midway(focus,eye,scale),focus,iris)
}
function floorClip(a:Vec3,b:Vec3) {
  for(let i=1;i<=12;i++) {
    const t=i/12
    const q=midway(a,b,t)
    const deck=deckAt(q.x,q.y,q.z,1.6)
    if(deck>=0 && q.y-heightAt(FLOORS[deck],q.x,q.z)<.24) return (i-1)/12
  }
  return 1
}
// The shoulder pivot can peek around a thin jamb before the diver can.
// Check the actual sightline. Limit the angle between aim and torso after
// shortening the camera. This preserves manual look-up even near the floor.
function freeView(g:Tide,from:Vec3,to:Vec3) {
  const centre=above(g.p,1.08)
  const contact=blocked(g,centre,from,.12)
  let eye=contact>=1?from:midway(centre,from,contact*.93)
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
  shot(g,eye,midway(to,core,correct))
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
// Ease a fast orbit only while that leaves a clear view of both actors.
// Snap to the new shot on a cut or a retry from elsewhere in the castle.
function settleDuel(g:Tide,eye:Vec3,player:Vec3,foe:Vec3) {
  const delta=gap(eye,g.eye)
  if(delta<.15 || delta>3.1) return eye
  const eased=midway(g.eye,eye,Math.min(.78,.41/delta))
  const a=gap(eased,player),b=gap(eased,foe),c=gap(player,foe)
  if(a<2.1 || b<2.1 || a*a+b*b-c*c<a*b*.74 ||
     blocked(g,eased,above(player,-.13),.15)<1 ||
     blocked(g,eased,above(player,.41),.15)<1 ||
     blocked(g,eased,foe,.1)<1 || floorClip(player,eased)<1) return eye
  return eased
}
function follow(g:Tide) {
  const {s,p}=g
  const lock=live(g,s.aim)?g.actors[s.aim]:undefined
  const sprint=Math.sqrt(p.vx*p.vx+p.vz*p.vz)>4.4 && ready(p)
  const span=s.mode===Mode.falling||s.mode===Mode.retry?4.22:
    crossing(g)?4.69:lock&&boss(lock)?4.72:lock?4.22:sprint?3.89:3.47
  const offsetY=s.mode===Mode.retry||s.mode===Mode.falling?.74:lock?1.29:1.26
  const h=p.y+offsetY
  s.camera_y=Math.abs(s.camera_y-h)>1.65?h:blend(s.camera_y,h,crossing(g)?.27:.24)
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
  s.orbit=lock&&!crossing(g)?duelArc(g,lock,pivot,axis,pitch,span):toward(s.orbit,0,.064)
  const yaw=axis+s.orbit
  const direction=point(Math.sin(yaw)*Math.cos(pitch),-Math.sin(pitch),-Math.cos(yaw)*Math.cos(pitch))
  const shoulder=lock?.09:crossing(g)||pitch<-.45||pitch>.67?.54:shoulderRoom(g,pivot,yaw,direction,span,.54)
  const available=blocked(g,pivot,offset(pivot,yaw,0,shoulder),.27)
  s.side=toward(s.side,shoulder*available,.079)
  s.side=Math.min(s.side,shoulder*available)
  if(s.side<0) s.side*=blocked(g,pivot,offset(pivot,yaw,0,s.side),.249)
  const side=offset(pivot,yaw,0,s.side)
  const ideal=point(side.x-direction.x*span,side.y-direction.y*span,side.z-direction.z*span)
  const clipped=span*Math.min(blocked(g,side,ideal,.243),floorClip(side,ideal))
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
  if(crossing(g)) {
    const t=p.t,reach=spanTime(t,4,26)*(1-spanTime(t,71,98))
    const across=spanTime(t,46,57)*(1-spanTime(t,59,76))
    const dir=s.hook===-1?Math.PI/2:-Math.PI/2
    const to=midway(above(p,1.08),castGoal(g),.34)
    const chase=offset(p,dir,-4.43+across*1.39,1.85+across*3.67,1.72+across*.64)
    const wide=midway(bounce,chase,reach)
    // An angled view over the gorge keeps the ring, the glove and the
    // running length of chain visible. Contract it if an arch intervenes.
    const clear=blocked(g,pivot,wide,.23)
    let flightEye=clear>=1?wide:midway(bounce,wide,unit(clear-.32))
    if(blocked(g,above(p,1.28),flightEye,.16)<1) flightEye=bounce
    shot(g,flightEye,midway(focus,to,reach))
  } else if(lock) {
    // When looking down from a wall, angularly centre the visible torsos.
    // Equal distances in world space would bias the view to the far fighter.
    const leadTarget=chest(lock),playerTarget=above(p,1.17)
    const settled=settleDuel(g,bounce,playerTarget,leadTarget)
    const a=gap(settled,playerTarget),b=gap(settled,leadTarget)
    const framed=midway(playerTarget,leadTarget,a/Math.max(.001,a+b))
    shot(g,settled,framed)
  } else freeView(g,bounce,focus)
}
