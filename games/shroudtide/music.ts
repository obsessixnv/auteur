// The audio clock runs in samples. Game cues run on the 60 Hz simulation
// clock. Change the gain of an existing loop without resetting its phase.
function soundGains(g:Deck){
  const {world:w,d}=g
  const room=["spray","gust","hold","swell"][d.chapter]
  const chapter=["drift","abbey","drydock","march","flood","breach","yoke"]
  const fighting=g.enemy.some(f=>f.hp>0&&f.awake&&planGap(d,f)<14)
  const late=d.chapter===3
  const close=late&&!d.ready
  const coda=d.choice>0
  const part=late?coda?4+d.choice:2+d.phase:d.chapter
  let level=d.film?.392:fighting?.427:.243
  if(!d.started)level=.381
  if(close)level=d.film===3?.263:.082
  if(d.film===5||d.decision)level=.079
  if(coda)level=.446
  if(!d.hp)level=.069
  if(d.paused)level=.046
  const air=d.paused?.062:d.film===3||d.film===4?.168:fighting?.204:.321
  const before=w.value("song")
  const old=w.value("volume")
  let at=part
  if(before>=0&&before!==part&&old>.02){level=0;at=before}
  const move=old<0||before!==at?0:old+bounded(level-old,-.018,.007)
  const gain=Math.abs(level-move)<.00001?level:move
  if(before!==at||old!==gain){
    w.music(chapter[at],gain)
    w.set("song",at);w.set("volume",gain)
  }
  if(w.value("environment")!==air){
    w.ambience(room,air)
    w.set("environment",air)
  }
}
function musicFoot(g:Deck){
  const {d,map,world:w}=g
  const step=w.value("step_parity")
  const floor=map.floors.find(a=>a.x0<=d.x&&a.x1>=d.x&&a.z0<=d.z&&a.z1>=d.z)
  const type=floor?.style==="arena"&&d.waterline>=d.y-.046?"wade":floor?.style==="deck"?"plank":"slab"
  const p=offset(d,d.yaw,step?.184:-.184,.028,.151)
  w.soundAt(type+step,p,Math.hypot(d.vx,d.vz)>5?.452:.324)
  w.set("step_parity",1-step)
}
function musicCue(g:Deck,c:Cue){
  const {world:w,d}=g
  const kind=c.name
  if(kind==="boot"){musicFoot(g);return}
  if(kind==="reel1"){w.sound("opening");return}
  if(kind==="reel2"){w.sound("arrival");return}
  if(kind==="reel3"||kind==="reel5"){w.sound("abyss");return}
  if(kind==="reel4"){w.sound("lightning");return}
  if(kind==="reel6"||kind==="reel7"){w.sound("shut");return}
  let source:Vec3=c.at
  let level=.653,name=kind
  if(kind==="cut"||kind==="gash"){
    if(c.amount>1.12)name=kind==="cut"?"sunder":"cleft"
    level=kind==="cut"?.561:.838
  }else if(kind==="clasp"){
    source=g.crew?.[c.from]?.ring||g.widow?.core||c.at
    level=.764
  }else if(kind==="shoot"){
    source=g.hero?.nozzle||c.at
    level=.631
  }else if(kind==="shot"){
    source=g.crew?.[c.from]?.tip||g.enemy[c.from]
    level=.973
  }else if(kind==="tell"){
    source=g.crew?.[c.from]?.tip||g.widow?.tip||c.at
    level=.53
  }else if(kind==="whip"){
    source=g.crew?.[c.from]?.tip||g.widow?.tip||c.at
    level=.423
  }else if(kind==="plate"||kind==="clean"||kind==="hurt"){
    level=.824
  }else if(kind==="miss"||kind==="uncork"||kind==="sink"||kind==="skid"){
    level=.409
  }else if(kind==="scream"||kind==="timber"){
    source=g.widow?.eyes||c.at
    level=.934
  }else if(kind==="surface"||kind==="plume"||kind==="crash"||kind==="surge"){
    level=.973
  }else if(kind==="gate"){
    const fixture=g.map.fixtures.find(v=>v.style==="winch"&&
      (g.map.tools[v.slot][3]&(d.flags^w.value("flags"))))
    if(fixture)source=pt(fixture.x,d.y+1,fixture.z)
  }else if(kind==="break"&&d.film===6){source=cutStayMark(g);level=.504}
  const occluded=clip(g,g.eye,up(source,.097),.02)<.985
  w.soundAt(name,source,level*(occluded?.67:1))
  if(kind==="hurt"&&d.hp<=39&&w.value("hp")>39)w.sound("low")
  if(kind==="crash"||kind==="break"&&d.film===6)w.sound("impact")
}
function musicFrame(g:Deck){
  soundGains(g)
  const {d,world:w}=g
  if(d.paused||d.win)return
  if(d.clock===1&&d.film===2)w.sound("arrival")
  for(const cue of g.cues)musicCue(g,cue)
  if(d.action===KNEEL&&d.station>=0&&d.age===d.impact)w.soundAt("rest",up(d,1.08),.612)
  if(d.film===1&&d.elapsed===114)w.sound("lightning")
  if(d.film===3&&d.elapsed===206)w.soundAt("scream",g.widow?.eyes||up(g.enemy[0],3.7),.942)
}
