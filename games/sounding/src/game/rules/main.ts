/** Saltwake is a single level. Everything that survives the tick is either
 * a world value or a posed body. Timings are expressed in simulation ticks.
 */
function activeTurn(g:Tide) {
  const {s,p}=g
  controls(g)
  targetLock(g)
  if(s.freeze>0) {
    accept(g)
    s.freeze--
    g.quest=routeGoal(g)
    g.hint=g.w.value('ui_hint')
    follow(g)
    return
  }
  clocks(g)
  accept(g)
  for(const f of g.actors) advance(g,f)
  location(g)
  if(s.mode===Mode.explore) movement(g)
  if(s.mode!==Mode.explore) {
    if(s.mode===Mode.film) cinema(g)
    if(s.mode===Mode.choose) confirmLever(g)
    poseCast(g)
    return
  }
  guards(g)
  separate(g)
  const before=g.w.value('f0_x')
  if(s.shortcut && s.draw>.9 && p.y<5 && p.z>34 && p.z<40 &&
     ((before<10 && p.x>=10)||(before>=10 && p.x<10))) s.passages++
  poseCast(g)
  chainPhysics(g)
  steel(g,p)
  for(const f of g.actors) if(f.i) steel(g,f)
  if(s.mode===Mode.explore) wavePhysics(g)
  footsteps(g)
  follow(g)
}

function defeat(g:Tide) {
  const {s,p}=g
  s.age++
  g.shade=.47*spanTime(s.age,32,115)
  if(s.age>=98) {
    s.mode=Mode.retry
    g.hint=s.phase?25:s.rest?24:36
    if(usePressed(g)) { settle(g); g.shade=0; g.hint=0 }
  } else {
    p.t=Math.min(p.total,s.age)
    motor(g,p,p.yaw,0,38)
    poseCast(g)
  }
  follow(g)
}

rule('saltwake',w=>{
  if(w.outcome && w.outcome.result==='won') return
  const g=loadTide(w),s=g.s
  s.save=0
  if(g.pad.pressed('guide') && (s.mode===Mode.explore||s.mode===Mode.guide)) {
    s.mode=s.mode===Mode.guide?Mode.explore:Mode.guide
    w.sound('click')
  }
  if(s.mode!==Mode.guide) {
    if(s.notice_time>0) s.notice_time--
    if(s.pain>0) s.pain--
    if(s.flash>0) s.flash--
    s.shake=toward(s.shake,0,.008)
    if(s.mode===Mode.explore) activeTurn(g)
    else if(s.mode===Mode.film) { cinema(g); poseCast(g) }
    else if(s.mode===Mode.falling || s.mode===Mode.retry) defeat(g)
    else if(s.mode===Mode.choose) { confirmLever(g); follow(g) }
    if(g.p.frame || s.mode!==Mode.explore) {
      particles(g)
      socketHistory(g)
    }
    machinery(g)
    saltwind(w)
  }
  overlay(g)
  soundscape(g)
  storeTide(g)
})
