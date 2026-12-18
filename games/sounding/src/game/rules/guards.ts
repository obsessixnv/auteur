/** Encounter direction. Each guard has a sightline and a finite pursuit.
 * A short shared beat keeps several guards from starting on top of each other.
 * Committed swings cannot rotate during the contact interval.
 */
function shieldMate(g:Tide,f:Fighter) {
  if(f.info.band!==3 || f.info.role!==2) return
  for(const other of g.actors)
    if(other!==f && other.hp>0 && other.info.band===3 && other.info.role===2 &&
       near(f,other,7) && visible(g,f,other)) return other
}

function provoke(g:Tide,f:Fighter) {
  if(f.alert===1) return
  f.alert=1
  f.cd=Math.max(f.cd,17)
  if(!boss(f)) cue(g,'breath',chest(f),.76)
  // The two wardens hear each other's shields. A furnace, height
  // difference or a wide flank can separate the pair before engagement.
  const mate=shieldMate(g,f)
  if(mate && !mate.alert && dist2(mate,g.p)<13) {
    mate.alert=1; mate.cd=42
    g.s.braces++
    cue(g,'guard',chest(mate),.84)
  }
}

function startStrike(g:Tide,f:Fighter,act:number) {
  const {s}=g
  let duration=ACTIONS[act].ticks
  if(boss(f)) {
    duration=act===Act.strike?121:act===Act.thrust?94:act===Act.sweep?109:150
    if(s.phase===2 && act!==Act.call) duration=Math.round(duration*.83)
  }
  gesture(f,act,duration)
  f.tactic++
  s.guard=act===Act.strike?57:47
  if(act===Act.call) {
    cue(g,'chant',chest(f))
    emit(g,'spray',f,point(0,1.3,0))
  } else cue(g,boss(f)||act===Act.strike?'warning':'tell',chest(f))
}

function selectStrike(g:Tide,f:Fighter,distance:number) {
  if(f.info.kind==='smith') {
    if(distance<1.6 && f.tactic%3===1) return Act.bash
    if(distance<2.48) return Act.strike
    if(distance<3.04 && f.tactic%3===2) return Act.lunge
    return 0
  }
  if(f.info.kind==='cantor' && !g.s.wave && distance<11.8 && distance>1.3 &&
     Math.abs(g.p.y-f.y)<.8 && (f.tactic%3===0 || distance>4.5) &&
     waveReaches(g,above(f,.18),above(g.p,.18))) return Act.call
  // Long lunges first, then a different follow-up if the diver remains close.
  if(f.info.role===1) {
    if(distance<1.96) return Act.cut
    if(distance<3.19) return Act.lunge
  } else if(f.info.role===2) {
    if(distance<1.59 && f.tactic%3!==1) return Act.bash
    if(distance<2.53) return Act.strike
  } else if(f.info.role===3) {
    if(distance<1.95 || (distance<2.73 && f.tactic%3===2)) return Act.sweep
    if(distance<3.68) return Act.thrust
  } else {
    const flooded=g.s.phase===2
    const index=f.tactic%(flooded?5:6)
    if((flooded && (index===0||index===3))||(!flooded && index===2)) return Act.call
    if(distance>6.9 && f.tactic%2===0) return Act.call
    if(distance>4.5) return 0
    if(distance>3.25 || index===1) return Act.thrust
    if(index===4 || (index===0 && !flooded)) return Act.strike
    return Act.sweep
  }
  return 0
}

function approach(g:Tide,f:Fighter,d:number,angle:number,clear:boolean) {
  const {s,p}=g
  const role=f.info.role
  const stride=role===4 && s.phase===2?3.11:f.info.pace
  const flank=((f.i+f.tactic)%2)*2-1
  const range=f.info.kind==='smith'?1.88:[0,1.68,1.77,2.95,2.64][role]
  f.yaw=steer(f.yaw,angle,boss(f)?.062:role===2?.071:.108)
  const onScreen=Math.abs(radians(bearing(p,f)-s.yaw))
  // A new attack must be shown from the current camera or immediately beside
  // the diver. A camera turn after the wind-up does not grant invulnerability.
  const offered=onScreen<1.56 || (d<1.56 && onScreen<2.47) || boss(f)
  if(clear && offered && !f.cd && !s.guard && Math.abs(radians(f.yaw-angle))<.32) {
    const act=selectStrike(g,f,d)
    if(act) {
      startStrike(g,f,act)
      motor(g,f,f.yaw,0,32)
      return
    }
  }
  let move=angle,speed=stride
  if(!offered && d<4.2) {
    // Loop into view instead of stabbing the player's blind side.
    move=angle+flank*1.52
    speed=stride*.93
  } else if(d<range-.37) {
    move=angle+Math.PI+flank*.28
    speed=stride*(role===2?.39:.67)
  } else if((s.guard>4 || f.cd>5) && d<range+1.36) {
    move=angle+flank*(d<range?1.86:1.28)
    speed=stride*(role===2?.46:.68)
  } else if(d<range+.12) speed=0
  const mate=shieldMate(g,f)
  if(mate && mate.alert===1 && clear && offered && d>range && d<7.5) {
    const covering=mate.act===Act.torn || mate.act===Act.broken
    // Close around opposite shoulders. On a successful haul the second
    // guard has to cover the opening on foot and can still be outflanked.
    const side=covering?0:(f.i<mate.i?-1:1)*.92
    const post=offset(p,angle,-range,side)
    move=bearing(f,post)
    speed=Math.min(dist2(f,post)*3,stride*(covering?1.38:.96))
  }
  if(clear && d>range+2.18 && f.info.kind==='thrall') speed*=1.17
  if(!clear) {
    const hand=(Math.floor((g.w.tick+f.i*13)/96)%2)*2-1
    move+=hand*.93
  }
  // The cantor can see over the font but must walk around its rim.
  // A fixed waypoint fails when the diver doubles back to the far side.
  if(f.info.kind==='cantor' && d>2.5) {
    const turn=roundFont(p,f)
    if(turn!==undefined) { move=turn; speed=stride }
  }
  f.act=speed>.12?Act.move:Act.idle
  motor(g,f,move,speed,14)
}

