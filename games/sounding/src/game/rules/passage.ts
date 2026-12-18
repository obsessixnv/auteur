/** The bells, the two lanterns and the tower each have a visible place.
 * Interactions are committed on the contact beat of the reach animation.
 */
function refill(g:Tide) {
  g.p.hp=g.p.info.maxhp
  g.s.bottles=3+g.s.relic
  g.s.stamina=100; g.s.breath=0; g.s.cool=0; g.s.regen=0
}
function callLantern(g:Tide,which:number) {
  const first=g.s.rest===0
  g.s.rest=which
  g.s.visits++
  refill(g)
  cue(g,'shrine',g.p)
  emit(g,'sparks',chest(g.p))
  notify(g,1,152)
  saved(g)
  if(first && which===1 && !g.s.bells) beginStory(g,Story.vow)
}
function ringBell(g:Tide,vow:number) {
  const {s}=g
  s.bells|=vow
  if(!s.boon) s.boon=vow
  s.shake=.097
  cue(g,'bell',vow===1?LANDMARKS.forge:LANDMARKS.cloister)
  if(s.bells===3) {
    beginStory(g,Story.ward)
    cue(g,'gate',point(0,6.1,12),.93)
  } else notify(g,vow===1?4:5,211)
  saved(g)
}

function startUse(g:Tide,id:number,object:Vec3) {
  const {s,p}=g
  if(!ready(p)||!id) return
  s.aim=0
  s.buffer=0; s.queue=0
  if(id===U.entry) { beginStory(g,Story.ora); return }
  if(id===U.lookout) { beginStory(g,Story.lookout); return }
  if(id===U.register) { beginStory(g,Story.names); return }
  if(id===U.vow) { beginStory(g,Story.vow); return }
  if(id===U.quench||id===U.break) {
    s.mode=Mode.choose; s.order=id; s.age=0
    p.yaw=bearing(p,object)
    g.w.sound('click')
    return
  }
  s.interact=id
  p.yaw=bearing(p,object)
  gesture(p,Act.use)
  p.vx=0; p.vz=0
  cue(g,'lever',object,.76)
}

function operate(g:Tide) {
  const {s,p}=g
  if(p.t!==37 || !s.interact) return
  const id=s.interact
  s.interact=0
  if(id===U.rest || id===U.high) callLantern(g,id===U.rest?1:2)
  else if(id===U.relic) {
    s.relic=1
    s.bottles=4
    cue(g,'chime',p)
    emit(g,'sparks',above(LANDMARKS.relic,.92))
    notify(g,3,155)
    saved(g)
  } else if(id===U.forge||id===U.cloister) ringBell(g,id===U.forge?1:2)
  else if(id===U.shortcut) {
    s.shortcut=1
    s.shake=.061
    beginStory(g,Story.passage)
    cue(g,'gate',point(10,6.1,37))
    saved(g)
  }
}

function areaCode(g:Tide) {
  switch(g.sector) {
    case 'plank': case 'wreck': return 1
    case 'beach': case 'salt_steps': return 2
    case 'relic_steps': case 'reliquary': return 3
    case 'yard': case 'narthex': return 4
    case 'smithy': case 'forge_steps': case 'forge': return 5
    case 'forge_hammer': case 'forge_centre': case 'forge_north': case 'forge_south': return 5
    case 'arcade': case 'cistern': case 'cloister_steps': case 'cloister': return 6
    case 'ward_steps': case 'leap': return 7
    case 'landing': case 'east_wall': case 'shortcut_steps': return 8
    case 'watch_steps': case 'lookout': return 9
    case 'procession': case 'duel': case 'heart_bridge': return 10
    case 'chapel': return 11
    default: return 12
  }
}
function routeGoal(g:Tide) {
  const s=g.s
  if(s.phase===3) return 13
  if(s.phase>0) return 0
  if(s.zone>=11 || (s.zone===10 && s.rest===2)) return 12
  if(s.zone===10) return 11
  if(s.zone===9) return 10
  if(s.zone===8) return g.p.z>33?9:8
  if(s.zone===7) return 7
  if(s.zone===5 && !(s.bells&1)) {
    if(g.sector==='smithy' || g.sector==='forge_steps') return 16
    return protectors(g,3)?18:19
  }
  if(s.zone===6 && !(s.bells&2)) {
    if(g.sector!=='cloister') return 17
    return protectors(g,5)?18:20
  }
  if(s.zone===5 || s.zone===6) return 14
  if(s.bells===3) return s.shortcut?(s.zone===4?15:14):6
  if(s.bells===1) return 4
  if(s.bells===2) return 5
  if(s.zone===1) return 1
  if(s.zone===2||s.zone===3) return 2
  if(s.zone===4 && !s.rest && g.p.z>33) return 2
  return 3
}
function nearestThreat(g:Tide) {
  let nearest=0,best=13
  for(const f of g.actors) {
    if(!f.i || !f.hp || f.alert!==1) continue
    const d=dist2(g.p,f)
    if(d<best && visible(g,g.p,f)) { nearest=f.i; best=d }
  }
  return nearest
}

