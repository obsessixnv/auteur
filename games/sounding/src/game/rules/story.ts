/** All shots use the play space, the combat rigs and current stage of the
 * machinery. A skip commits the same poses, gates and checkpoints as a cut.
 */
const DURATION=[0,710,304,298,287,578,227,325,528,528,163,148]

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
    lastPositions(g,story===Story.open)
    if(story===Story.seal) {
      gesture(ora,Act.dead); ora.t=ora.total
    } else {
      gesture(ora,Act.idle); ora.yaw=Math.PI
    }
    if(s.age<=SHORE) g.w.sound('win')
    s.scene=0; s.mode=Mode.end; s.age=0
    g.w.report('won',s.choice)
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
  follow(g,true)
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
      shot(g,midway(point(-2.69,24.38,56.35),point(.44,23.72,61.78),spanTime(s.age,0,137)),
           point(-.28,1.9,100.51))
    else shot(g,midway(point(2.02,16.29,73.41),point(-1.06,14.01,75.12),spanTime(s.age,137,285)),
              point(-2.01,4.36,101.13))
  } else if(s.scene===Story.names) {
    g.caption=s.age<149?7:8
    const r=LANDMARKS.relic
    // The book faces the chapel entrance. Read it upright from either
    // approach, with the last entry in focus on the second shot.
    const page=(x:number,y:number,z:number)=>point(r.x+z,r.y+y,r.z-x)
    if(s.age<149) {
      const t=spanTime(s.age,0,148)
      shot(g,page(-.161+.17*t,2.14+.15*t,.711-.19*t),
           page(-.025+.058*t,1.179,.035),2,42-3*t)
    } else {
      const t=spanTime(s.age,149,297)
      shot(g,page(.223+.032*t,1.817-.114*t,.394+.025*t),
           page(.224,1.177,.124+.024*t),1.2,32-2*t)
    }
  } else if(s.bells) {
    const fire=dist2(p,LANDMARKS.forge)<dist2(p,LANDMARKS.cloister)
    const bell=fire?LANDMARKS.forge:LANDMARKS.cloister
    g.caption=(fire?27:29)+Number(s.age>=151)
    p.yaw=bearing(p,bell)
    // A view driven by the player's heading can put the timber support
    // between the lens and the bell. Face the marked side at either shrine.
    const facing=(x:number,y:number,z:number)=>fire?point(bell.x+z,bell.y+y,bell.z-x):
      point(bell.x+x,bell.y+y,bell.z+z)
    if(s.age<151) {
      const t=spanTime(s.age,0,150)
      shot(g,facing(-1.58+1.22*t,1.81+.77*t,9.16-.74*t),facing(0,3.04,0),3,51)
    } else {
      const t=spanTime(s.age,151,297)
      shot(g,facing(.69-.47*t,2.39+.72*t,4.35-.41*t),facing(.03,3.54,.9),3.7,36)
    }
  } else {
    g.caption=s.age<151?5:6
    const lamp=LANDMARKS.rest
    // Both sides of the hearth are reachable. See the diver in profile
    // across the brazier. Its collision volume encloses the flame, so
    // tracing back from the flame itself can place the eye inside the iron.
    const focus=above(midway(p,lamp,.57),1.31)
    const angle=bearing(p,lamp)
    const side=p.x>lamp.x?-1:1
    const from=offset(focus,angle,-.48+.38*a,side*(3.74-.65*a),.21+.46*a)
    shot(g,from,focus,10,44)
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
  g.caption=t<100?0:t<193?11:t<304?12:t<460?13:14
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

// cinema() advances age after staging a picture. At pose time the age
// therefore points to the next picture. The hand pose and eye share a cut.
const HANDS=95, SHORE=348
function sluiceTime(s:Ledger) {
  return s.mode===Mode.end?1:unit((s.age-1)/(HANDS-1))
}
function portrait(s:Ledger) {
  return s.mode===Mode.film && s.choice && s.age>HANDS && s.age<=SHORE
}
function harbour(g:Tide,t:number) {
  const a=spanTime(t,0,179)
  shot(g,midway(point(9.778,11.67,140.254),point(11.3346,12.418,141.0528),a),
       midway(point(36.59,6.284,124.62),point(37.0748,6.491,124.6314),a))
}
function leverPosition(g:Tide,open:boolean) {
  const mark=open?LANDMARKS.break:LANDMARKS.quench
  setPlace(g.p,offset(mark,0,-1.068,.275),0)
  g.p.lean=0
}
function lastPositions(g:Tide,open:boolean) {
  const {p,ora}=g
  if(open) {
    // The parted gates are the light behind the joining hands.
    setPlace(p,point(.004,23,-58.1),Math.PI*.5)
    setPlace(ora,point(1.654,23,-58.1),-Math.PI*.5)
  } else {
    leverPosition(g,false)
    setPlace(ora,LANDMARKS.ora,Math.PI)
  }
  p.lean=0; ora.lean=0
}
function finalTide(g:Tide) {
  const {s,p,ora}=g
  const t=s.age,open=s.scene===Story.open
  if(t===0) leverPosition(g,open)
  if(t===SHORE) g.w.sound(open?'drowned':'lamps')
  if(t===HANDS) {
    lastPositions(g,open)
    gesture(p,Act.idle)
    gesture(ora,Act.kneel)
  }
  s.sluice=open?spanTime(t,48,259):0
  s.flood=open?1:1-spanTime(t,58,272)
  if(t===71) cue(g,'gate',point(0,24,-64))
  if(t===HANDS+3) cue(g,open?'wave':'bell',ora)
  if(t>=HANDS) ora.t=open?ora.total:limit(t-HANDS+23,0,ora.total)
  if(open && t%4===0 && t>=75) emit(g,'spray',point(Math.sin(t*.73)*2.8,23.18,-62.65),point(0,1.7,.62))
  if(t<HANDS) {
    p.t=Math.min(64,t)
    const a=spanTime(t,0,HANDS)
    const mark=open?LANDMARKS.break:LANDMARKS.quench
    shot(g,offset(mark,0,-2.78+.29*a,-1.83+.24*a,2.38+.14*a),
         offset(mark,0,-.56-.075*a,0,1.51-.16*a),12,31)
  } else if(t<SHORE) {
    const a=spanTime(t,HANDS,SHORE)
    if(open) {
      const gaze=offset(p,p.yaw,.736,0,1.36-.064*a)
      const arc=(106-9*a)*Math.PI/180
      shot(g,offset(gaze,p.yaw+arc,3.52-.47*a,0,.108-.123*a),gaze,12,35-1.6*a)
    } else {
      const rise=spanTime(t,HANDS,HANDS+72)-spanTime(t,HANDS+121,HANDS+216)
      shot(g,offset(ora,ora.yaw,3.32-1.11*a,1.38-.81*a,1.49-.34*a),
           offset(ora,ora.yaw,.59+.13*a,.04,1.46+.18*rise-.075*a),8,34-3*a)
    }
  } else harbour(g,t-SHORE)
  g.caption=(open?22:19)+(t<169?0:t<SHORE?1:2)
}

function endPortrait(g:Tide) {
  g.caption=0
  g.title=0
  g.shade=.29
  g.bars=1
  g.hint=0
  harbour(g,179)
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
