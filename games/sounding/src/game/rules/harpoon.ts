/** One spool, one spear and one launch timeline.
 *
 * The negative hook codes identify the two fixed rings. A positive code is
 * an index in the cast. The same glove socket, line of fire, flight and
 * tension renderer are used in each case. The recovery portion is extended
 * by 42 ticks while the weight of the diver is on the line.
 */
function crossing(g:Tide) { return g.p.act===Act.chain && g.s.hook<0 }
function chainTime(g:Tide) {
  const age=g.p.t
  return crossing(g)?age<=30?age:age<76?30+(age-30)*4/46:age-42:age
}
function nearRing(p:Fighter) {
  if(Math.abs(p.y-10)>.6 || Math.abs(p.z+8)>3.35) return 0
  if(p.x>-1.64 && p.x<=4) return -1
  if(p.x>=11 && p.x<16.55) return -2
  return 0
}
function castGoal(g:Tide) {
  const {s}=g
  if(s.hook<0) return above(s.hook===-1?LANDMARKS.ring_e:LANDMARKS.ring_w,-.49)
  if(live(g,s.hook)) {
    const f=g.actors[s.hook]
    if(f.info.role===2 || f.act===Act.call)
      return f.frame?f.frame.offhand:offset(f,f.yaw,.42,-.33,f.info.height*(boss(f)?.82:.6))
    return f.frame?f.frame.chest:chest(f)
  }
  return point(s.hook_x,s.hook_y,s.hook_z)
}

function facingRing(g:Tide) {
  const {s,p}=g
  const ring=nearRing(p)
  const target=ring===-1?LANDMARKS.ring_e:LANDMARKS.ring_w
  const facing=ring && (Math.abs(radians(bearing(p,target)-s.yaw))<1.46 ||
                        Math.abs(radians(bearing(p,target)-p.yaw))<1.00)
  return facing?ring:0
}

function beginCast(g:Tide) {
  const {s,p}=g
  s.hook=facingRing(g)||s.aim||seek(g,s.yaw,10.4,.74,true)||seek(g,p.yaw,8,.64,true)
  s.attach=0; s.casts++
  s.cool=s.hook<0?111:93
  s.ox=p.x; s.oy=p.y; s.oz=p.z
  const end=offset(p,s.yaw,9.3,0,1.26-limit(s.pitch-.1,-.31,.31)*8)
  s.hook_x=end.x; s.hook_y=end.y; s.hook_z=end.z
  if(s.hook<0) { p.total+=42; s.aim=0 }
  cue(g,'chain',chest(p))
}

