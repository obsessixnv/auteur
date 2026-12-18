// The films share the live world and use its actors. Durations are in ticks.
const lengthOf=[0,544,158,366,302,282,449,454]
function beginScene(g:Deck,film:number) {
  const d=g.d
  d.film=film;d.elapsed=0;d.freeze=0;d.queue_left=0;d.shudder=0
  d.vx=d.vz=0;d.hooked=0;d.grace=0;d.lock=-1;d.torn=0;d.pulse=0
  if(film===1)perform(d,RISE,123)
  if(film===3)foeAct(g.enemy[0],EMERGE)
  if(film>=3&&film<=5)d.yaw=bearing(d,g.enemy[0])
  if(film===6)perform(d,CLEAVE,54,25)
  if(film===7)perform(d,CAST,28,11)
  note(g,"reel"+film,d)
}
function project(g:Deck){
  const d=g.d,k=d.film,n=k===2&&d.chapter===3?267:lengthOf[k],f=g.enemy[0]
  ++d.elapsed
  const t=d.elapsed
  if(k===1)d.age=Math.max(0,t-298)
  else ++d.age
  if(d.action!==FREE&&d.age>=d.span)perform(d,FREE)
  if(k>=3)++f.age
  if(k===3&&t===72)note(g,"surface",f)
  if(k===4){
    d.tide=curve((t-62)/206)
    if(t===86)note(g,"surge",f)
  }
  if(k===5){
    f.yaw=slew(f.yaw,bearing(f,d),.028*curve(t/24))
    if(g.pad.pressed("enter"))f.yaw=bearing(f,d)
    if(t===84)note(g,"sink",f)
    if(t===47||t<47&&g.pad.pressed("enter"))d.step_back=Math.max(0,2.67-planGap(f,d))
    const skip=g.pad.pressed("enter")
    if(t>=47&&t<=136||skip){
      // Take one step away from the crown to make room for the choice.
      // The step obeys the same footing and walls as voluntary movement.
      const desired=skip?2.67:2.67-d.step_back*(1-curve((t-47)/88))
      const before=pt(d.x,d.y,d.z)
      const gap=planGap(f,d)
      if(gap<desired)thrust(g,d,bearing(f,d),60*(desired-gap))
      d.distance+=planGap(before,d)
      d.vx=skip?0:60*(d.x-before.x);d.vz=skip?0:60*(d.z-before.z)
      if(t>=136||skip)d.step_back=0
    }
  }
  if(k===6||k===7){
    const flood=k===6
    d.tide=1+(flood?5.4:-1)*curve((t-32)/(n*.71))
    if(t===25)note(g,flood?"break":"clasp",f)
    if(t===116)note(g,flood?"sea":"iron",d)
    if(k===7&&t===51)perform(d,KNEEL,460)
  }
  if(t<n&&!g.pad.pressed("enter"))return
  d.film=0;d.elapsed=0;d.freeze=0;d.notice=0;d.age=0;d.grace=36
  d.azimuth=d.yaw;d.slope=.145;d.scope=0
  perform(d,FREE)
  if(k===1)notify(d,10,306)
  if(k===2)notify(d,10+d.chapter,201)
  if(k===3||k===4){
    d.tide=k===4?1:0;d.ready=1;d.lock=0
    f.wait=k===4?66:48
    foeAct(f,ADVANCE);f.awake=331;f.broken=f.stagger=0
  }
  if(k===5){d.decision=1;f.age=n}
  if(k===6||k===7){
    d.win=1;d.tide=k===6?6.4:0
    if(k===7)perform(d,KNEEL,460)
    g.world.report("won",d.slain*40+d.hooks*10+d.escapes*10+d.choice)
  }
}
function replenish(g:Deck,index:number,death:boolean){
  const {d,map}=g
  const spawn=here(map,index<0?map.spawn:map.rests[index])
  d.rest_index=index
  // The pump animation steps back to the saved footing. Only a return
  // from death relocates the diver to the clear space beside it.
  if(death){
    d.x=spawn.x;d.y=spawn.y;d.z=spawn.z
    d.yaw=d.azimuth=d.aspect=0;d.slope=.163;d.scope=0
  }
  d.hp=fullLife(d);d.breath=100;d.flasks=d.vials
  d.vx=d.vz=0
  d.lock=d.victim=d.bait=d.link=-1
  d.ready=d.tide=0;d.phase=1
  for(const name of ["queue_left","freeze","strain","heat","shudder","clean_time",
    "hooked","victim_time","torn","pulse","air","notice","view_lost"])d[name]=0
  d.grace=97
  for(let i=0;i<g.enemy.length;i++){
    const [role,x,z,group]=map.spawnlist[i],f=g.enemy[i]
    if(group&&hasKey(d,group))continue
    for(const k of tags)f[k]=0
    f.x=x;f.z=z;f.y=ground(map,x,z);f.yaw=pi;f.hp=health[role]
    f.shield=Number(role===1);f.wait=43+i%5*5
  }
  if(death){
    perform(d,RISE,53)
    notify(d,4,126);note(g,"return",d)
  }else{
    d.rested++;d.checkpoint=1
    notify(d,5,158)
  }
}
function inspectNear(g:Deck) {
  const {d,map,pad}=g
  const use=d.action===FREE&&pad.pressed("use")
  d.prompt=0
  if(d.station>=0){workGrip(g);return}
  for(let i=0;i<map.tools.length;i++){
    const [x,z,kind,key]=map.tools[i]
    if(hasKey(d,key)||Math.hypot(x-d.x,z-d.z)>2.77)continue
    let guarded=false
    for(let j=0;j<g.enemy.length;j++){
      if(map.spawnlist[j][3]===key&&g.enemy[j].hp>0)guarded=true
    }
    const gift=kind==="vial"?1:kind==="heart"?2:kind==="edge"?4:0
    if(guarded){d.prompt=2;return}
    if(!gift){
      const station=workStation(g,"winch",i)
      if(station<0)continue
      d.prompt=kind==="shortcut"?3:kind==="chain"?4:6
      if(use)beginWork(g,station)
      return
    }
    d.prompt=5
    if(!use)return
    d.flags|=key;d.carried|=gift
    if(gift===1){d.vials++;d.flasks++}
    if(gift===2)d.hp=fullLife(d)
    d.yaw=bearing(d,pt(x,0,z));d.vx=d.vz=0;d.lock=-1
    perform(d,SEARCH,47)
    note(g,"relic",d,d.yaw)
    notify(d,gift===1?14:gift===2?15:16,174)
    d.prompt=0
    return
  }
  for(let i=0;i<map.rests.length;i++){
    if(planGap(d,here(map,map.rests[i]))>2.65)continue
    const station=workStation(g,"pump",i)
    if(station<0)continue
    const safe=!g.enemy.some(f=>f.hp>0&&planGap(f,d)<7.1&&pathOpen(g,f,d))
    d.prompt=safe?1:7
    if(use&&safe){
      replenish(g,i,false)
      beginWork(g,station)
    }
    return
  }
  if(d.chapter<3&&planGap(d,here(map,map.exit))<3.19&&hasKey(d,1<<d.chapter)){
    d.prompt=8
    if(use){d.departure=1;note(g,"depart",d)}
    return
  }
  const link=findRing(g)
  if(link>=0&&d.action===FREE){
    d.prompt=Math.abs(wrapAngle(bearing(d,moor(g,link))-d.azimuth))<1.17?9:10
    return
  }
  for(const gate of map.gates){
    if(!hasKey(d,gate.key)&&Math.hypot(gate.x-d.x,gate.z-d.z)<5.4){
      d.prompt=d.chapter===1&&gate.key===1?11:d.chapter===2&&gate.key===3?12:13
      return
    }
  }
}
function travel(g:Deck){
  const {d,map}=g
  faceKey(g)
  requestAction(g)
  if(d.freeze>0){--d.freeze;return}
  ++d.active;++d.age
  elapse(d,["strain","heat","pulse","torn","grace","clean_time","victim_time","notice","shudder"])
  for(let i=0;i<map.gates.length;i++){
    if(hasKey(d,map.gates[i].key))d["lift"+i]=Math.min(1,d["lift"+i]+1/104)
  }
  if(d.action===FALL){
    d.vx=d.vz=d.prompt=d.queue_left=0
    if(d.age>176||d.age>76&&g.pad.pressed("enter"))replenish(g,d.rest_index,true)
    return
  }
  const before=pt(d.x,d.y,d.z),old=g.enemy.map(f=>pt(f.x,f.y,f.z))
  steer(g)
  if(d.film)return
  if(d.chapter===3&&!d.ready&&d.z<=-36.5){beginScene(g,3);return}
  if(d.action!==KNEEL&&d.action!==RISE){
    for(let i=0;i<g.enemy.length;i++)watch(g,i)
  }
  separate(g)
  for(let i=0;i<g.enemy.length;i++){
    const f=g.enemy[i],a=old[i]
    f.pace+=planGap(a,f)
    f.vx=60*(f.x-a.x);f.vz=60*(f.z-a.z)
  }
  const dist=planGap(d,before)
  d.distance+=dist
  if(d.action===FREE||d.action===DRAUGHT){
    d.vx=bounded(60*(d.x-before.x),-7.5,7.5)
    d.vz=bounded(60*(d.z-before.z),-7.5,7.5)
    if(Math.floor((d.distance-dist)/.89)!==Math.floor(d.distance/.89))note(g,"boot",d,d.yaw)
  }else d.vx=d.vz=0
  if(d.hp>0)inspectNear(g)
  // A fresh heavy press during a stagger can outlive the 14-tick buffer
  // if still held. Consume it once. Letting go restores the usual timeout.
  const heldCut=d.queue===CLEAVE&&(g.pad.held("heavy")||d.previous_split)&&
                (d.action===REEL||d.action===FREE)
  if(d.queue_left&&(!heldCut||d.queue_left>1))--d.queue_left
}
function tickVoyage(g:Deck){
  const {d,pad}=g
  d.checkpoint=d.departure=0
  if(d.clock===0){d.hp=fullLife(d);d.flasks=d.vials}
  if(pad.pressed("hide"))d.hidden=1-d.hidden
  if(pad.pressed("pause")&&d.started&&!d.win)d.paused=1-d.paused
  if(d.paused)return
  ++d.clock
  if(d.win)return
  if(!d.started){
    if(pad.pressed("enter")){d.started=1;beginScene(g,1)}
    return
  }
  if(d.film){project(g);return}
  if(d.decision){
    if(pad.pressed("light"))d.choice=1
    if(pad.pressed("use"))d.choice=2
    if(d.choice){d.decision=0;beginScene(g,d.choice+5)}
    return
  }
  lookInput(g)
  travel(g)
}