function roundFont(p:Fighter,f:Fighter) {
  const [x,y,z,water]=FEATURES.pool
  const centre=point(x,y,z),clearance=water+f.info.radius+.28
  const vx=p.x-f.x,vz=p.z-f.z
  const closest=unit(((x-f.x)*vx+(z-f.z)*vz)/Math.max(.001,vx*vx+vz*vz))
  if(closest<.001 || dist2(midway(f,p,closest),centre)>=clearance) return
  const from=bearing(centre,f),angle=radians(bearing(centre,p)-from)
  // Approach along a tangent. Advance a short arc once we're at the rim.
  const tangent=Math.acos(Math.min(1,clearance/Math.max(.001,dist2(f,centre))))
  const arc=Math.min(Math.abs(angle),Math.max(.39,tangent))
  return bearing(f,offset(centre,from+(angle<0?-arc:arc),clearance+.36))
}

function swingFootwork(g:Tide,f:Fighter,d:number,angle:number) {
  const t=fraction(f),act=f.act
  let drive=0,until=.224
  if(act===Act.lunge) drive=5.1
  else if(act===Act.cut) drive=1.77
  else if(act===Act.strike) { drive=boss(f)?2.84:1.43; until=.347 }
  else if(act===Act.bash) drive=2.31
  else if(act===Act.thrust) drive=boss(f)?4.5:2.4
  else if(act===Act.sweep) drive=boss(f)?1.9:1.1
  if(t<until) f.yaw=steer(f.yaw,angle,boss(f)?.043:.064)
  const force=unit((d-.96)*1.58)*Math.sin(Math.PI*unit((t-until+.083)/.332))
  motor(g,f,f.yaw,force*drive,31)
}

function guards(g:Tide) {
  const {s,p}=g
  for(const f of g.actors) {
    if(!f.i || f.hp<=0 || (boss(f) && !s.phase)) continue
    const d=dist2(p,f),angle=bearing(f,p)
    if(f.alert===0 && d>f.info.sight+.001) continue
    const clear=Math.abs(p.y-f.y)<4 && visible(g,f,p)
    const home=dist2(f.info,f)
    // Outside the post, finish a close exchange before breaking pursuit.
    // The guard can rejoin at 3.5 m. Give it another metre before leaving
    // so stepping on the edge cannot replay the shout and reset the attack.
    if(!boss(f) && f.alert===1 && ((home>16.5 && d>4.5) || d>18.8 || Math.abs(p.y-f.y)>5.5)) f.alert=2
    if(f.alert!==1 && d<f.info.sight && clear && (home<12.5 || d<3.5) && !crossing(g)) provoke(g,f)
    if(!f.alert) continue
    if(!ready(f)) {
      if(arming(f)) swingFootwork(g,f,d,angle)
      else motor(g,f,f.yaw,0,26)
      continue
    }
    if(f.alert===2) {
      if(home<.34) {
        f.alert=0; f.act=Act.idle; f.yaw=f.info.yaw
        motor(g,f,f.yaw,0,36)
      } else {
        const to=bearing(f,f.info)
        f.yaw=steer(f.yaw,to,.14)
        f.act=Act.move
        motor(g,f,to,f.info.pace,26)
      }
    } else approach(g,f,d,angle,clear)
  }
}

function dangerClose(g:Tide,distance:number) {
  for(const f of g.actors)
    if(f.i && f.hp>0 && f.alert===1 && dist2(f,g.p)<distance && visible(g,f,g.p)) return true
  return false
}
function protectors(g:Tide,band:number) {
  for(const f of g.actors) if(f.info.band===band && f.hp>0) return true
  return false
}
