
function chase(w:World,f:Flight) {
  const t=w.tick
  const hit=Math.max(0,(f.stun-f.after-40)/25)
  const finish=limit(f.after/130,0,1)
  const ease=finish*(2-finish)
  const crash=f.end===2 || f.end===4 ? ease : 0
  const win=f.end===1 ? ease : 0
  const intro=1-limit(f.elapsed/85,0,1)
  const hover=.06*Math.sin(t*.059)
  const y=f.y+hover-(f.y+.15)*crash
  const roll=crash*1.72-.058*f.vx*(1-ease)+.024*Math.sin(t*.036)+hit*.32*Math.sin(t*.51)
  const pitch=-.66*crash+f.vy*.039*(1-ease)-.032+.02*Math.cos(t*.06)
  const bank=Math.sin(roll/2), flat=Math.cos(roll/2)
  const lift=Math.sin(pitch/2), level=Math.cos(pitch/2)
  for(let i=1;i<=6;i++) {
    if(i===2) continue
    const body=w.body(i)!
    const jet=i>1
    if(jet && (Number(i>4)!==(f.end ? 0 : f.boost) || crash>.4)) {
      body.place(0,-10,0)
      continue
    }
    const x=jet ? (i%2===0 ? 1 : -1)*nozzle() : 0
    const z=jet ? jetDepth()+.016*Math.sin(t*.75) : 0
    const by=x*Math.sin(roll)
    body.place(unit()*(f.x+x*Math.cos(roll)),unit()*(y+by*Math.cos(pitch)-z*Math.sin(pitch)),
               unit()*(-f.range+by*Math.sin(pitch)+z*Math.cos(pitch)))
    body.turn(lift*flat,-lift*bank,level*bank,level*flat)
  }
  const pad=1.5+f.speed*.012
  const eye={
    x:f.x*.87-.05*f.vx+hit*.17*Math.cos(t*2)+intro*(.65*Math.sin(t*.009)-.32),
    y:f.y*(1-crash)+pad-.52*win-f.vy*.036+hit*.15*Math.sin(t)+intro*.13*Math.cos(t*.03),
    z:-f.range-2.44*win+5.25+.04*f.speed-intro*.57
  }
  const a={x:eye.x*unit(),y:eye.y*unit(),z:eye.z*unit()}
  w.view(90)!.look(a,{x:a.x,y:a.y-.1,z:a.z-1})
  w.body(2)!.place(a.x,unit()*(eye.y+18),a.z-unit()*105)
  // Retract passed obstacles before they can mask the chase camera.
  let id=100
  for(const [d,x,h,kind] of course()) {
    if(id===99+f.broken) {id++;continue}
    if(f.range>d+(kind===2 ? .3 : 1.75) && f.range<d+3)
      w.body(id)!.place(x*unit(),-10,-d*unit())
    if(kind===1 && d>700 && d-f.range>0 && d-f.range<110) {
      // The released suspension drops the beam to its collision height
      // 31 m before arrival, leaving the pilot time to correct.
      const rise=limit((d-f.range-31)/22,0,1)
      w.body(id)!.place(0,unit()*(h+6*rise*(2-rise)),-d*unit())
      if(d-f.range<=31 && d-f.range+f.speed/60>31 && !f.end) {
        for(const x of [-7,7]) w.effect("sparks",{x:x*unit(),y:h*unit(),z:-d*unit()})
        if(h>2 && h<6) w.sound("impact")
      }
    }
    id++
  }
  if(win) w.body(821)!.place(0,unit()*(12-win*11),-unit()*(distance()-10))
  // Only nearby vents release visible spray. Vary their phase along the cut.
  for(let i=0;i<15;i++) {
    if((t+i*7)%21!==0) continue
    const p=w.body(940+i)!.position
    const ahead=-p.z/unit()-f.range
    if(ahead>0 && ahead<54) {
      w.effect("dust",p,{x:-Math.sign(p.x)*.18,y:1,z:.08})
      if((t+i*7)%63===0) w.effect("sparks",p,{x:0,y:1,z:.14})
    }
  }
  for(let i=0;i<52;i++) {
    const z=(i*17.112-t*.073-f.range)%36
    const x=10*Math.sin(i*53.21)+Math.sin(t*.013+i)
    const h=(i*5.87+t*.026)%11
    w.body(750+i)!.place(x*unit(),h*unit(),(a.z/unit()-((z+36)%36)-1.9)*unit())
  }
  return a
}

