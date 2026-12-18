/** A hit belongs to an active pose, never to the input that requested it.
 * The weapon is the rendered segment from a gloved grip to the blade tip.
 * Sweep the segment between successive authored poses against a vertical
 * capsule. The target's own motion is integrated before this test.
 */
function closestSteel(grip:Vec3,tip:Vec3,f:Fighter,thickness:number) {
  const x=tip.x-grip.x,y=tip.y-grip.y,z=tip.z-grip.z
  const dx=f.x-grip.x,dz=f.z-grip.z
  const a=f.y+.33,b=f.y+f.info.height-.19
  const flat=x*x+z*z,total=flat+y*y
  const dot=x*dx+z*dz
  const mid=unit(dot/Math.max(.0000001,flat))
  const left=unit((dot+(a-grip.y)*y)/Math.max(.0000001,total))
  const right=unit((dot+(b-grip.y)*y)/Math.max(.0000001,total))
  const radius=f.info.radius+thickness
  for(const t of [mid,left,right]) {
    const u=x*t-dx,v=z*t-dz,h=grip.y+y*t
    const vertical=h-limit(h,a,b)
    if(u*u+v*v+vertical*vertical<=radius*radius) return midway(grip,tip,t)
  }
  return undefined
}

function weaponContact(g:Tide,f:Fighter,target:Fighter) {
  if(!f.frame || Math.abs(target.y-f.y)>1.79 || dist2(f,target)>5.35) return undefined
  const angle=Math.abs(radians(bearing(f,target)-f.yaw))
  if(angle>(f.act===Act.sweep?1.86:f.act===Act.thrust?.94:1.55)) return undefined
  if(!visible(g,f,target)) return undefined
  const previousGrip=point(f.ga,f.gb,f.gc),previousTip=point(f.ta,f.tb,f.tc)
  const travel=gap(previousTip,f.frame.tip)
  const slices=limit(Math.ceil(travel/.21),1,10)
  const thick=f.act===Act.bash?.21:boss(f)?.136:.078
  for(let i=travel<4?0:slices;i<=slices;i++) {
    const sword=midway(previousTip,f.frame.tip,i/slices)
    const hand=midway(previousGrip,f.frame.grip,i/slices)
    // On a thrust, stepping past the pike's barbs is a safe position.
    // A lateral sweep still carries the full staff. Fractions use the
    // first bronze barb and the tip in cast/steel.py, before rig scaling.
    const edge=f.info.kind==='pike' && f.act===Act.thrust
      ?midway(hand,sword,1.483/2.145):hand
    const contact=closestSteel(edge,sword,target,thick)
    if(contact && blocked(g,hand,contact,.025)>=1 && blocked(g,chest(f),contact,.022)>=1)
      return contact
  }
  return undefined
}

function focusFoe(g:Tide,f:Fighter) {
  g.s.last_foe=f.i
  g.s.focus_time=146
}

function fracture(g:Tide,f:Fighter,time:number=87) {
  gesture(f,Act.broken,time)
  f.poise=f.info.posture
  f.quiet=time
  f.cd=time+16
  g.s.breaks++
  cue(g,'stagger',chest(f))
  emit(g,'sparks',chest(f))
  notify(g,9,65)
}

