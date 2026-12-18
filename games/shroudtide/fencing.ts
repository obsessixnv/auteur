// The action clock drives collision, sound, arm poses and the length of a
// commitment. A key pressed in recovery waits for the next legal move.
const FREE=0,EVADE=1,CUT=2,BACK=3,CLEAVE=4,CAST=5,HAUL=6,FLY=7,
      DRAUGHT=8,REEL=9,FALL=10,KNEEL=11,RISE=12,SEARCH=13
const motions=["idle","dodge","slash","backhand","cleave","cast","haul","fly",
               "heal","stagger","fall","kneel","rise","inspect"]
const attacks=[
  {id:CUT,span:31,impact:12,reach:2.26,arc:1.04,cost:12,damage:34},
  {id:BACK,span:32,impact:13,reach:2.4,arc:1.21,cost:13,damage:44},
  {id:CLEAVE,span:54,impact:25,reach:2.64,arc:.704,cost:28,damage:89}
]
function perform(p:Row,action:number,span=1,impact=-1){
  p.action=action;p.age=0;p.span=span;p.impact=impact;p.station=-1
}
function readyFoe(g:Deck,i:number,reach:number){
  const f=g.enemy[i]
  return !!f&&f.hp>0&&planGap(g.d,f)<reach&&Math.abs(f.y-g.d.y)<5.5&&
     pathOpen(g,g.d,f)&&(g.d.chapter!==3||g.d.ready>0)
}
function selectFoe(g:Deck,yaw:number,reach:number,arc:number,direction=0) {
  let index=-1,value=Infinity
  const p=g.d
  for(let i=0;i<g.enemy.length;i++){
    const f=g.enemy[i]
    if(!readyFoe(g,i,reach))continue
    const a=wrapAngle(bearing(p,f)-yaw)
    if(Math.abs(a)>arc)continue
    if(direction&&p.lock===i)continue
    const weight=direction?wrapAngle(direction*a+pi)+pi:
      Math.abs(a)*3.54+planGap(p,f)*.36
    if(weight<value){value=weight;index=i}
  }
  return index
}
function faceKey(g:Deck){
  const {d,pad}=g
  if(pad.pressed("lock")){
    if(d.lock>=0)d.lock=-1
    else{
      d.lock=selectFoe(g,d.azimuth,20,2.38)
      if(d.lock<0)notify(d,6,78)
      else if(d.toast===6)d.notice=0
    }
    d.view_lost=0
  }
  if(d.lock<0)return
  if(g.enemy[d.lock].hp<=0||planGap(d,g.enemy[d.lock])>24){d.lock=-1;return}
  if(!readyFoe(g,d.lock,24)){
    if(++d.view_lost>24)d.lock=-1
  }else d.view_lost=0
  const next=pad.pressed("change")?1:pad.pressed("change_left")?-1:0
  if(next&&d.lock>=0){
    const i=selectFoe(g,bearing(d,g.enemy[d.lock]),20,pi,next)
    if(i>=0)d.lock=i
  }
}
function findRing(g:Deck){
  for(let i=0;i<g.map.links.length;i++){
    const a=g.map.links[i]
    if(planGap(g.d,here(g.map,a.a))<4.2)return 2*i
    if(planGap(g.d,here(g.map,a.b))<4.2)return 2*i+1
  }
  return -1
}
function moor(g:Deck,ring:number){
  const link=g.map.links[ring>>1]
  return here(g.map,ring%2===0?link.b:link.a)
}
function vulnerable(g:Deck,i:number) {
  const f=g.enemy[i]
  return g.map.spawnlist[i][0]===3&&(f.mode===CHANT||f.mode===DRAINED)
}
function targetHeight(g:Deck,i:number){
  return [1.01,1.3,1.15,2.91][g.map.spawnlist[i][0]]
}
function lineCast(g:Deck){
  const d=g.d
  if(d.heat)return false
  let ring=findRing(g)
  const attach=ring>=0?moor(g,ring):undefined
  if(attach&&Math.abs(wrapAngle(bearing(d,attach)-d.azimuth))>1.17)ring=-1
  let index=readyFoe(g,d.lock,15)?d.lock:selectFoe(g,d.azimuth,15,.74)
  if(attach&&ring>=0&&(index<0||d.lock<0))index=-1
  else ring=-1
  if(index<0&&ring<0){notify(d,1,65);return false}
  if(index>=0&&d.breath<19)return false
  const goal=index>=0?up(g.enemy[index],targetHeight(g,index)):up(attach!,2.8)
  if(clip(g,up(d,1.31),goal,.04)<1)return false
  d.aim_x=goal.x;d.aim_y=goal.y;d.aim_z=goal.z
  d.bait=index;d.link=ring;d.axis=bearing(d,goal)
  d.hooked=0;d.chain_length=0
  if(index>=0){d.breath-=19;d.strain=31}
  else d.lock=-1
  perform(d,CAST,28,11)
  note(g,"wind",d,d.yaw)
  return true
}
function takeLine(g:Deck) {
  const d=g.d,i=d.bait
  d.yaw=slew(d.yaw,d.axis,.251)
  if(d.age<d.impact)return
  if(d.age===d.impact){
    const at=offset(d,d.yaw,-.31,1.34,.65)
    d.start_x=at.x;d.start_y=at.y;d.start_z=at.z
    d.chain_age=Math.ceil(planGap(at,pt(d.aim_x,0,d.aim_z))/1.83)+1
    d.hooked=1;note(g,"shoot",at,d.yaw)
  }
  const elapsed=d.age-d.impact
  const end=pt(d.aim_x,d.aim_y,d.aim_z)
  const v=towards(pt(d.start_x,d.start_y,d.start_z),end,bounded(elapsed/d.chain_age))
  d.dart_x=v.x;d.dart_y=v.y;d.dart_z=v.z
  if(elapsed!==d.chain_age||d.hooked!==1)return
  if(d.link>=0) {
    const land=moor(g,d.link)
    d.start_x=d.x;d.start_y=d.y;d.start_z=d.z
    d.end_x=land.x;d.end_y=land.y;d.end_z=land.z
    perform(d,FLY,bounded(Math.round(planGap(d,land)*2.27),23,49))
    d.hooked=2;d.hooks++;note(g,"clasp",end)
    return
  }
  const f=g.enemy[i],role=g.map.spawnlist[i][0]
  d.heat=81
  if(!f.hp||planGap(f,end)>radius(role)+.85||!pathOpen(g,d,f)){
    d.hooked=0;note(g,"skid",end);return
  }
  const boss=role===3
  if(boss&&!vulnerable(g,i)){
    d.hooked=0;note(g,"plate",end);notify(d,2,83);return
  }
  d.hooks++;d.hooked=2;d.victim=i;d.victim_time=143
  if(f.shield){f.shield=0;d.spills++;f.broken=212}
  if(boss){d.paralysed++;f.broken=168;f.stagger=168;foeAct(f,DRAINED)}
  else{f.stagger=role===1?98:62;foeAct(f,STAGGER)}
  d.freeze=3
  perform(d,HAUL,24)
  note(g,"clasp",end,d.yaw,1,i)
}
function haul(g:Deck){
  const d=g.d,i=d.bait,f=g.enemy[i]
  if(f.hp<=0){d.hooked=0;return}
  const role=g.map.spawnlist[i][0]
  const gap=planGap(f,d)
  const v=curve(d.age/5)*(1-curve((d.age-14)/9))
  if(gap>1.43&&role!==3&&connected(g,d,f)){
    thrust(g,f,bearing(f,d),Math.min(60*(gap-1.42),v*(role===1?6.3:17.2)),radius(role))
  }
  d.dart_x=f.x;d.dart_y=f.y+targetHeight(g,i);d.dart_z=f.z
  if(d.age>=d.span-4)d.hooked=0
}
function crossWater(g:Deck){
  const d=g.d
  const u=bounded(d.age/d.span),a=curve(u)
  d.x=d.start_x+(d.end_x-d.start_x)*a
  d.z=d.start_z+(d.end_z-d.start_z)*a
  d.air=1.84*Math.sin(pi*u)**1.39
  d.y=d.start_y+(d.end_y-d.start_y)*a+d.air
  if(d.age>=d.span){
    d.y=d.end_y;d.air=0;d.hooked=0;d.crossed++
    perform(d,FREE);d.link=-1;d.grace=20
    note(g,"land",d,d.yaw)
  }
}
function strike(g:Deck) {
  const d=g.d,card=attacks[d.action-CUT],heavy=d.action===CLEAVE
  let contacts=0
  for(let i=0;i<g.enemy.length;i++){
    const f=g.enemy[i],role=g.map.spawnlist[i][0]
    const range=card.reach+radius(role)-.34
    if(!readyFoe(g,i,range)||Math.abs(f.y-d.y)>1.24||!inFront(d,f,card.arc))continue
    const covered=f.shield&&inFront(f,d,1.24)
    const power=card.damage*(d.carried&4?1.19:1)*(f.broken?1.31:1)
    const amount=Math.round(power*(covered?(heavy?.34:.12):1))
    const y=role===3?1.47:heavy?.89:1.16
    const at=offset(f,bearing(f,d),0,y,radius(role)*.72)
    note(g,covered?"plate":"gash",at,d.yaw,heavy?1.4:1,i)
    d.victim=i;d.victim_time=133;d.damage+=Math.min(f.hp,amount)
    f.hp=Math.max(0,f.hp-amount);f.scar=11;f.awake=380
    f.hit_yaw=bearing(d,f)
    if(covered)notify(d,3,111)
    if(role===3&&d.phase===1&&f.hp<health[3]*.54)f.hp=Math.ceil(health[3]*.54)
    if(!f.hp){
      d.slain++;foeAct(f,DEAD);note(g,"sink",at,d.yaw,1,i)
      if(role===3)beginScene(g,5)
      if(d.lock===i)d.lock=-1
    }else if(role===3){
      if(d.phase===1&&f.hp<=Math.ceil(health[3]*.54)){
        d.phase=2;foeAct(f,SURGE);beginScene(g,4)
      }
    }else if(!covered){
      if(f.mode!==STAGGER&&(heavy||f.mode===WAIT||f.mode===ADVANCE||f.mode===RETREAT)){
        // A quick cut under the high pike buys time for the third slash.
        f.stagger=heavy?33:f.guard&&f.guard<=highPike.lower?23:15
        foeAct(f,STAGGER)
      }
      thrust(g,f,f.hit_yaw,heavy?10:4,radius(role))
    }
    contacts++
  }
  if(contacts&&!d.film){
    d.freeze=heavy?4:2;d.shudder=heavy?8:4
  }else if(!contacts)note(g,"miss",offset(d,d.yaw,0,1.24,1.42),d.yaw)
}
function requestAction(g:Deck){
  const {d,pad}=g
  const trigger=Number(pad.value("harpoon")>=385),power=Number(pad.value("split")>=421)
  const cast=pad.pressed("chain")||trigger&&!d.previous_harpoon
  const heavy=pad.pressed("heavy")||power&&!d.previous_split
  d.previous_harpoon=trigger;d.previous_split=power
  const input=pad.pressed("evade")?EVADE:cast?CAST:pad.pressed("drink")?DRAUGHT:
    heavy?CLEAVE:pad.pressed("light")?CUT:0
  if(input){d.queue=input;d.queue_left=input===EVADE?11:14}
}
function commit(g:Deck){
  const {d,pad}=g
  const action=d.queue_left?d.queue:pad.held("light")?CUT:0
  if(!action)return false
  const cut=d.action===CUT||d.action===BACK
  const chain=cut&&d.age>=d.span-8
  if(!chain&&d.action!==FREE)return false
  let success=false
  if(action===EVADE&&d.breath>=17){
    const v=wish(g)
    d.axis=v.amount?v.a:wrapAngle(d.yaw+pi)
    d.breath-=17;d.strain=27
    perform(d,EVADE,29);note(g,"evade",d,d.axis);success=true
  }else if(action===CAST){
    success=lineCast(g)
  }else if(action===DRAUGHT&&d.flasks&&d.hp<fullLife(d)){
    perform(d,DRAUGHT,70,44);note(g,"uncork",d);success=true
  }else if(action===CUT||action===CLEAVE){
    const id=action===CUT&&chain&&d.action===CUT?BACK:action
    const card=attacks[id-CUT]
    if(d.breath>=card.cost){
      const look=wish(g),turn=look.amount?look.a:d.azimuth
      const victim=readyFoe(g,d.lock,8)?d.lock:selectFoe(g,turn,3.55,1.31)
      d.axis=victim>=0?bearing(d,g.enemy[victim]):turn
      d.breath-=card.cost;d.strain=30;d.charge=victim
      perform(d,id,card.span,card.impact);success=true
    }
  }
  if(success)d.queue_left=0
  return success
}
function steer(g:Deck){
  const {d,pad}=g
  if(d.action!==FREE&&d.action!==FLY&&d.age>=d.span){
    d.hooked=0;perform(d,FREE)
  }
  commit(g)
  const input=wish(g)
  const pace=d.action===DRAUGHT?.31:d.action===FREE?1:0
  if(pace) {
    const run=pad.held("run")&&d.breath>5&&input.amount>.1&&d.action===FREE
    if(run){d.breath=Math.max(0,d.breath-.181);d.strain=17}
    const speed=(run?7.46:4.39)*input.amount*pace
    const yaw=d.lock>=0?bearing(d,g.enemy[d.lock]):input.a
    if(input.amount||d.lock>=0)d.yaw=slew(d.yaw,yaw,.184)
    d.vx+=bounded(-Math.sin(input.a)*speed-d.vx,-.967,.967)
    d.vz+=bounded(-Math.cos(input.a)*speed-d.vz,-.967,.967)
    stride(g,d,d.vx/60,d.vz/60,.346)
    if(d.action===DRAUGHT&&d.age===d.impact){
      d.flasks--;d.hp=Math.min(fullLife(d),d.hp+62);note(g,"mend",up(d,1.17))
    }
  }else if(d.station>=0)workStep(g)
  else if(d.action===EVADE){
    d.yaw=slew(d.yaw,d.axis,.29)
    thrust(g,d,d.axis,14.18*Math.sin(pi*bounded((d.age+1)/25))**1.21)
  }else if(d.action>=CUT&&d.action<=CLEAVE){
    const left=d.impact-d.age
    const f=g.enemy[d.charge]
    if(left>4&&f&&f.hp>0&&planGap(f,d)<5)d.axis=slew(d.axis,bearing(d,f),.089)
    if(left>=0)d.yaw=slew(d.yaw,d.axis,.178)
    if(left>0&&left<=9)thrust(g,d,d.yaw,d.action===CLEAVE?6.1:4.08)
    if(left===4)note(g,"cut",up(d,1.28),d.yaw,d.action===CLEAVE?1.5:1)
    if(left===0)strike(g)
  }else if(d.action===CAST)takeLine(g)
  else if(d.action===HAUL)haul(g)
  else if(d.action===FLY)crossWater(g)
  else if(d.action===REEL)thrust(g,d,d.axis,6*(1-curve(d.age/12)))
  if(!d.strain)d.breath=Math.min(100,d.breath+.635)
}
