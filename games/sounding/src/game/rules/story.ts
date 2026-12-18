/** All shots use the play space, the combat rigs and current stage of the
 * machinery. A skip commits the same poses, gates and checkpoints as a cut.
 */
const DURATION=[0,710,304,298,287,578,227,325,512,512,163,148]

function beginStory(g:Tide,story:number) {
  const {s,p,ora}=g
  s.mode=Mode.film; s.scene=story; s.age=0; s.freeze=0
  s.aim=0; s.queue=0; s.buffer=0; s.interact=0; s.counter=0
  s.target=0; s.focus_time=0; s.teach_time=0; s.notice_time=0
  s.wave=0; s.shake=0; s.grace=0
  releaseChain(g)
  p.vx=0; p.vz=0; p.slide=0
  gesture(p,Act.idle)
  if(story===Story.ora) {
    s.phase=1
    s.attempts++
    s.rest=2
    setPlace(p,point(0,23,-36.52),0)
    cue(g,'gate',p)
  }
  if(story===Story.storm) {
    s.phase=2
    ora.tactic=0; ora.slide=0; ora.vx=0; ora.vz=0
    gesture(ora,Act.rage)
    p.yaw=bearing(p,ora); ora.yaw=bearing(ora,p)
    cue(g,'rise',ora)
  }
  if(story===Story.kneel) {
    ora.slide=0; ora.vx=0; ora.vz=0
    s.phase=3
    gesture(ora,Act.kneel)
    p.yaw=bearing(p,ora); ora.yaw=bearing(ora,p)
    cue(g,'breath',ora)
  }
  if(story===Story.seal||story===Story.open) gesture(p,Act.use)
}

function arenaReady(g:Tide) {
  const {s,p,ora}=g
  s.phase=1; s.entrance=0; s.flood=0
  setPlace(p,point(0,23,-44.5),0)
  setPlace(ora,LANDMARKS.ora,Math.PI)
  gesture(ora,Act.idle)
  ora.alert=1; ora.cd=56; ora.tactic=0
  s.aim=ora.i
  s.rest=2
  refill(g)
  saved(g)
}

function standing(g:Tide) {
  const {s,p,ora}=g
  const story=s.scene
  gesture(p,Act.idle)
  if(story===Story.ora) arenaReady(g)
  if(story===Story.storm) {
    s.flood=1
    gesture(ora,Act.idle)
    ora.cd=52; ora.alert=1; ora.poise=0; ora.quiet=0
    s.aim=ora.i
    notify(g,17,114)
  }
  if(story===Story.kneel) {
    gesture(ora,Act.kneel)
    ora.t=ora.total
    s.yaw=0
    s.grace=126
    saved(g)
  }
  // Only the first rest before either bell introduces the vow. A later
  // reading at a bell changes no resources and writes no checkpoint.
  if(story===Story.vow && !s.bells) notify(g,1,132)
  if(story===Story.ward) { s.gate=1; notify(g,6,122) }
  if(story===Story.passage) { s.draw=1; notify(g,7,112) }
  if(story===Story.seal||story===Story.open) {
    s.sluice=Number(story===Story.open)
    s.flood=Number(story===Story.open)
    if(story===Story.seal) {
      gesture(ora,Act.dead); ora.t=ora.total
    } else {
      gesture(ora,Act.idle); ora.yaw=Math.PI
    }
    s.scene=0; s.mode=Mode.end; s.age=0
    g.w.report('won',s.choice)
    g.w.sound('win')
    endPortrait(g)
    return
  }
  s.scene=0; s.mode=Mode.explore; s.age=0
  if(story!==Story.kneel) s.yaw=p.yaw
  s.pitch=story===Story.wake?-.146:.155
  s.camera_y=p.y+1.25; s.cam=3.55
  if(story===Story.wake) s.teach_time=0
  s.seen|=1<<story
  g.caption=0; g.bars=0; g.shade=0; g.title=0
  g.hint=0
  follow(g)
}

