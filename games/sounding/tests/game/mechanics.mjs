/**
 * Isolated fixtures for the public game rules. Unlike the journey recorder,
 * these intentionally pose actors in small arrangements. This file is a unit
 * test and creates no playable input log or completion result.
 */
import {Driver} from './driver.mjs'
import assert from 'node:assert/strict'

const d=new Driver(process.argv[2]||'project')
const {Act:A,Mode:M,LANDMARKS:L}=d.lib
const query=d.lib
let total=0
function check(condition,label) {
  assert.ok(condition,label)
  total++
}
const at=(x,y,z)=>({x,y,z})
const reset=()=>{
  const g=d.status
  g.s.mode=M.explore; g.s.scene=0; g.s.camera_y=1.2
  return g
}
function pose(f,p,yaw=0) { Object.assign(f,p,{yaw}) }
function blade(f,start,end,act=A.cut,time=.47) {
  query.gesture(f,act)
  f.t=Math.round(f.total*time)
  f.frame={grip:start,tip:end}
  f.ga=start.x; f.gb=start.y; f.gc=start.z
  f.ta=end.x; f.tb=end.y; f.tc=end.z
  f.posed=act
}
function arm(g,l=2.2,range=1.62) {
  const {p}=g,f=g.actors[1]
  pose(p,at(0,0,74))
  pose(f,at(0,0,74-range),Math.PI)
  blade(f,at(0,1.02,f.z+.1),at(.08,1.02,f.z+l))
  return f
}
{
  const g=reset(),f=g.actors[1]
  const low=query.deckAt(0,4,36,.12)
  const high=query.deckAt(0,20.56,36,.12)
  check(low>=0&&high>=0&&high!==low,'both overlapping walkways')
  check(query.deckAt(7.5,10,-8,.5)<0,'breach gap has no floor')
  check(query.deckAt(0,23,-54,.12)>=0,'arena floor')
  for(const entry of g.actors) check(query.walkable(g,entry,entry.x,entry.z),'spawn '+entry.i+' clear')
  pose(f,at(0,4,13.2),0)
  query.moveBy(g,f,0,-1.7)
  check(f.z>12,'closed ward gate blocks crossing')
  g.s.gate=1
  query.moveBy(g,f,0,-1.7)
  check(f.z<12 && f.y>4,'opened ward gate leads up the stairs')
  pose(f,at(9.25,4,37),Math.PI*.5)
  query.moveBy(g,f,2.4,0)
  check(f.x<10,'closed shortcut secure')
  g.s.draw=1
  query.moveBy(g,f,2.4,0)
  check(f.x>10 && f.y>4,'open shortcut traversable')
  pose(f,at(1.7,10,-8))
  query.moveBy(g,f,6,0)
  check(f.x<4,'ordinary movement cannot cross breach')
  pose(f,at(14,10,-8))
  query.moveBy(g,f,-6,0)
  check(f.x>11,'ordinary movement cannot cross breach in reverse')
  check(!query.visible(g,g.actors[0],g.ora),'start separated from tower')
}
{
  const g=reset()
  const f=arm(g)
  const before=g.p.hp
  query.steel(g,f)
  check(g.p.hp===before-19,'contact damage')
  const after=g.p.hp
  g.s.grace=0
  query.steel(g,f)
  check(g.p.hp===after,'one swing can damage only once')
}
{
  const g=reset(),f=arm(g)
  query.gesture(f,A.hurt)
  query.steel(g,f)
  check(g.p.hp===150,'interruption cancels active strike')
  const f2=arm(g)
  f2.t=2
  query.steel(g,f2)
  check(g.p.hp===150,'no damage during wind-up')
  f2.t=f2.total-2
  query.steel(g,f2)
  check(g.p.hp===150,'no damage during recovery')
  const f3=arm(g,1.9,3.8)
  check(!query.weaponContact(g,f3,g.p),'outside actual reach')
  pose(g.p,at(0,0,f3.z-.6))
  check(!query.weaponContact(g,f3,g.p),'behind attacker')
  pose(g.p,at(0,2.7,f3.z+1))
  check(!query.weaponContact(g,f3,g.p),'target on upper deck')
}
{
  const g=reset(),f=g.actors[1]
  pose(f,at(0,4,13))
  pose(g.p,at(0,4.35,11.22))
  blade(f,at(0,5.08,12.76),at(0,5.1,10.93))
  check(!query.weaponContact(g,f,g.p),'solid portcullis blocks swept cuts')
  g.s.gate=1
  check(!!query.weaponContact(g,f,g.p),'same sweep connects with gate open')
  f.ga=1.2; f.ta=1.2
  f.frame={grip:at(-1.2,5.08,12.76),tip:at(-1.2,5.1,10.93)}
  check(!!query.weaponContact(g,f,g.p),'sweep between endpoints hits mid-arc')
}
for(const [age,safe,clean] of [[3,false,false],[4,true,false],[6,true,true],[14,true,true],[20,true,false],[21,false,false]]) {
  const g=reset(),f=arm(g)
  query.gesture(g.p,A.dodge)
  g.p.t=age
  g.s.stamina=59
  query.steel(g,f)
  check((g.p.hp===150)===safe,'dodge tick '+age)
  check((g.s.escapes===1)===clean && (g.s.counter>0)===clean,'riposte tick '+age)
}
for(const [name,target] of [['shield',3],['ring',-1],['hand',22]]) {
  const g=reset(),f=g.actors[target]
  if(target===-1) {
    pose(g.p,L.land_w,Math.PI*.5)
    g.s.yaw=Math.PI*.5
  } else if(target===3) {
    pose(g.p,at(0,4,44))
    pose(f,at(0,4,39),Math.PI)
    g.s.aim=target
  } else {
    pose(g.p,at(0,23,-49))
    pose(f,L.ora,Math.PI)
    g.s.phase=2
    g.s.aim=target
    query.gesture(f,A.call)
    f.t=56
  }
  query.gesture(g.p,A.chain)
  query.beginCast(g)
  check(g.s.hook===target,'targeting '+name)
  let impact=0
  d.tones.length=0
  for(let t=0;t<=28;t++) {
    g.p.t=t
    query.poseCast(g)
    query.chainPhysics(g)
    if(g.s.attach===1) impact=t
    check((t>=18)===d.tones.includes('thrust'),'shared chain release '+name+' '+t)
    if(t<28) check(!g.s.attach,'no early chain latch '+name+' '+t)
  }
  check(impact===28,'chain impact '+name)
  if(name==='shield') check(f.act===A.torn && g.s.hauls===1,'shield opened')
  if(name==='ring') check(g.p.total===98,'additional transit interval')
  if(name==='hand') check(f.act===A.broken && g.s.interrupts===1,'wave call broken')
}
{
  const g=reset(),f=g.ora
  pose(g.p,at(0,23,-49))
  g.s.phase=2; g.s.hook=f.i
  query.gesture(f,A.call)
  f.t=115
  query.haul(g,f)
  check(g.s.interrupts===0,'late hook cannot rewind a wave')
}
// Sweep actual animated sockets at all ticks, including both inactive tails.
// The synthetic arrangements above exercise narrower timing boundaries.
const measurements=[]
for(const [index,name,reach] of [
  [0,'light1',2.07],[0,'light2',2.07],[0,'light3',2.09],[0,'heavy',2.09],
  [1,'cut',1.85],[1,'lunge',2.01],[3,'strike',2.2],[3,'bash',1.58],
  [2,'sweep',2.69],[2,'thrust',3.04],[22,'sweep',3.57],
  [22,'strike',3.62],[22,'thrust',3.85]
]) {
  const spec=query.ACTIONS[A[name]]
  const key=query.ROSTER[index].kind+'.'+name
  for(const [label,distance,altitude] of [['hit',reach,0],['short',reach+1.12,0],
       ['behind',-1.42,0],['overhead',reach,2.1]]) {
    const g=reset(),a=g.actors[index],b=index?g.p:g.actors[1]
    pose(a,at(0,0,80),0)
    pose(b,at(0,altitude,80-distance),Math.PI)
    if(index===22) g.s.phase=2
    query.gesture(a,A[name])
    let picture=0,furthest=0,hits=0
    const before=b.hp
    for(let i=0;i<=a.total;i++) {
      a.t=i
      const prior=b.hp
      query.poseCast(g)
      query.steel(g,a)
      query.socketHistory(g)
      const window=i>=Math.ceil(a.total*spec.open) && i<=Math.floor(a.total*spec.close)
      if(window) furthest=Math.max(furthest,a.z-a.frame.tip.z)
      if(b.hp!==prior) {
        picture=i; hits++
        check(window,key+' active tick '+i)
      }
    }
    const contact=label==='hit'
    check(hits===(contact?1:0) && (b.hp<before)===contact,key+' '+label+' measured '+furthest)
    if(contact) {
      check(Math.abs(furthest-reach)<.34,key+' tip range '+furthest)
      measurements.push({key,firstContact:picture,peakForward:+furthest.toFixed(3)})
    }
  }
}
{
  const g=reset(),f=g.ora
  pose(g.p,at(0,23,-49))
  g.s.phase=2; g.s.hook=f.i
  query.gesture(f,A.call)
  f.t=97
  query.poseCast(g)
  query.haul(g,f)
  for(let i=98;i<150;i++){
    query.advance(g,f)
    query.poseCast(g)
    query.steel(g,f)
    query.wavePhysics(g)
  }
  check(g.s.waves===0 && g.p.hp===150,'interrupted hand cannot summon a late wave')
}
for(const [label,evade] of [['take',false],['dodge',true]]) {
  const g=reset()
  g.s.phase=2
  pose(g.p,at(0,23,-49))
  pose(g.ora,at(0,23,-55))
  query.throwWave(g,g.ora)
  for(let i=0;i<80;i++) {
    if(evade && i===19) query.gesture(g.p,A.dodge)
    query.advance(g,g.p)
    query.wavePhysics(g)
    if(g.s.struck) {
      check(i>=26,'wave arrives at the diver')
      break
    }
  }
  check(g.s.struck===(evade?0:1) && g.s.wave_hit===1,'expanding wave '+label)
}
for(const fire of [true,false]) for(const hadOther of [true,false]) {
  const g=reset(),{s}=g
  const band=fire?3:5
  s.bells=hadOther?(fire?2:1):0
  s.zone=fire?5:6
  g.sector=fire?'smithy':'cistern'
  check(query.routeGoal(g)===(fire?16:17),'route through this wing')
  g.sector=fire?'forge':'cloister'
  check(query.routeGoal(g)===18,'tell the player when guards remain')
  for(const f of g.actors) if(f.info.band===band) f.hp=0
  check(query.routeGoal(g)===(fire?19:20),'identify the freed bell')
  s.bells|=fire?1:2
  check(query.routeGoal(g)===14,'lead back out of the wing')
}
// Reading the inscription at a bell is not a rest. Check both the natural
// cut and a skip while the diver is injured and down to one cordial.
for(const bell of [1,2]) for(const skip of [true,false]) {
  const g=reset(),{s,p}=g
  s.rest=1; s.bells=bell; s.boon=bell; s.save=0; s.bottles=1
  p.hp=54
  const mark=bell===1?L.forge:L.cloister
  pose(p,at(mark.x,mark.y,mark.z+3))
  query.startUse(g,query.U.vow,mark)
  g.pad={...g.pad,pressed:key=>skip&&key==='skip'}
  query.cinema(g)
  const first=g.caption
  for(let i=0;i<350&&s.mode===M.film;i++) query.cinema(g)
  check(s.mode===M.explore && s.save===0 && s.bottles===1 && p.hp===54,'inscription preserves resources')
  check(s.notice_time===0,'no false lantern notification')
  check(first===(bell===1?27:29),'inscription belongs to this bell')
}
{
  const g=reset()
  g.s.bottles=0
  pose(g.p,at(L.rest.x,L.rest.y,L.rest.z+2))
  query.callLantern(g,1)
  check(g.s.mode===M.film && g.s.save===1 && g.s.bottles===3,'first lantern still saves and refills')
  query.standing(g)
  check(g.s.notice===1 && g.s.notice_time>0,'first rest is acknowledged')
}
for(const t of [.18,.47,.58,.72,.95]) {
  const g=reset()
  const b=g.actors.find(f=>f.info.role===2)
  pose(g.p,at(0,0,74))
  pose(b,at(0,0,73.64),Math.PI)
  b.hp=0; b.alert=0
  query.gesture(b,A.dead,100)
  b.t=Math.round(t*100)
  query.separate(g)
  const gap=Math.hypot(g.p.x-b.x,g.p.z-b.z)
  const full=g.p.info.radius+b.info.radius+.065
  check(t<.49 ? gap>=full-.0001 : t<.72 ? gap>.36 && gap<full : Math.abs(gap-.36)<.0001,'falling guard clears the player at '+t)
  check(Math.abs(g.p.z-74)<.0001,'fallen guard cannot push the player')
}
console.log(JSON.stringify({passed:true,assertions:total,kind:'isolated rule tests',measurements}))