rule("flight",w=>{
  const p=w.player(1)
  if(p.pressed("retry") && w.value("elapsed")>0 && !w.outcome) {
    w.set("reset",1)
    return
  }
  const s=initial()
  const names=Object.keys(s) as (keyof Flight)[]
  for(const name of names) s[name]=w.value(name)
  const f=step(s,{
    launch:p.pressed("launch"),
    boost:p.held("boost"), brake:p.held("brake"),
    steer:Number(p.held("right"))-Number(p.held("left")),
    climb:Number(p.held("up"))-Number(p.held("down"))
  })
  if(s.end) f.after=Math.min(150,s.after+1)
  for(const name of names) if(s[name]!==f[name]) w.set(name,f[name])
  if(w.tick===0) w.ambience("turbines",.55)
  if(f.elapsed===1) w.music("score",.65)
  if(f.boost && !s.boost) w.sound("boost")
  if(f.locked && !s.locked) w.sound("warning")
  if(f.hull<s.hull) {
    w.sound("impact")
    w.effect("sparks",w.body(1)!.position,{x:0,y:.3,z:1})
  }
  if(f.crew && !s.crew) w.sound("lock")
  if(f.end && !s.end) {
    w.music(null)
    w.ambience("turbines",.2)
    w.sound(f.end===1 ? "extraction" : "fail")
  }
  // An Auteur campaign result is final. Let the pilot retry until debrief.
  if(s.end && p.pressed("launch") && !w.outcome)
    w.report(f.end===1 ? "won":"lost",f.end===1 ? timeLeft(f)+f.hull*500 : 0)
  wreckage(w,s,f)
  const eye=chase(w,f)
  display(w,s,f,eye)
})

function bulletin(f:Flight) {
  if(f.end) return f.end===1 ? 10+f.crew : 11+f.end
  if(!f.elapsed) return -1
  if(f.range>pickup()-100 && !f.crew) return 4
  if(f.stun) return 8
  if(f.locked) return 9
  if(f.range<45) return 0
  if(f.range>78 && f.range<136) return 1
  if(f.range>320 && f.range<384) return 2
  if(f.range>399 && f.range<470) return 3
  if(f.range>480 && f.range<545) return 10
  if(f.crew && f.range<pickup()+70) return 4+f.crew
  if(f.range>979) return 7
  return -1
}

function display(w:World,s:Flight,f:Flight,eye:Vec3) {
  // Instrument centres in a 720p frame. Rotate about X to match the fixed lens.
  function show(id:number,x:number,y:number,front=false) {
    const b=w.body(id)!
    const d=unit()*2.2*(front ? .992 : 1)
    const k=1.0190509/720*d
    const h=(360-y)*k
    b.place(eye.x+(x-640)*k,eye.y+(.995037*h-.099504*d),eye.z-.995037*d-.099504*h)
    b.turn(-.049814,0,0,.998759)
  }
  function hide(id:number) { w.body(id)!.place(0,-12,0) }
  if(!f.elapsed) {
    show(500,370,127)
    show(501,370,237)
    show(502,640,663)
    return
  }
  if(!s.elapsed) { hide(500);hide(501);hide(502) }
  const msg=bulletin(f), old=bulletin(s)
  if(msg!==old) {
    if(old>=0) hide(503+old)
    if(msg>=0 && msg<8) w.sound("radio")
  }
  if(msg>=0) show(503+msg,640,f.end ? 185 : 656)
  if(f.end) {
    if(w.outcome) hide(519)
    show(w.outcome ? 520 : 519,640,244)
  }
  show(521,157,58)
  show(524,1136,58)
  for(let i=0;i<3;i++) {
    if(f.hull>i) show(530+i,134+50*i,47,true)
    else hide(530+i)
  }
  for(let i=0;i<12;i++) {
    if(f.heat>100*i/12) show(540+i,117+12*i,71,true)
    else hide(540+i)
  }
  function numbers(a:Flight) {
    return 10000*Math.max(0,Math.ceil(timeLeft(a)/60))+Math.max(0,Math.ceil(distance()-a.range))
  }
  let n=numbers(f), before=numbers(s)
  for(let j=0;j<6;j++) {
    const base=600+10*j
    if(n%10!==before%10) hide(base+before%10)
    show(base+n%10,1198-16*(j%4),j<4 ? 69 : 46,true)
    n=Math.floor(n/10)
    before=Math.floor(before/10)
  }
}