function wakeShots(g:Tide) {
  const {s,p}=g
  const t=s.age
  const tower=point(0,65,-58)
  if(t<204) {
    const a=spanTime(t,0,208)
    shot(g,midway(point(3.65,2.56,108.1),point(2.07,2.45,108.24),a),
         midway(point(-.95,5.48,99.3),point(-.43,4.35,100.5),a))
    g.title=1-spanTime(t,155,192)
  } else if(t<360) {
    const a=spanTime(t,204,360)
    shot(g,midway(point(-1.85,3.18,102.2),point(-1.28,3.47,101.99),a),
         point(.23,3.03,104),13)
  } else if(t<530) {
    const a=spanTime(t,360,530)
    shot(g,midway(point(1.77,3.22,95),point(.25,4.03,91.74),a),
         midway(point(0,16,3),tower,a))
  } else {
    const a=spanTime(t,530,710)
    shot(g,midway(point(-2.11,4.17,105.84),point(.51,2.77,107.44),a),
         midway(point(.49,3.39,102),point(.51,3.27,104),a))
  }
  gesture(p,Act.rise)
  p.t=limit(t-235,0,150)
  if(t>404) gesture(p,Act.idle)
  if(t===34) cue(g,'wave',point(-3,.5,101),.72)
  if(t===289) cue(g,'breath',p)
  if(t===366) cue(g,'bell',point(0,3,83),.54)
  g.bars=spanTime(t,178,204)
  g.caption=t<36?0:t<202?1:t<355?2:t<529?3:t<684?4:0
}

function smallStories(g:Tide) {
  const {s,p}=g
  const a=spanTime(s.age,0,285)
  if(s.scene===Story.lookout) {
    g.caption=s.age<139?9:10
    p.yaw=Math.PI
    if(s.age<137)
      shot(g,midway(point(-3.74,22.17,49.46),point(-2.71,22.91,53.35),a),point(1,7,93))
    else shot(g,midway(point(-.46,22.04,57.4),point(.74,23.09,58.74),a),LANDMARKS.wreck)
  } else if(s.scene===Story.names) {
    g.caption=s.age<149?7:8
    clearShot(g,offset(p,p.yaw,-1.41,1.46,1.5+a*.48),above(LANDMARKS.relic,.93),15)
  } else if(s.bells) {
    const fire=dist2(p,LANDMARKS.forge)<dist2(p,LANDMARKS.cloister)
    const bell=fire?LANDMARKS.forge:LANDMARKS.cloister
    g.caption=(fire?27:29)+Number(s.age>=151)
    p.yaw=bearing(p,bell)
    clearShot(g,offset(p,p.yaw,-2.36,1.28+a,1.61+a*.49),above(bell,2.44+a*.6),14)
  } else {
    g.caption=s.age<151?5:6
    const lamp=above(LANDMARKS.rest,1.43)
    if(dist2(p,lamp)<6) clearShot(g,offset(p,p.yaw,-2.36,1.18+a,1.48+a*.58),lamp,14)
    else clearShot(g,offset(p,p.yaw,-2,1.8,1.4+a*.45),offset(p,p.yaw,2.4,0,2.1),11)
  }
}

function gateCutaway(g:Tide) {
  const opening=g.s.scene===Story.ward
  const t=g.s.age,u=spanTime(t,0,opening?163:148)
  g.caption=opening?25:26
  if(opening) {
    const move=midway(point(-1.78,5.08,21.82),point(-.32,5.83,16.07),u)
    shot(g,move,midway(point(.94,7.16,12.11),point(.03,7.44,7.38),u))
    if(t===19 || t===48) emit(g,'dust',point(t===19?3.71:-3.71,4.14,12.14))
  } else {
    const move=midway(point(22.54,10.07,35.63),point(14.86,7.68,36.37),u)
    shot(g,move,midway(point(9.92,5.47,37),point(1.13,4.85,37.61),u))
    if(t===11||t===37) emit(g,'dust',point(10.31,4.29,t===11?34.28:39.72))
  }
}

function threshold(g:Tide) {
  const {s,p,ora}=g
  const t=s.age
  s.entrance=spanTime(t,0,92)*(1-spanTime(t,181,263))
  p.z=-36.52-7.98*spanTime(t,73,246)
  p.gait=Math.max(0,-36.52-p.z)
  p.act=t>73&&t<246?Act.move:Act.idle
  p.vz=-3.72*Math.sin(Math.PI*unit((t-73)/173))
  gesture(ora,Act.rise)
  ora.t=limit(t-118,0,150)
  if(t>277) gesture(ora,Act.idle)
  if(t===126) cue(g,'chant',ora,.81)
  if(t===244) cue(g,'gate',point(0,23,-39))
  if(t<132) {
    shot(g,point(1.83,24.19,-32.6-.013*t),point(-.65,25.9,-43.1))
  } else if(t<278) {
    const a=spanTime(t,132,278)
    shot(g,midway(point(-2.52,24.12,-52.7),point(-1.31,24.64,-52.92),a),
         point(.13,24.27+1.07*a,-54.97),17)
  } else if(t<406) {
    const a=spanTime(t,278,406)
    shot(g,point(.84+a*.27,24.54,-46.52),point(-.14,24.43,-44.44),12)
  } else {
    const a=spanTime(t,406,578)
    shot(g,midway(point(3.82,24.91,-55.14),point(1.68,25.4,-57.93),a),
         midway(point(.32,24.91,-53.48),point(0,24.51,-51.23),a),8)
  }
  g.caption=t<112?0:t<237?11:t<344?12:t<481?13:14
}

