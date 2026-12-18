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
// At the blue lever the raised glove can brush the north wall as the
// harpoon leaves the launcher. Only the travelled part can hit masonry.
for(const clears of [true,false]) {
  const g=reset(),f=g.ora
  pose(g.p,at(-.44,23,-62.87))
  pose(f,at(-2.42,23,-62.85),Math.PI)
  g.s.phase=2; g.s.aim=f.i
  query.gesture(f,A.call)
  query.gesture(g.p,A.chain)
  query.beginCast(g)
  d.tones.length=0
  let blockedAt=-1
  for(let t=18;t<=28;t++) {
    g.p.t=t; f.t=44+t
    query.poseCast(g)
    g.p.frame.chain=at(-1.26,24.77,-63.10)
    f.frame.offhand=at(-1.71,25.33,-63.62+(clears?.019*(t-18):0))
    query.chainPhysics(g)
    if(d.tones.includes('blocked') && blockedAt<0) blockedAt=t
    if(t<27) check(!g.s.attach,'no premature wall collision at '+t)
  }
  if(clears) {
    check(f.act===A.broken && g.s.interrupts===1,'hand clear at contact breaks the call')
    check(blockedAt===-1 && !d.tones.includes('blocked'),'no false impact sound')
  } else {
    check(blockedAt===27 && g.s.attach===2,'harpoon hits stone exactly when its tip reaches it')
    check(g.s.interrupts===0 && f.act===A.call,'stone protects the call')
    check(d.tones.filter(n=>n==='blocked').length===1 && !d.tones.includes('latch'),'one impact on stone')
    check(Math.abs(g.s.hook_z+63.535)<.0001,'barb stops outside the wall')
  }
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
  [22,'strike',3.62],[22,'thrust',3.85],
  [7,'strike',1.88],[7,'bash',1.62],[14,'thrust',2.76],[14,'sweep',2.40]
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
for (const missing of ['none','dead','distant','high']) {
  const g=reset(),[one,two]=g.actors.filter(f=>f.info.role===2 && f.info.band===3)
  pose(g.p,at(-40,9,38))
  if(missing==='dead') two.hp=0
  if(missing==='distant') two.z+=8
  if(missing==='high') two.y+=3
  query.provoke(g,one)
  query.provoke(g,one)
  check(one.alert===1,'first shield alerts')
  check((two.alert===1)===(missing==='none'),'nearby living shield responds '+missing)
  check(g.s.braces===(missing==='none'?1:0),'one response per pair '+missing)
}
for(const committed of [false,true]) {
  const g=reset(),f=g.actors.find(f=>f.info.kind==='smith')
  pose(g.p,at(f.x+2,f.y,f.z),-Math.PI/2)
  query.gesture(f,A.strike)
  f.t=Math.round(f.total*(committed?.39:.18))
  g.s.hook=f.i
  query.haul(g,f)
  check(committed?f.act===A.strike:f.act===A.hurt,'smith commits to overhead swing')
  check(committed?g.p.slide>0:g.s.yanks===1,'hammer weight resists late pull')
}
for(const age of [12,50,113,114,115]) {
  const g=reset(),f=g.actors.find(f=>f.info.kind==='cantor')
  pose(g.p,at(f.x+4,f.y,f.z),-Math.PI/2)
  query.gesture(f,A.call)
  f.t=age
  g.s.hook=f.i
  if(age>=114) query.throwWave(g,f)
  query.haul(g,f)
  check(query.CALL_IMPACT===114,'release tick')
  check((g.s.silenced===1)===(age<114),'cantor interrupt at '+age)
  check((g.s.wave>0)===(age>=114),'released wave survives a late interruption at '+age)
  check(g.s.interrupts===0 && g.s.waves===0,'boss counters stay separate')
}
for(const mode of ['clear','covered','stairs','dead','evade']) {
  const g=reset(),f=g.actors.find(f=>f.info.kind==='cantor')
  const [x,y,z]=query.FEATURES.pool
  const offset=mode==='covered'?0:5.1
  pose(f,at(x+offset,y,z-4.8))
  pose(g.p,at(x+offset,y+(mode==='stairs'?-.81:0),z+4.8))
  query.throwWave(g,f)
  if(mode==='dead') f.hp=0
  for(let i=1;i<=86;i++) {
    if(mode==='evade' && i===40) query.gesture(g.p,A.dodge)
    query.advance(g,g.p)
    query.wavePhysics(g)
    if(i<45) check(g.p.hp===150,'no damage ahead of moving crest '+mode)
  }
  check(g.p.hp===(mode==='clear'?122:150),'cantor wave '+mode)
  check(g.s.chants===1 && g.s.waves===0 && g.s.wave===0,'wave completes '+mode)
}
for(const sign of [-1,1]) for(const side of [-1,1]) {
  // Repeat with diver and cantor on opposite sides, including the case
  // where she has crossed the middle before the diver doubles back.
  const g=reset(),f=g.actors.find(f=>f.info.kind==='cantor')
  const [x,y,z,w]=query.FEATURES.pool
  pose(g.p,at(x+side*.36,y,z+sign*7.9))
  pose(f,at(x-side*3.27,y,z-sign*2.17))
  f.cd=1000
  const origin=q=>({...q,y:q.y+.18})
  const clear=()=>query.waveReaches(g,origin(f),origin(g.p))
  check(!clear(),'font starts between both actors')
  let minimum=10
  for(let t=0;t<510 && !clear();t++) {
    const angle=Math.atan2(g.p.x-f.x,f.z-g.p.z)
    query.approach(g,f,Math.hypot(g.p.x-f.x,g.p.z-f.z),angle,true)
    minimum=Math.min(minimum,Math.hypot(x-f.x,z-f.z))
  }
  check(clear(),'cantor has a clear cast after changing sides')
  check(minimum>w+f.info.radius-.03,'cantor follows the dry rim')
}
// A press on any held picture of a hit must survive until the first
// actionable picture. The hit itself can never spend a buffered cordial.
const fresh=(patch={})=>{
  const game=new Driver(process.argv[2]||'project')
  Object.assign(game.state,{mode:M.explore,scene:0,freeze:0,f0_hp:41,stamina:100,
    f0_act:A.idle,f0_t:0,bottles:2,heals:0,grace:0,...patch})
  return game
}
for(const [button,act] of [['heal',A.heal],['chain',A.chain]]) {
  for(const [frozen,age] of [[4,0],[1,0],[0,0],[0,3],[0,19]]) {
    const game=fresh({f0_act:A.hurt,f0_total:20,f0_t:age,freeze:frozen})
    for(let i=1;i<=frozen+20-age;i++) {
      game.step(i===1?{[button]:1}:{})
      check(game.state.f0_act===(i<frozen+20-age?A.hurt:act),button+' after stagger '+i)
    }
    check(!game.state.queue && !game.state.buffer && game.state.bottles===2,'spent queue once')
  }
}
{
  const game=fresh({f0_act:A.hurt,f0_total:20,freeze:3})
  game.step({heal:1})
  game.step({chain:1})
  game.hold({},21)
  check(game.state.f0_act===A.chain && game.state.bottles===2,'newer press replaces the queued drink')
}
for(const [age,power,notice] of [[54,1,22],[55,1,0],[56,1,0],[54,99,10]]) {
  const game=fresh()
  game.step({heal:1})
  game.hold({},age)
  const g=game.status
  check(g.p.act===A.heal && g.p.t===age,'healing at '+age)
  query.takeBlow(g,g.actors[1],at(g.p.x,g.p.y+1,g.p.z),power)
  check(g.s.notice===notice,'drink interruption notice at '+age)
  check(g.s.heals===Number(age>=55) && g.s.bottles===2-g.s.heals,'only spend a completed drink')
  check(g.p.hp===Math.max(0,41+79*g.s.heals-power),'apply damage once')
}
for (const [prior,alert] of [[{cool:36},23],[{f0_act:A.heal,f0_total:87,f0_t:68},24]]) {
  const game=fresh(prior)
  game.step({chain:1})
  game.hold({},13)
  check(game.state.ui_alert===alert && !game.state.casts,'explain unavailable throw '+alert)
  game.hold({},24)
  game.step({chain:1})
  check(!game.state.ui_alert && game.state.casts===1,'accepted throw clears old message')
}
{
  const g=reset(),f=g.actors.find(f=>f.info.kind==='pike')
  const hand=at(0,1.1,74),tip=at(0,1.1,74-2.145*1.095)
  pose(f,at(0,0,74.3))
  blade(f,hand,tip,A.thrust)
  pose(g.p,at(0,0,73.07))
  check(!query.weaponContact(g,f,g.p),'pike shaft is safe inside a forward thrust')
  blade(f,hand,tip,A.sweep)
  check(query.weaponContact(g,f,g.p),'pike shaft can still sweep')
  blade(f,hand,tip,A.thrust)
  pose(g.p,at(0,0,72.19))
  check(query.weaponContact(g,f,g.p),'pike head catches its target')
  pose(g.p,at(0,0,71.5))
  check(query.weaponContact(g,f,g.p),'pike tip catches its target')
  pose(g.p,at(0,0,71))
  check(!query.weaponContact(g,f,g.p),'nothing beyond the point')
}
// Reproduce close heavy follow-ups from the bridge and cistern. Every
// strike has to cross the victim with the active weapon, once per swing.
for(const [kind,hp,poseBefore,act,after] of [
  ['pike',78,A.broken,A.heavy,0],['cantor',76,A.broken,A.heavy,0],
  ['thrall',73,A.broken,A.heavy,0],['warden',76,A.broken,A.heavy,0],
  ['thrall',77,A.broken,A.heavy,0],['pike',75,A.broken,A.heavy,0],
  ['warden',100,A.broken,A.heavy,14],['pike',98,A.idle,A.heavy,55],
  ['warden',95,A.broken,A.light1,66],['ora',1000,A.broken,A.heavy,931]
]) {
  const g=reset(),f=g.actors.find(a=>a.info.kind===kind)
  pose(g.p,at(0,0,74))
  pose(f,at(0,0,72.44),Math.PI)
  f.hp=hp
  if(kind==='ora') g.s.phase=1
  if(poseBefore===A.broken) query.fracture(g,f)
  else f.poise=f.info.posture-1
  blade(g.p,at(0,1.1,73.6),at(0,1.1,72),act,.55)
  query.steel(g,g.p)
  check(f.hp===after,kind+' follow-up after '+hp+' hp')
  if(poseBefore===A.idle) check(f.act===A.broken,'no double damage on the breaking blow')
  query.steel(g,g.p)
  check(f.hp===after,kind+' only one contact')
}
console.log(JSON.stringify({passed:true,assertions:total,kind:'isolated rule tests',measurements}))
