/** Record a visit using only actions bound in play.keys.
 * Usage: node tests/game/route.mjs <editable game folder> <new log prefix> <route>
 * Inputs are a mouse and keyboard stream, one player, no rule overrides.
 */
import fs from 'node:fs'
import {Driver} from './driver.mjs'

const [base='scratch/game/logic',dest='scratch/game/salt',route='seal']=process.argv.slice(2)
const d=new Driver(base)
const {Act:A,Mode:M,LANDMARKS:L,ACTIONS:actions,visible}=d.lib
const argue=new Set(process.argv.slice(5))
const film=argue.has('film')
const inspect=argue.has('vows')
const slip=argue.has('slip')
const stroll=argue.has('walk')
const quiet=argue.has('quiet')
const saveFrames=argue.has('trace')
const later=route==='open'||route==='rematch'||route==='rain'
const watch=['area','scene','mode','deaths','returns','zone','choice','rest','relic','bells',
             'boon','visits','shortcut','passages','crossings','phase','attempts','kills','interrupts','escapes',
             'hauls','yanks','waves','struck','heals','breaks','save','whiffs','silenced','braces','chants']
const history=[['picture','event','value','x','y','z','hp','bottles','stamina','phase','lock','enemy_hp','hint']]
const rows=[]
const now=()=>d.state
const dist=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z)
const dir=(a,b)=>Math.atan2(b.x-a.x,a.z-b.z)
const wrap=a=>Math.atan2(Math.sin(a),Math.cos(a))
const clamp=(v,l,h)=>Math.min(h,Math.max(l,v))
const r=n=>Math.round(n*100)/100
const pos=(x,z)=>({x,z})
const label=(n)=>actions[n].name
const keys=()=>({...d.pad})
let previous={}
let stage=''
let avoid=0
let rematch=route==='rematch'
let amber=route==='open'
let heroMend=0
let lastHit=0
let noFight=false
let pauseFrame=0
function log(...args) { if(!quiet) console.log(...args) }
function mark(name,value=0) {
  const s=now()
  const foe=s.aim||s.last_foe
  const p=[d.tick,name,value,r(s.f0_x),r(s.f0_y),r(s.f0_z),s.f0_hp,s.bottles,r(s.stamina),s.phase,foe,s['f'+foe+'_hp'],s.ui_hint]
  history.push(p)
  if(!['save','zone','whiffs','struck'].includes(name)) log(p.slice(0,9).join('\t'))
}
function frame(input={}) {
  d.step(input)
  const s=now()
  for(const field of watch) if(s[field]!==previous[field] && s[field]!==undefined) {
    previous[field]=s[field]
    if(s[field]!==0 || !['save','zone'].includes(field)) mark(field,s[field])
  }
  if(saveFrames) {
    const target=s.aim||s.last_foe
    const f='f'+target+'_'
    rows.push([d.tick,Object.entries(input).map(([k,v])=>v===1?k:k+'='+v).join(' '),
      r(s.f0_x),r(s.f0_y),r(s.f0_z),r(s.yaw),r(s.f0_yaw),label(s.f0_act),s.f0_t,s.f0_hp,r(s.stamina),
      target,r(s[f+'x']),r(s[f+'y']),r(s[f+'z']),r(s[f+'yaw']),label(s[f+'act']),s[f+'t'],s[f+'hp'],
      s.freeze,s.struck,s.emote||'',s.ui_hint].join('\t'))
  }
  if(d.tick>65000) throw Error('visit exceeded check budget')
}
function wait(n) { for(let i=0;i<n;i++) frame() }
function peek(g) {
  let nearest,score=200
  for(const f of g.actors) {
    if(!f.i || !f.hp || !f.alert || f.info.role===4 && !g.s.phase) continue
    const len=dist(g.p,f)
    if(len>13.5 || Math.abs(g.p.y-f.y)>4 || !visible(g,g.p,f)) continue
    if(f.info.kind==='cantor' && d.lib.blocked(g,{...g.p,y:g.p.y+.22},{...f,y:f.y+.22},.4)<1) continue
    const finish=f.info.band===5 && f.hp<49 && len<4.2
    const candidate=len+(f.i===g.s.aim?-1.31:0)-(finish?1.66:0)
    if(score>candidate) { nearest=f; score=candidate }
  }
  return nearest
}
function steer(g,to,pitch=0.11) {
  const input={}
  const dx=Math.round(wrap(dir(g.p,to)-g.s.yaw)/.0026)
  const dy=Math.round((pitch-g.s.pitch)/.0023)
  if(Math.abs(dx)>=3) input.turn=clamp(dx,-61,61)
  if(Math.abs(dy)>=3) input.look=clamp(dy,-34,34)
  return input
}
function encounter(g,f) {
  const {s,p}=g
  const lane=dist(p,f)
  const boss=f.info.role===4
  const guard=f.info.role===2
  const pike=f.info.role===3
  const broken=f.act===A.broken || f.act===A.torn
  const facing=wrap(dir(p,f)-s.yaw)
  const attack=actions[f.act]
  const lead=attack.open?Math.ceil(attack.open*f.total)-f.t:999
  const pair=(f.info.band===3||f.info.band===5) && g.actors.some(b=>b!==f && b.hp && b.info.band===f.info.band && b.alert===1 &&
      visible(g,p,b) && dist(p,b)<5.4)
  let threat=999
  if(pair && !s.queue && !s.freeze) {
    // Keep an eye on the other shield. A clean dodge leaves enough
    // stamina for a counter, even when the first target is staggered.
    for(const b of g.actors) {
      if(!b.hp || b.info.band!==f.info.band || b.act<=A.move || !visible(g,p,b) || dist(p,b)>3.65) continue
      const swing=actions[b.act]
      if(!swing.open) continue
      const remaining=Math.ceil(swing.open*b.total)-b.t
      if(remaining>=-2) threat=Math.min(threat,remaining)
    }
    if(threat<11 && s.stamina>=21 && !s.breath &&
       (p.act<=A.move || (p.act>=A.light1 && p.act<=A.light3 && p.t/p.total>.7)))
      return {dodge:1,[guard?(f.info.z<38?'left':'right'):(f.x<46?'right':'left')]:1}
  }
  if(s.aim!==f.i) {
    if(s.aim && !d.pad.focus) return {focus:1}
    if(!s.aim && !d.pad.focus && Math.abs(facing)<.5) return {focus:1}
    if(!s.aim) return steer(g,f)
  }
  if(!s.aim) return {}
  if(p.act!==A.move && p.act!==A.idle) {
    if(p.act===A.heal || p.act===A.hurt || p.act===A.dodge || p.act===A.chain) return {}
    if(p.act===A.heavy) return {}
    if(p.t/p.total<.76 || s.queue || s.freeze) return {}
    if(lead<=10 && lead>=-2 && s.stamina>21) return {dodge:1,left:1}
    if(lead>=26 && lane<2.2 && s.stamina>(broken?23:39) && p.act!==A.light3) return {light:1}
    return {}
  }
  if(s.freeze || s.queue) return {}
  const stamina=s.stamina
  const dodge=stamina>=21 && !s.breath
  if(pair) {
    if(s.counter && lane<2.22 && stamina>=35) return {light:1}
    if(stamina<38 || threat<=29) return lane<1.37?{back:1}:{}
    if(threat<59 && lane<2.1 && broken) return {light:1}
  }
  if(s.wave&&!s.wave_hit) {
    const eta=dist(p,{x:s.wx,z:s.wz})/.196-s.wave
    if(eta>2 && eta<13 && dodge) return {dodge:1,forward:1}
  }
  if(f.act===A.call && route==='rain' && !boss && !s.chants) {
    // Let the first chant resolve, then evade the moving edge on approach.
    return lane>8?{forward:1}:lane<5?{back:1}:{}
  }
  if(f.act===A.call && f.t<85) {
    if(!s.cool && stamina>21 && lane<9.5) return {chain:1}
    if(lane>2.65) return {forward:1}
  }
  if(p.hp<=49 && s.bottles>0 && (lane>5.4||broken||lead< -13) &&
    d.tick>heroMend+205) {
    heroMend=d.tick
    return {heal:1}
  }
  const preparing=lead<90 && lead>0
  if(guard && !broken && lane<(pair?2.66:4.92) && !s.cool && stamina>=31 &&
        (lead>29||lead< -2)) return {chain:1}
  if(!boss && !broken && !guard && lane>2.8 && lane<8.15 && !s.cool && stamina>=51 &&
      (pike || s.yanks<1)) return {chain:1}
  if(lead<12 && lead>=-3 && dodge && lane<(boss?4.7:3.72)) {
    avoid++
    return {dodge:1,[avoid%2===0?'left':'right']:1}
  }
  if(lane>2.04) return {forward:1}
  if(preparing && lead<=21 && dodge) return {}
  if(guard && !broken && !attack.open) return stamina<42?{back:1}:{}
  if(broken && stamina>=37 && f.total-f.t>43) return {heavy:1}
  if(stamina>=34 && !guard && !boss && f.cd>21 && !s.chain_time) return {heavy:1}
  if(stamina>=38 || (broken && stamina>=18) || (f.hp<20 && stamina>16)) {
    lastHit=d.tick
    return {light:1}
  }
  if(stamina<37 && lane<2.54 && !broken) return {back:1}
  return {}
}
function standard(g) {
  const {s,p}=g
  if(s.mode===M.film) return film ? {} : s.age>=3 && !d.pad.skip?{skip:1}:{}
  if(s.mode===M.guide) return d.pad.guide?{}:{guide:1}
  if(s.mode===M.falling) return {}
  if(s.mode===M.retry) throw Error('unexpected defeat during '+stage)
  if(s.mode===M.choose) return s.age>10&&!d.pad.use?{use:1}:{}
  if(s.mode===M.end) return {}
  if(rematch&&s.phase>0 && s.attempts===1) return {}
  if(!noFight && (p.act!==A.chain||s.hook>=0)) {
    const foe=peek(g)
    if(foe) return encounter(g,foe)
  }
  if(p.act>A.move || s.freeze>0) return {}
  if(s.aim) return d.pad.focus?{}:{focus:1}
  if(!noFight && s.phase!==3 && p.hp<86 && s.bottles && d.tick-heroMend>225) {
    heroMend=d.tick
    return {heal:1}
  }
  return null
}