function turningPoint(g:Tide) {
  const {s,p,ora}=g
  const t=s.age
  if(s.scene===Story.storm) {
    ora.t=Math.min(t,150)
    s.flood=spanTime(t,33,178)
    const a=spanTime(t,0,218)
    if(t<116) {
      clearShot(g,offset(ora,ora.yaw,3.44,2.01-a*1.41,1.32+a),above(ora,1.91),12)
      g.caption=15
    } else {
      clearShot(g,offset(p,p.yaw,-2.4,1.98,1.03+a),above(ora,1.54))
      g.caption=16
    }
    if(t===92) cue(g,'wave',ora)
    if(t%4===0) emit(g,'spray',offset(ora,t*.45,1.38+4*a,0,.08))
  } else {
    ora.t=Math.min(t,105)
    const a=spanTime(t,0,290)
    if(t<156)
      clearShot(g,offset(ora,ora.yaw,2.41,1.44,1.83-a),above(ora,1.95-spanTime(t,11,101)*.79),16)
    else
      shot(g,point(-2.14+3.68*a,27.61,-52.8),point(0,24.46,-62.2))
    g.caption=t<156?17:18
  }
}

function finalTide(g:Tide) {
  const {s,p,ora}=g
  const t=s.age,open=s.scene===Story.open
  p.t=Math.min(64,t)
  if(t>67) gesture(p,Act.idle)
  s.sluice=open?spanTime(t,48,259):0
  s.flood=open?1:1-spanTime(t,58,272)
  if(t===43) cue(g,'gate',point(0,24,-64))
  if(t===98) cue(g,open?'wave':'bell',ora)
  if(t===119) gesture(ora,open?Act.rise:Act.dead)
  if(t>=119) ora.t=limit(t-119,0,ora.total)
  if(open && t%4===0 && t>=75) emit(g,'spray',point(Math.sin(t*.73)*2.8,23.18,-62.65),point(0,1.7,.62))
  if(t<119) {
    clearShot(g,offset(p,p.yaw,-1.52,1.68,1.35),above(open?LANDMARKS.break:LANDMARKS.quench,1.02),12)
  } else if(t<328) {
    const a=spanTime(t,119,328)
    clearShot(g,offset(ora,ora.yaw,3.49-a*.82,1.38,2.46),above(ora,open?1.46+a*.65:1.11-a*.47),14)
  } else if(open) {
    shot(g,point(2.45,25.49,-54.8-.012*(t-328)),point(-.52,26.37,-65.1))
  } else {
    const a=spanTime(t,328,512)
    shot(g,point(1.2-a*.84,4.52,98.31),point(0,21.85,-61))
  }
  g.caption=(open?22:19)+(t<169?0:t<335?1:2)
}

function endPortrait(g:Tide) {
  const {s}=g
  g.caption=0
  g.title=0
  g.shade=.29
  g.bars=1
  g.hint=0
  if(s.choice===1) shot(g,point(.36,4.52,98.31),point(0,21.85,-61))
  else shot(g,point(2.45,25.49,-57.02),point(-.52,26.37,-65.10))
}

function cinema(g:Tide) {
  const {s,pad}=g
  const end=DURATION[s.scene]
  if(s.age>=end || ((s.age>0 || s.scene===Story.wake) && (pad.pressed('skip') || pad.pressed('affirm')))) {
    standing(g)
    return
  }
  s.scene_time++
  g.bars=1
  g.hint=39
  if(s.scene===Story.wake) wakeShots(g)
  else if(s.scene<=Story.lookout) smallStories(g)
  else if(s.scene===Story.ora) threshold(g)
  else if(s.scene<=Story.kneel) turningPoint(g)
  else if(s.scene===Story.ward||s.scene===Story.passage) gateCutaway(g)
  else finalTide(g)
  s.age++
}
