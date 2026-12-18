/** Camera-relative movement, aim assist, lock and the input queue. */
const DRINK_AT=55
function controls(g:Tide) {
  const {s,pad}=g
  let dx=pad.value('right')-pad.value('left')+pad.value('stick_x')*.001
  let dz=pad.value('forward')-pad.value('back')-pad.value('stick_y')*.001
  const magnitude=Math.sqrt(dx*dx+dz*dz)
  if(magnitude>1) { dx/=magnitude; dz/=magnitude }
  g.strafe=dx
  g.forward=dz
  g.moving=unit(magnitude)
  g.turn=.0026*pad.value('turn')+.000047*pad.value('view_x')+
         .042*(pad.value('aim_right')-pad.value('aim_left'))
  g.look=.0023*pad.value('look')+.000032*pad.value('view_y')+
         .027*(pad.value('aim_down')-pad.value('aim_up'))
  if(pad.pressed('race')) s.run=1-s.run
  if(g.moving<.15) s.run=0
}

function seek(g:Tide,yaw:number,reach:number,arc:number,hook:boolean=false) {
  let best=0,score=1e6
  for(const f of g.actors) {
    if(!f.i || !f.hp || (boss(f)&&!g.s.phase)) continue
    const distance=dist2(g.p,f)
    if(distance>reach || Math.abs(g.p.y-f.y)>4) continue
    const angle=Math.abs(radians(bearing(g.p,f)-yaw))
    if(angle>arc || !visible(g,g.p,f)) continue
    let cost=angle*3.1+distance*.44
    if(hook && (f.info.role===2||f.act===Act.call)) cost-=1.5
    if(cost<score) { score=cost; best=f.i }
  }
  return best
}

function targetLock(g:Tide) {
  const {s,p,pad}=g
  if(pad.pressed('focus')) {
    if(s.aim) s.aim=0
    else {
      s.aim=seek(g,s.yaw,15.75,1.36) || seek(g,s.yaw,6,2.4)
      if(s.aim) g.w.sound('click')
      else { s.yaw=p.yaw; s.pitch=.16 }
    }
    s.lost=0
  }
  if(s.aim && !live(g,s.aim)) s.aim=0
  if(s.aim) {
    const f=g.actors[s.aim]
    const distance=dist2(p,f)
    s.lost=visible(g,p,f)?0:s.lost+1
    if(distance>18 || s.lost>21 || Math.abs(f.y-p.y)>5) s.aim=0
    else {
      const swivel=bearing(p,f)
      const floorPitch=Math.atan2(p.y-f.y,Math.max(3,distance))
      const targetPitch=limit(.19+floorPitch*.68+(boss(f)?-.055:0),-.19,.52)
      s.yaw=steer(s.yaw,swivel,.137)
      s.pitch=blend(s.pitch,targetPitch,.093)+limit(g.look*.25,-.011,.011)
    }
  }
  if(!s.aim) {
    s.yaw=radians(s.yaw+limit(g.turn,-1.7,1.7))
    s.pitch=limit(s.pitch+g.look,-.91,1.15)
  }
  g.turn=g.moving>.01?radians(s.yaw+Math.atan2(g.strafe,g.forward)):s.yaw
}

function accept(g:Tide) {
  const {s,pad}=g
  const command=pad.pressed('dodge')?Act.dodge:
    pad.pressed('chain')?Act.chain:pad.pressed('heal')?Act.heal:
    pad.pressed('heavy')?Act.heavy:pad.pressed('light')?Act.light1:0
  if(command) {
    s.buffer=command
    // Preserve a fresh recovery input through the remaining stagger.
    s.queue=g.p.act===Act.hurt?Math.max(14,g.p.total-g.p.t+1):command===Act.light1?20:14
  }
}
function spend(g:Tide,cost:number) {
  const s=g.s
  s.stamina=Math.max(0,s.stamina-cost)
  s.regen=32
  if(s.stamina<=0) s.breath=41
}
function ready(f:Fighter) { return f.act===Act.idle || f.act===Act.move }
function lightSwing(f:Fighter) { return f.act>=Act.light1 && f.act<=Act.light3 }

function startAction(g:Tide) {
  const {s,p}=g
  if(s.queue<=0||s.buffer<=0) return
  let act=s.buffer
  if(!ready(p)) {
    const t=fraction(p)
    const evade=act===Act.dodge && ((lightSwing(p)&&t>.68)||(p.act===Act.hurt&&t>.68))
    const follow=(act===Act.light1||act===Act.heavy) && lightSwing(p) && t>.79
    if(!evade && !follow) {
      if(s.queue===1 && (act===Act.chain || act===Act.heal)) notify(g,24,64)
      return
    }
  }
  if(act===Act.light1 && s.chain_time>0) {
    if(s.combo===1) act=Act.light2
    else if(s.combo===2) act=Act.light3
  }
  if(act===Act.chain && s.cool>0) {
    if(s.queue===1) notify(g,23,68)
    return
  }
  const cost=ACTIONS[act].energy
  if(cost>s.stamina || s.breath>0) {
    if(s.queue===1) notify(g,13,64)
    return
  }
  s.queue=0; s.buffer=0
  if(act===Act.heal) {
    if(!s.bottles) { s.teach=35; s.teach_time=130; return }
    if(p.hp===p.info.maxhp) { notify(g,20,60); return }
  }
  if(s.notice===24 || (act===Act.chain && s.notice===23) ||
     (act===Act.heal && s.notice===22)) s.notice_time=0
  spend(g,cost)
  gesture(p,act)
  p.vx*=.20; p.vz*=.20
  s.chain_time=0
  if(lightSwing(p)) {
    s.combo=p.act===Act.light1?1:p.act===Act.light2?2:0
    s.chain_time=p.total+22
  }
  if(act===Act.dodge) {
    s.dodges++
    s.roll_yaw=g.moving>.12?g.turn:radians(s.yaw+Math.PI)
    p.yaw=s.roll_yaw
    s.clean=0
    cue(g,'roll',chest(p))
    emit(g,wetFeet(g,p)?'spray':'dust',p)
  } else if(act===Act.chain) {
    beginCast(g)
  } else if(act===Act.heal) {
    cue(g,'breath',chest(p))
  } else {
    const dir=g.moving>.1?g.turn:p.yaw
    s.target=s.aim||seek(g,dir,3.54,.88)||seek(g,s.yaw,3.18,.74)
    p.yaw=steer(p.yaw,s.target?bearing(p,g.actors[s.target]):dir,.72)
    if(act===Act.heavy) cue(g,'breath',p,.80)
  }
}