function damageFoe(g:Tide,f:Fighter,mark:Vec3) {
  const {s,p}=g
  const act=p.act,heavy=act===Act.heavy
  const spec=ACTIONS[act]
  const angle=Math.abs(radians(bearing(f,p)-f.yaw))
  const torn=f.act===Act.torn,broken=f.act===Act.broken
  const guard=f.info.role===2 && angle<1.37 && !torn && !broken &&
            (ready(f) || f.act===Act.bash || (f.act===Act.strike && fraction(f)<.18))
  const riposte=s.counter>0
  const stagger=spec.posture*(s.boon===1?1.28:1)*(riposte?1.35:1)
  provoke(g,f)
  focusFoe(g,f)
  if(guard && !riposte) {
    s.blocks++
    f.poise+=heavy?stagger:stagger*.42
    f.quiet=101
    cue(g,'guard',f.frame?f.frame.offhand:mark)
    emit(g,'sparks',mark)
    s.freeze=3; s.shake=.049
    nudge(p,p.yaw+Math.PI,heavy?2.36:2.81)
    if(f.poise>=f.info.posture) fracture(g,f)
    else { s.teach=7; s.teach_time=164 }
    return
  }
  if(heavy) s.heavy_hits++
  else s.light_hits++
  // Commit a heavier blow once the guard has actually buckled. The
  // strike that breaks posture still deals its ordinary damage.
  const exposed=broken && heavy && !boss(f)
  const bonus=exposed?2:broken?1.60:torn?1.29:angle>2.37?1.18:1
  const damage=Math.round(spec.damage*bonus*(riposte?1.43:1))
  f.hp=Math.max(0,f.hp-damage)
  f.quiet=108
  f.poise=Math.min(f.info.posture,f.poise+stagger)
  if(riposte) { s.ripostes++; s.counter=0 }
  cue(g,riposte?'riposte':heavy?'crush':'hit',mark)
  emit(g,'sparks',mark,point(Math.sin(p.yaw)*.52,.62,-Math.cos(p.yaw)*.52))
  if(heavy||broken) emit(g,'dust',mark)
  s.freeze=heavy?5:3
  s.shake=heavy?.101:.057
  if(boss(f) && s.phase===1 && f.hp<=f.info.maxhp*.5) {
    f.hp=Math.floor(f.info.maxhp*.5)
    beginStory(g,Story.storm)
    return
  }
  if(f.hp<=0) {
    s.kills++
    if(s.aim===f.i) s.aim=0
    f.alert=0
    f.vx=0; f.vz=0
    if(boss(f)) { beginStory(g,Story.kneel); return }
    gesture(f,Act.dead)
    cue(g,'die',chest(f))
    if(f.info.band===9 && !protectors(g,9)) notify(g,16,132)
    return
  }
  if(!boss(f)) nudge(f,p.yaw,heavy?3.29:1.63)
  if(!broken && f.poise>=f.info.posture && f.act!==Act.call) {
    fracture(g,f,boss(f)?107:87)
    noteOnce(g,9,33,89)
  } else if(!broken && !torn && !boss(f)) {
    const weak=ready(f)||fraction(f)<.24
    const armoured=f.info.role===2 || f.info.kind==='smith'
    if((heavy && (!armoured||weak)) || (f.info.kind==='thrall' && weak)) {
      gesture(f,Act.hurt)
      f.cd=23
    }
  }
}

function evaded(g:Tide,at:Vec3) {
  const {p,s}=g
  if(p.act!==Act.dodge || p.t<4 || p.t>20) return false
  if(p.t>=6 && p.t<=14 && !s.clean) {
    s.clean=1
    s.escapes++
    s.stamina=Math.min(100,s.stamina+22)
    s.regen=0
    s.counter=94
    s.freeze=3
    cue(g,'clean',at)
    notify(g,8,66)
    emit(g,'sparks',at)
  }
  return true
}

function takeBlow(g:Tide,f:Fighter,at:Vec3,amount:number,water:boolean=false) {
  const {s,p}=g
  if(s.grace || p.hp<=0 || crossing(g) || evaded(g,at)) return
  // The health change, sound, directional impulse and contact burst all occur
  // on the same picture. A received hit also cancels a pending chain throw.
  p.hp=Math.max(0,p.hp-amount)
  s.struck++
  s.grace=29
  s.pain=27
  s.regen=29
  s.queue=0; s.buffer=0; s.chain_time=0
  if(p.act===Act.chain) releaseChain(g)
  s.freeze=water?3:4
  s.shake=water?.126:.095
  s.interact=0
  nudge(p,bearing(f,p),amount>30?5.7:3.64)
  focusFoe(g,f)
  cue(g,'hurt',at)
  emit(g,water?'spray':'sparks',at)
  if(!p.hp) {
    gesture(p,Act.dead)
    s.deaths++
    s.age=0; s.mode=Mode.falling; s.aim=0
    s.freeze=0
    cue(g,'die',chest(p))
    notify(g,10,224)
  } else {
    if(p.act===Act.heal && p.t<DRINK_AT) notify(g,22,93)
    gesture(p,Act.hurt)
    if(p.hp<=85 && s.bottles>0) { s.teach=5; s.teach_time=142 }
  }
}