function until(name,done,move=()=>({}),limit=2450) {
  stage=name
  const start=d.tick
  if(name) mark(name,'start')
  while(true) {
    const g=d.status
    if(done(g)) break
    if(d.tick-start>limit) {
      console.error('blocked',name,'at',d.tick,'hint',g.w.value('ui_hint'))
      console.error('hero',g.p,'aim',g.actors[g.s.aim], g.s)
      throw Error('timeout '+name)
    }
    const input=standard(g)
    frame(input??move(g))
  }
}

function go(x,z,stop=.72,name='') {
  const destination=pos(x,z)
  until(name||('to_'+x+'_'+z),
    g=>g.s.mode===M.explore&&dist(g.p,destination)<stop&&(noFight||!peek(g)),
    g=>{
      const angle=Math.abs(wrap(dir(g.p,destination)-g.s.yaw))
      const remaining=dist(g.p,destination)-stop
      const input=steer(g,destination,g.s.zone===1?-.118:.135)
      if(angle<.37 && remaining>0) {
        input.forward=1
        if(remaining>1.29 && !stroll && g.s.stamina>68) input.sprint=1
      }
      return input
    })
}
function interact(place,expected,name='interact') {
  const p=L[place]
  go(p.x,p.z,place==='forge'||place==='cloister'?2.62:2.06,place)
  until(name,expected,g=>{
    if(g.p.act>A.move || d.pad.use) return {}
    return {use:1}
  },1600)
}
function yard() {
  go(-6,45,.92,'yard_return')
  interact('rest',g=>g.p.hp===150 && g.s.rest===1 && g.s.bottles===3+g.s.relic,'save')
}
function inscription(place) {
  if(!inspect) return
  interact(place,g=>g.s.scene===d.lib.Story.vow,'read_'+place)
  until('finish_'+place,g=>g.s.mode===M.explore)
}
function readGate() {
  if(!inspect || d.state.bells===3) return
  go(0,15.87,.31,'return_to_seals')
  for(let i=0;i<76;i++) frame(steer(d.status,pos(0,12),-.155))
  const expected=d.state.bells===1?44:45
  if(d.state.ui_hint!==expected) throw Error('missing gate reminder '+expected)
  mark('remaining_bell',d.state.ui_hint)
  go(0,19)
}
function foundry() {
  go(-8,38)
  go(-24,38)
  // Keep the paired shields on one side of the diver on the stair.
  go(-32,40)
  until('shield_pair',g=>!g.actors.some(f=>f.info.band===3 && f.info.role===2 && f.hp>0),
        g=>({...steer(g,pos(-43,40)),forward:1}))
  go(-39,38)
  go(-47,38)
  go(-51,39)
  interact('forge',g=>!!(g.s.bells&1),'ring_fire')
  inscription('forge')
  go(-46,38)
  go(-34,38)
  go(-18,38)
  go(-7,38)
  yard()
  go(0,36)
  go(0,19)
  readGate()
}
function rain() {
  go(12,19)
  go(33.8,19)
  go(46,19)
  go(46,7)
  go(48,-8.7)
  go(40,-12)
  go(40,-20)
  go(46,-22.3)
  interact('cloister',g=>!!(g.s.bells&2),'ring_rain')
  inscription('cloister')
  go(52,-20)
  go(52,-12)
  go(46,-8.7)
  go(46,2)
  go(46,19)
  go(35,19)
  go(7,19)
  go(0,19)
  readGate()
}
function shore() {
  go(0,85,1.02,'deck')
  go(0,69,1.21,'strand')
  go(-20,69)
  interact('relic',g=>g.s.relic===1,'receive_cordial')
  if(film) {
    interact('relic',g=>g.s.scene===3,'read_names')
    until('register',g=>g.s.mode===M.explore)
  }
  go(-19,69)
  go(0,69)
  go(0,51)
  go(0,40)
  yard()
}
function climb() {
  go(0,11)
  go(0,-8)
  go(2,-8)
  until('harpoon_crossing',g=>g.s.crossings>=1,g=>{
    const input=steer(g,L.ring_e,-.21)
    if(Math.abs(wrap(dir(g.p,L.ring_e)-g.s.yaw))<.08 && !g.s.cool && !d.pad.chain) input.chain=1
    return input
  })
  go(28,-8)
  go(28.7,2)
  go(29.3,12)
  go(29.5,26)
  interact('shortcut',g=>g.s.shortcut===1,'winch')
  if(route==='seal') {
    // Follow the winch chain down to the old lantern and come back up.
    // These are normal movements on both sides of the physical collision gate.
    go(25,35.4)
    go(22,37)
    go(9,37)
    go(0,37)
    const previous=d.state.visits
    interact('rest',g=>g.s.visits>previous,'return_to_yard')
    go(0,37)
    go(12,37)
    go(22,37)
    go(25,35.3)
    go(29,35.4)
  }
  go(30,38)
  go(30,50)
  go(17,50)
  go(5,50)
  go(-1.9,51)
  interact('lookout',g=>!!(g.s.seen&16),'wreck_below')
  go(-2,45)
  // Follow the outside edge of the patrol's formation before crossing
  // the bridge. Only the player's normal movement controls are used.
  noFight=slip
  go(-2,31)
  if(slip) {
    go(4,26)
    go(4,14)
  } else go(-2,20)
  go(-2,11)
  go(-2,-11)
  go(-2,-25)
  noFight=false
  go(-4,-30)
  interact('high',g=>g.s.rest===2,'last_rest')
  go(0,-33)
  go(0,-36.7)
  until('enter',g=>g.s.phase>0,()=>({use:1}))
  if(slip && d.status.actors.some(f=>f.info.band===9 && !f.hp))
    throw Error('slip route defeated the patrol')
  if(rematch) {
    until('boss_death',g=>g.s.mode===M.retry)
    frame({use:1})
    rematch=false
  }
  until('duel',g=>g.s.phase===3&&g.s.mode===M.explore,()=>({forward:1}),13600)
  go(0,-56)
  interact(amber?'break':'quench',g=>g.s.choice!==0,'choice')
  until('aftermath',g=>g.s.mode===M.end)
  wait(105)
}
function loss() {
  noFight=true
  go(0,84,1.2,'go_ashore')
  const target=pos(.85,73)
  until('first_defeat',g=>g.s.mode===M.retry,g=>dist(g.p,target)>1.3?{forward:1}:{})
  wait(37)
  frame({use:1})
  noFight=false
  go(0,84)
  go(0,70)
  wait(43)
}

let failed=false
console.time('visit')
try {
  if(route==='defeat') loss()
  else {
    shore()
    if(route!=='shore') {
      if(later) {
        go(0,36)
        go(0,19)
        rain()
        if(route!=='rain') {
          go(0,38)
          yard()
          foundry()
        }
      } else {
        foundry()
        rain()
      }
      if(route!=='bells' && route!=='rain') climb()
    }
  }
} catch(error) {
  console.error(error)
  failed=true
}
console.timeEnd('visit')
const summary={route,ticks:d.tick,seconds:r(d.tick/60),actions:d.log.length,outcome:d.outcome,failed}
for(const k of [...watch,'played','scene_time','light_hits','heavy_hits','ripostes','casts','dodges','blocks'])
  if(k in d.state) summary[k]=d.state[k]
console.log(JSON.stringify(summary))
d.save(dest+'.log')
fs.writeFileSync(dest+'.events.tsv',history.map(r=>r.join('\t')).join('\n')+'\n')
if(saveFrames) fs.writeFileSync(dest+'.trace.tsv',rows.join('\n')+'\n')
fs.writeFileSync(dest+'.json',JSON.stringify(summary,null,2)+'\n')
if(failed) process.exitCode=1