function advance(g:Tide,f:Fighter) {
  if(f.quiet>0) f.quiet--
  if(f.cd>0) f.cd--
  if(!f.quiet && f.poise>0 && f.act!==Act.broken) f.poise=Math.max(0,f.poise-(boss(f)?.23:.16))
  if(ready(f)) return
  if(f.t<f.total) f.t++
  if(f.t<f.total || f.act===Act.dead || f.act===Act.kneel) return
  if(f.act===Act.broken) f.poise=0
  if(f.act===Act.chain) releaseChain(g)
  if(f.act===Act.torn) f.poise*=.55
  if(f.i>0 && arming(f)) {
    f.cd=boss(f)?(g.s.phase===2?12:25):f.info.role===1?34:f.info.role===3?55:48
    if(f.act===Act.call) f.cd=boss(f)?60:98
    if(f.info.kind==='smith' && f.act===Act.strike) f.cd=52
  }
  gesture(f,Act.idle)
}

function movement(g:Tide) {
  const {s,p,pad}=g
  startAction(g)
  let velocity=0,yaw=p.yaw,a=36
  const t=fraction(p)
  if(ready(p)) {
    const sprinting=(s.run>0||pad.held('sprint')) && g.moving>.45 && !s.aim && !s.breath &&
      s.stamina>0 && (s.stamina>10 || s.regen===31)
    velocity=g.moving*(sprinting?5.85:s.aim?3.12:p.info.pace)
    yaw=g.turn
    if(sprinting) spend(g,.185)
    if(s.aim) p.yaw=steer(p.yaw,bearing(p,g.actors[s.aim]),.24)
    else if(velocity>.01) p.yaw=steer(p.yaw,yaw,.197)
    else if(Math.abs(radians(p.yaw-s.yaw))>1.8) p.yaw=steer(p.yaw,s.yaw,.06)
    a=velocity>.05?23:33
    p.act=velocity>.08?Act.move:Act.idle
  } else if(lightSwing(p) || p.act===Act.heavy) {
    const heavy=p.act===Act.heavy
    if(t<(heavy?.40:.29) && live(g,s.target))
      p.yaw=steer(p.yaw,bearing(p,g.actors[s.target]),heavy?.096:.141)
    yaw=p.yaw
    const target=live(g,s.target)?g.actors[s.target]:undefined
    const scale=target?unit((dist2(p,target)-.96)*2.65):1
    velocity=scale*(heavy?2.36:2.97)*Math.sin(Math.PI*unit(t/(heavy?.57:.48)))
  } else if(p.act===Act.dodge) {
    yaw=s.roll_yaw
    velocity=1.25+7.86*Math.pow(Math.sin(Math.PI*unit((t+.03)/.94)),1.28)
    a=94
  } else if(p.act===Act.chain) {
    if(crossing(g) && pullAcross(g)) return
    const mark=castGoal(g)
    if(p.t<19 && mark) p.yaw=steer(p.yaw,bearing(p,mark),.26)
    yaw=p.yaw
    velocity=t>.22&&t<.39?.64:0
  } else if(p.act===Act.heal && p.t===DRINK_AT) {
    p.hp=Math.min(p.info.maxhp,p.hp+79)
    s.bottles--
    s.heals++
    s.flash=28
    cue(g,'potion',chest(p))
    emit(g,'sparks',chest(p),point(0,.35,0))
  } else if(p.act===Act.use) operate(g)
  motor(g,p,yaw,velocity,a)
}

function clocks(g:Tide) {
  const {s,p}=g
  s.played++
  if(s.teach_time>0) s.teach_time--
  if(s.area_time>0) s.area_time--
  if(s.cool>0) s.cool--
  if(s.breath>0) s.breath--
  if(s.queue>0) s.queue--
  if(s.chain_time>0) s.chain_time--
  if(s.guard>0) s.guard--
  if(s.grace>0) s.grace--
  if(s.focus_time>0) s.focus_time--
  if(s.counter>0) s.counter--
  if(s.regen>0) s.regen--
  else if(!arming(p)) s.stamina=Math.min(100,s.stamina+(s.boon===2?.64:.48))
}