function releaseChain(g:Tide) {
  g.s.hook=0
  g.s.attach=0
}
function pullAcross(g:Tide) {
  const {s,p}=g
  if(p.t<=30 || s.attach!==1) return false
  const u=unit((p.t-30)/46)
  const end=s.hook===-1?LANDMARKS.land_e:LANDMARKS.land_w
  const travel=glide(u)
  p.x=blend(s.ox,end.x,travel)
  p.z=blend(s.oz,end.z,travel)
  p.y=blend(s.oy,end.y,travel)+1.55*Math.sin(u*Math.PI)
  p.vx=0; p.vz=0; p.slide=0
  if(p.t===76) {
    s.crossings++
    s.shake=.071
    emit(g,'dust',p); cue(g,'step2',p)
    s.yaw=p.yaw
    s.pitch=.071
  }
  return true
}
function haul(g:Tide,mark:Vec3) {
  const {s,p}=g
  if(!s.hook || s.attach!==0) return
  s.attach=1
  s.shake=.046
  cue(g,'latch',mark)
  emit(g,'sparks',mark)
  if(s.hook<0) {
    cue(g,'haul',chest(p))
    return
  }
  if(!live(g,s.hook)) { releaseChain(g); return }
  const f=g.actors[s.hook]
  focusFoe(g,f)
  provoke(g,f)
  if(f.act===Act.call && f.t<CALL_IMPACT && f.t>=12) {
    fracture(g,f,boss(f)?119:96)
    if(boss(f)) s.interrupts++
    else s.silenced++
    s.freeze=4; s.shake=.112
    notify(g,12,109)
    cue(g,'haul',chest(p))
  } else if(boss(f) || (f.info.kind==='smith' && f.act===Act.strike && fraction(f)>.27)) {
    cue(g,'guard',mark)
    nudge(p,p.yaw,4.7)
  } else if(f.info.role===2 && f.act!==Act.broken) {
    gesture(f,Act.torn,133+Math.round(10*Math.max(0,dist2(f,p)-5)))
    f.cd=f.total+7; f.quiet=f.total+3
    f.poise=Math.min(f.info.posture,f.poise+40)
    s.hauls++
    nudge(f,bearing(f,p),3.7)
    cue(g,'haul',chest(p))
  } else if(f.act!==Act.broken) {
    gesture(f,Act.hurt,53)
    f.cd=62
    f.poise=Math.min(f.info.posture,f.poise+27)
    f.quiet=91
    s.yanks++
    cue(g,'haul',chest(p))
  }
}
// The exposed barb is already .465 m long at the moment of release.
// The rest of the line pays out over ten pictures.
function chainReach(age:number,reach:number) {
  return Math.max(unit((age-18)/10),reach>.02?unit(.465/reach):0)
}
function chainPhysics(g:Tide) {
  const {s,p}=g
  if(p.act!==Act.chain || !p.frame) return
  const age=chainTime(g)
  const start=p.frame.chain
  if(age<18) return
  if(age===18) cue(g,'thrust',start,.87)
  if(age<=28 && s.attach===0) {
    if(s.hook!==0) {
      const aim=castGoal(g),distance=gap(start,aim)
      if(distance>(s.hook<0?15.3:10.72)) {
        const end=midway(start,aim,10.5/distance)
        s.hook_x=end.x; s.hook_y=end.y; s.hook_z=end.z
        s.hook=0; p.total=56
        notify(g,18,80)
      }
    }
    const goal=castGoal(g)
    const length=gap(start,goal),hit=blocked(g,start,goal,.045)
    // Test only the travelled segment. A moving target can clear cover
    // during flight. The fixed ring is bolted into the lintel.
    if(hit<1 && hit<=chainReach(age,length) && (s.hook>=0 || length*(1-hit)>.84)) {
      const wall=midway(start,goal,hit)
      s.hook_x=wall.x; s.hook_y=wall.y; s.hook_z=wall.z
      s.hook=0; s.attach=2
      p.total=56
      notify(g,19,80)
      cue(g,'blocked',wall)
      emit(g,'sparks',wall)
    }
  }
  if(age===28 && s.attach===0) {
    if(s.hook!==0) haul(g,castGoal(g))
    else cue(g,'hiss',castGoal(g),.8)
  }
  if(s.attach===1 && live(g,s.hook) && age>=29 && age<43) {
    const f=g.actors[s.hook]
    if(!boss(f) && f.info.role!==2 && f.act===Act.hurt && dist2(f,p)>1.24 && visible(g,p,f)) {
      const yaw=bearing(f,p)
      moveBy(g,f,Math.sin(yaw)*.34,-Math.cos(yaw)*.34)
    }
  }
}

function orientAlong(b:Body,a:Vec3,c:Vec3) {
  const d=gap(a,c)
  if(d<.00001) return
  const x=(c.x-a.x)/d,y=(c.y-a.y)/d,z=(c.z-a.z)/d
  const q=Math.sqrt(Math.max(0,2-2*z))
  if(q>.0001) b.turn(y/q,-x/q,0,q*.5)
  else b.turn(0,1,0,0)
}
function chainPoint(a:Vec3,b:Vec3,t:number,sag:number,wobble:number) {
  const bend=4*t*(1-t)
  return point(blend(a.x,b.x,t)+bend*wobble,blend(a.y,b.y,t)-sag*bend,blend(a.z,b.z,t))
}

function drawChain(g:Tide) {
  const {w,s,p}=g
  let links=0
  const head=w.body(58)!
  if(!s.choice && p.frame && p.frame.seated &&
     (p.act!==Act.chain || chainTime(g)<18 || chainTime(g)>52)) {
    const seat=p.frame.seated
    head.place(seat.x,seat.y,seat.z)
    orientAlong(head,p.frame.chain,seat)
  } else if(p.act===Act.chain && p.frame && s.mode===Mode.explore) {
    const hand=p.frame.chain
    const age=chainTime(g)
    const goal=castGoal(g)
    const reach=gap(hand,goal)
    const t=reach>.02?unit(.465/reach):0
    const fraction=age<=28 && s.attach!==2?chainReach(age,reach):Math.max(t,1-spanTime(age,39,52))
    const barb=midway(hand,goal,fraction)
    const ring=midway(hand,goal,Math.max(0,fraction-t))
    head.place(barb.x,barb.y,barb.z)
    orientAlong(head,hand,goal)
    const length=gap(hand,ring)
    const drop=Math.min(.48,length*.083)*(s.attach===1 && age<40?.16:1)
    const side=drop*.22*Math.sin(age*.8)
    links=Math.min(48,Math.round((length+drop*.17)/.272))
    let previous=hand
    for(let i=0;i<links;i++) {
      const b=w.body(10+i)!
      const next=chainPoint(hand,ring,(i+1)/links,drop,side)
      const mid=midway(previous,next,.5)
      b.place(mid.x,mid.y,mid.z)
      orientAlong(b,previous,next)
      previous=next
    }
  } else if(head.position.y>-32) head.place(0,-35,0)
  for(let i=links;i<s.links;i++) w.body(10+i)!.place(0,-35,0)
  s.links=links
}