function miss(g:Tide,f:Fighter) {
  if(!f.frame) return
  const {tip,grip}=f.frame
  const obstacle=blocked(g,grip,tip,.05)
  const ground=groundAt(f,tip.x,tip.z)
  if(obstacle<1 || tip.y<ground+.16) {
    const where=obstacle<1?midway(grip,tip,obstacle):point(tip.x,ground+.04,tip.z)
    cue(g,obstacle<1?'blocked':'miss',where,.92)
    emit(g,'sparks',where)
  }
  if(!f.i) g.s.whiffs++
}

function steel(g:Tide,f:Fighter) {
  const {p,s}=g
  if(!f.hp || !f.frame || !arming(f) || f.posed!==f.act || s.mode!==Mode.explore) return
  if(f.act===Act.call) {
    if(f.t===CALL_IMPACT) throwWave(g,f)
    return
  }
  const spec=ACTIONS[f.act]
  const open=Math.ceil(spec.open*f.total),close=Math.floor(spec.close*f.total)
  if(f.t===open-5) {
    const cueName=f.act===Act.thrust||f.act===Act.lunge?'thrust':
      f.act===Act.heavy||f.act===Act.strike?'heavy':
      f.act===Act.light2||f.act===Act.sweep?'slash2':'slash'
    cue(g,cueName,f.frame.grip)
  }
  if(f.t===close+1 && !f.mask) miss(g,f)
  if(f.t<open || f.t>close) return
  if(f.i===0) {
    for(const target of g.actors) {
      if(!target.i || !target.hp || has(f.mask,target.i) || (boss(target)&&!s.phase)) continue
      const contact=weaponContact(g,f,target)
      if(!contact) continue
      f.mask|=1<<target.i
      damageFoe(g,target,contact)
      if(g.s.mode!==Mode.explore) break
    }
  } else if(!f.mask) {
    const where=weaponContact(g,f,p)
    if(!where) return
    f.mask=1
    const damage=boss(f)?(f.act===Act.strike?48:f.act===Act.thrust?36:31):spec.damage
    takeBlow(g,f,where,damage)
  }
}

function throwWave(g:Tide,f:Fighter) {
  const {s}=g
  s.wave=1; s.wx=f.x; s.wy=f.y+.18; s.wz=f.z; s.wave_hit=0
  s.wave_source=f.i
  if(boss(f)) s.waves++
  else s.chants++
  s.shake=.155
  cue(g,'wave',f)
  emit(g,'spray',f,point(0,2,0))
  s.teach=21; s.teach_time=72
}

function waveLimit(g:Tide) {
  return g.s.wave_source===g.ora.i?146:78
}

function waveReaches(g:Tide,origin:Vec3,end:Vec3) {
  return Math.abs(origin.y-end.y)<.8 && blocked(g,origin,end,.035)>=1
}

function wavePhysics(g:Tide) {
  const {s,p}=g
  if(s.wave<=0) return
  if(!live(g,s.wave_source)) { s.wave=0; return }
  const caster=g.actors[s.wave_source]
  s.wave++
  if(s.wave> waveLimit(g)) { s.wave=0; return }
  const radius=s.wave*WAVE_SPEED
  const origin=point(s.wx,s.wy,s.wz)
  if(!s.wave_hit && Math.abs(dist2(origin,p)-radius)<.45 &&
     waveReaches(g,origin,above(p,.18))) {
    s.wave_hit=1
    takeBlow(g,caster,above(p,.42),boss(caster)?s.phase===2?43:32:28,true)
  }
}
