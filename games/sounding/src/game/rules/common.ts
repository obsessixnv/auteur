/** Shared length and time conventions. All movement is expressed in metres;
 * velocity is in metres per second. A heading of zero looks north (−Z).
 */
interface FighterInfo {
  id:number
  kind:CastActor['kind']
  role:number
  x:number
  y:number
  z:number
  yaw:number
  sight:number
  band:number
  maxhp:number
  radius:number
  height:number
  posture:number
  pace:number
}

interface Fighter extends Motion {
  i:number
  info:FighterInfo
  frame?:CastFrame
  step:number
  posed:number
}

interface Tide {
  w:World
  pad:Player
  s:Ledger
  actors:Fighter[]
  p:Fighter
  ora:Fighter
  sector:string
  hint:number
  quest:number
  eye:Vec3
  lookAt:Vec3
  caption:number
  bars:number
  shade:number
  title:number
  fx:number
  turn:number
  moving:number
  look:number
  strafe:number
  forward:number
}

const TAU_TIDE = 6.283185307179586
const CALL_IMPACT = 114
const WAVE_SPEED = .196
const Mode = {film:0, explore:1, falling:2, guide:3, choose:4, retry:5, end:6}
const Story = {none:0, wake:1, vow:2, names:3, lookout:4, ora:5, storm:6, kneel:7, seal:8, open:9, ward:10, passage:11}
const U = {rest:1, high:2, relic:3, forge:4, cloister:5, shortcut:6, lookout:7,
           entry:8, quench:9, break:10, register:11, vow:12}

function limit(x:number,a:number,b:number) { return Math.min(b,Math.max(a,x)) }
function unit(x:number) { return limit(x,0,1) }
function glide(t:number) { const j=unit(t); return j*j*(3-2*j) }
function spanTime(x:number,a:number,b:number) { return glide((x-a)/(b-a)) }
function blend(x:number,z:number,a:number) { return x+(z-x)*a }
function toward(x:number,z:number,v:number) { return x+limit(z-x,-v,v) }
function radians(x:number) { return x-TAU_TIDE*Math.floor(x/TAU_TIDE+.5) }
function steer(from:number,to:number,step:number) { return radians(from+limit(radians(to-from),-step,step)) }
function bearing(from:Vec3,to:Vec3) { return Math.atan2(to.x-from.x,from.z-to.z) }
function dist2(a:Vec3,b:Vec3) { const x=b.x-a.x,z=b.z-a.z; return Math.sqrt(x*x+z*z) }
function gap(a:Vec3,b:Vec3) { const x=b.x-a.x,y=b.y-a.y,z=b.z-a.z; return Math.sqrt(x*x+y*y+z*z) }
function point(x:number,y:number,z:number):Vec3 { return {x,y,z} }
function above(a:Vec3,h:number):Vec3 { return point(a.x,a.y+h,a.z) }
function midway(a:Vec3,b:Vec3,t:number):Vec3 { return point(blend(a.x,b.x,t),blend(a.y,b.y,t),blend(a.z,b.z,t)) }
function offset(a:Vec3,yaw:number,forward:number,right:number=0,up:number=0):Vec3 {
  const x=Math.sin(yaw),z=Math.cos(yaw)
  return point(a.x+x*forward+z*right,a.y+up,a.z-z*forward+x*right)
}
function chest(f:Fighter) { return above(f,f.info.height*.64) }
function lateralMotion(f:Fighter) { return f.vx*Math.cos(f.yaw)+f.vz*Math.sin(f.yaw) }
function near(a:Vec3,b:Vec3,r:number) { return Math.abs(a.y-b.y)<1.9 && dist2(a,b)<r }
function quantize(x:number) { return Math.round(x*1e7)/1e7 }
function has(flags:number,index:number) { return (flags & (1<<index))!==0 }

function emit(g:Tide,kind:'spray'|'sparks'|'dust',p:Vec3,dir?:Vec3) {
  if(g.fx<8) {
    g.fx++
    g.w.effect(kind,p,dir)
  }
}
function cue(g:Tide,name:string,p:Vec3,gain:number=1) {
  g.w.soundAt(name,p,unit(gain))
}
function notify(g:Tide,id:number,ticks:number=112) {
  g.s.notice=id
  g.s.notice_time=ticks
}
function noteOnce(g:Tide,slot:number,hint:number,ticks:number=245) {
  const s=g.s
  if(has(s.tutorial,slot) || s.teach_time>65) return
  s.tutorial |= 1<<slot
  s.teach=hint
  s.teach_time=ticks
}
function saved(g:Tide) { g.s.save=1 }
function live(g:Tide,i:number) { return i>0 && i<g.actors.length && g.actors[i].hp>0 }
function boss(f:Fighter) { return f.info.role===4 }
function arming(f:Fighter) { return ACTIONS[f.act].open>0 || f.act===Act.call }
function fraction(f:Fighter) { return f.total>0?unit(f.t/f.total):0 }
function gesture(f:Fighter,action:number,ticks:number=0) {
  f.act=action
  f.t=0
  f.total=ticks||ACTIONS[action].ticks
  f.mask=0
}
function setPlace(f:Fighter,p:Vec3,yaw:number) {
  f.x=p.x; f.y=p.y; f.z=p.z; f.yaw=yaw
  f.vx=0; f.vz=0; f.slide=0
}
function usePressed(g:Tide) {
  return g.pad.pressed('use') || g.pad.pressed('affirm')
}
function nudge(f:Fighter,yaw:number,speed:number) {
  f.slide_yaw=yaw
  f.slide=speed
}

function loadTide(w:World):Tide {
  const s={} as Ledger
  for (const key of LEDGER_FIELDS) s[key]=w.value(key)
  const actors:Fighter[]=[]
  for(let i=0;i<ROSTER.length;i++) {
    const f={i,info:ROSTER[i],step:0,posed:0} as Fighter
    const names=MOTION_NAMES[i]
    for(let n=0;n<names.length;n++) f[MOTION_FIELDS[n]]=w.value(names[n])
    actors.push(f)
  }
  const p=actors[0]
  return {w,s,actors,p,ora:actors[actors.length-1],pad:w.player(1),sector:sectorName(p),
    hint:0,quest:0,eye:w.view(1)!.position,lookAt:w.view(1)!.target,caption:0,bars:0,shade:0,title:0,fx:0,
    turn:0,moving:0,look:0,strafe:0,forward:0}
}

function storeTide(g:Tide) {
  const {w,s}=g
  s.yaw=quantize(radians(s.yaw))
  s.pitch=quantize(s.pitch)
  for(const key of LEDGER_FIELDS) if(s[key]!==w.value(key)) w.set(key,s[key])
  for(const f of g.actors) {
    f.x=quantize(f.x); f.y=quantize(f.y); f.z=quantize(f.z)
    f.yaw=quantize(radians(f.yaw)); f.vx=quantize(f.vx); f.vz=quantize(f.vz)
    f.gait=quantize(f.gait)
    const names=MOTION_NAMES[f.i]
    for(let n=0;n<names.length;n++) {
      const v=f[MOTION_FIELDS[n]]
      if(v!==w.value(names[n])) w.set(names[n],v)
    }
  }
}