function location(g:Tide) {
  const {s,p}=g
  g.sector=sectorName(p)
  s.zone=areaCode(g)
  if(s.last_zone!==s.zone) {
    s.area_time=123
    s.last_zone=s.zone
  }
  g.quest=routeGoal(g)
  if(s.zone===1) noteOnce(g,0,1,223)
  if(g.sector==='plank') noteOnce(g,1,2,172)
  if(s.zone===2 && !s.light_hits) noteOnce(g,2,3,259)
  const foe=g.actors[nearestThreat(g)]
  if(foe.i) {
    if(foe.info.kind==='smith') noteOnce(g,11,41,194)
    else if(foe.info.kind==='cantor') noteOnce(g,12,42,194)
    else if(foe.info.role===2 && foe.info.band===3 && shieldMate(g,foe)) noteOnce(g,13,43,207)
    else if(foe.info.role===2 && !s.hauls) noteOnce(g,4,7,255)
    else if(foe.info.role===3) noteOnce(g,5,32,211)
    else if(!s.dodges && s.light_hits>0) noteOnce(g,3,4,195)
    else if(!s.heavy_hits && s.light_hits>1) noteOnce(g,6,6,240)
    else if(!s.yanks && s.hauls && foe.info.role===1) noteOnce(g,7,34,205)
  }
  if(s.teach_time>0) g.hint=s.teach
  if(!s.dodges && foe.i && arming(foe) && s.light_hits>0) g.hint=4
  if(foe.info.role===2 && !s.hauls && foe.act!==Act.broken) g.hint=7
  if(foe.act===Act.call && foe.t<CALL_IMPACT-16) g.hint=20
  if(s.phase>0 && s.phase<3) {
    if(g.ora.act===Act.call && g.ora.t<100) g.hint=20
    return
  }
  const pt=LANDMARKS
  let id=0,hint=0,place:Vec3=p
  if(s.phase===3) {
    if(near(p,pt.quench,3.3)) { id=U.quench; place=pt.quench; hint=22 }
    if(near(p,pt.break,3.3)) { id=U.break; place=pt.break; hint=23 }
  } else if(near(p,pt.rest,3.5)||near(p,pt.high,3.5)) {
    if(dangerClose(g,8.5)) hint=38
    else {
      const high=near(p,pt.high,3.5)
      id=high?U.high:U.rest; place=high?pt.high:pt.rest; hint=9
    }
  } else if(near(p,pt.relic,3.05)) {
    place=pt.relic
    if(g.actors[2].hp>0) hint=28
    else if(!s.relic) { id=U.relic; hint=8 }
    else { id=U.register; hint=29 }
  } else if(near(p,pt.forge,4.2) || near(p,pt.cloister,4.2)) {
    const forge=near(p,pt.forge,4.2)
    place=forge?pt.forge:pt.cloister
    if(protectors(g,forge?3:5)) hint=10
    else if((s.bells&(forge?1:2))===0) {
      id=forge?U.forge:U.cloister
      hint=(forge?11:12)+(s.boon?2:0)
    } else { id=U.vow; hint=30 }
  } else if(near(p,pt.shortcut,3.45) && !s.shortcut) {
    if(dangerClose(g,6.8)) hint=28
    else { id=U.shortcut; place=pt.shortcut; hint=17 }
  } else if(near(p,pt.lookout,4.7) && !dangerClose(g,8)) {
    id=U.lookout; place=pt.lookout; hint=18
  } else if(p.y>22 && p.z< -34 && p.z> -40 && Math.abs(p.x)<4.88) {
    // The bridge patrol can be outrun. Once it has turned back, a guard
    // several rooms behind the resting place mustn't seal the sluice.
    if(dangerClose(g,8.5)) hint=46
    else { id=U.entry; place=pt.ora; hint=19 }
  } else if(!s.shortcut && near(p,point(10,4,37),3.7)) hint=37
  else if(s.bells<3 && near(p,point(0,4,12),4.6)) hint=s.bells===1?44:s.bells===2?45:15
  else if(facingRing(g) || (!s.crossings && g.sector==="leap" && p.x>=-3)) hint=16
  if(hint) g.hint=hint
  if(crossing(g) || p.act===Act.use) g.hint=0
  if(usePressed(g) && !s.freeze) startUse(g,id,place)
}

function settle(g:Tide) {
  const {s,p}=g
  const rematch=s.phase===1||s.phase===2
  for(const f of g.actors) {
    if(!f.hp && f.i!==0) continue
    f.hp=f.info.maxhp
    f.poise=0; f.quiet=0; f.alert=0; f.tactic=0; f.cd=0
    setPlace(f,f.info,f.info.yaw)
    gesture(f,Act.idle)
  }
  s.returns++
  s.queue=0; s.buffer=0; s.aim=0; s.counter=0; s.chain_time=0
  s.wave=0; s.flood=0; s.entrance=0; s.phase=0; s.guard=0
  s.camera_y=0; s.shake=0; s.grace=60; s.pain=0
  s.last_foe=0; s.run=0; s.focus_time=0
  s.mode=Mode.explore; s.age=0; s.teach_time=0; s.notice_time=0
  releaseChain(g)
  refill(g)
  if(s.rest===1) setPlace(p,point(-6.3,4,44),.43)
  if(s.rest===2) setPlace(p,point(-4.3,23,-32),.58)
  if(rematch) {
    s.attempts++
    arenaReady(g)
    notify(g,11,101)
  }
  s.pitch=.161; s.yaw=p.yaw; s.camera_y=p.y+1.23; s.cam=3.63
  poseCast(g,true)
  saved(g)
}

function confirmLever(g:Tide) {
  const {s,pad,p}=g
  s.age++
  const seal=s.order===U.quench
  g.hint=seal?26:27
  if(pad.pressed('dodge')) {
    s.mode=Mode.explore
    g.w.sound('click')
    return
  }
  if(usePressed(g) && s.age>3) {
    s.choice=seal?1:2
    beginStory(g,seal?Story.seal:Story.open)
    cue(g,'lever',p)
  }
}
