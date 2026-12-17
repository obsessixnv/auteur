// The direction needle points to the next visible opening on the route.
// It never steers or turns the player. A first visit works without it.
function plotCourse(g:Deck){
  const {map:m,d}=g
  function mark(task:number,p:number[]|Vec3){
    const target=Array.isArray(p)?pt(p[0],0,p[1]):p
    const a=wrapAngle(d.azimuth-bearing(d,target))
    return {task,direction:(8+Math.round(a*4/pi))%8}
  }
  function tool(name:string,key=0){
    const item=m.tools.find(t=>t[2]===name&&(!key||t[3]===key))!
    return [item[0],item[1]]
  }
  function passage(){
    return mark(3,d.z>m.gates[m.gates.length-1].z+4?
         [m.exit[0],m.gates[m.gates.length-1].z]:m.exit)
  }
  if(d.chapter===0){
    if(d.z> -65)return mark(1,d.z> -25?[0,-30]:m.links[0].b)
    if(hasKey(d,1))return passage()
    return mark(2,d.x>13?[6,-127]:d.z> -113?[0,-105]:d.z> -157?[0,-150]:tool("wheel"))
  }
  if(d.chapter===1){
    if(d.z> -50){
      if(hasKey(d,1))return mark(7,[0,-70])
      if(d.z> -22)return mark(4,[0,-27])
      return mark(4,d.x> -22?[-27,-27]:[-27,-58])
    }
    if(d.x< -16)return mark(5,d.z> -74?[-34,-70]:d.x< -30?[-31,-86]:m.links[0].b)
    if(d.x>23)return mark(7,d.z> -83?[37,-88]:[15,-88])
    if(!hasKey(d,1)&&d.z> -96)return mark(6,tool("shortcut"))
    if(hasKey(d,2))return passage()
    return mark(7,d.z> -116?[12,-110]:tool("wheel"))
  }
  if(d.chapter===2){
    if(hasKey(d,4))return passage()
    const lower=d.z> -42,upper=d.z< -103
    if(!hasKey(d,3)){
      const west=!hasKey(d,1)&&(hasKey(d,2)||d.x<5)
      const task=west?8:9,side=west?-20:20
      if(lower&&d.z> -21)return mark(task,[0,-26])
      if(lower&&Math.abs(d.x-side)>4)return mark(task,[side,-32])
      if(upper&&Math.abs(d.x-side)>4)return mark(task,[side,-109])
      if(!upper&&!lower&&Math.abs(d.x-side)>9)return mark(task,d.z> -63?[d.x,-32]:[d.x,-109])
      if(!west&&d.z> -65)return mark(task,m.links[0].b)
      if(west&&d.z> -68)return mark(task,[-20,-71])
      return mark(task,tool("chain",west?1:2))
    }
    return mark(10,d.z> -107?[d.x< -5?-19:d.x>5?20:0,-111]:Math.abs(d.x)>6?
         [0,-116]:d.z> -145?[0,-145]:tool("wheel"))
  }
  const f=g.enemy[0]
  if(!d.ready)return d.z> -9&&d.rest_index<0?mark(11,m.rests[0]):mark(12,[0,-39])
  return mark(f.mode===CHANT?13:f.mode===DRAINED?14:15,f)
}
function advice(g:Deck,stick:boolean){
  const {d,map,enemy}=g
  if(d.hp===0||d.paused||d.film||d.action===KNEEL||d.action===RISE)return 0
  if(d.chapter===3&&d.ready){
    const f=enemy[0]
    if(f.mode===CHANT)return 9
    if(f.mode===DRAINED&&d.paralysed<3)return 10
    if(f.mode===ATTACK&&f.stroke===4&&d.phase===2&&f.age>38)return 11
  }
  if(d.hp<.48*fullLife(d)&&d.flasks&&d.action!==DRAUGHT)return 5
  if(d.clean_time&&d.escapes===1)return 19
  if(d.chapter===0){
    if(d.z> -10&&d.slain===0){
      return d.active%336<185?(stick?2:1):18
    }
    if(d.z> -41&&!d.slain){
      const f=enemy[0]
      if(f.mode===ATTACK&&f.age>2&&d.escapes===0)return 4
      if(d.lock<0)return 3
      if(!d.damage)return 6
      if(!d.escapes)return 4
    }
    if(d.z< -39&&d.z> -50&&d.rested===0)return 16
    if(d.z< -50&&d.z> -60&&!d.crossed)return 17
    if(d.z< -113&&d.z> -132&&d.x>9&&!(d.carried&1))return 15
  }
  for(let i=0;i<enemy.length;i++){
    const f=enemy[i]
    if(f.hp<=0||!f.awake)continue
    if(f.shield&&!d.spills&&planGap(d,f)<14)return 7
    if(f.mode===ATTACK&&f.stroke===2&&f.age<=62&&d.chapter===0&&d.slain<8)return 8
  }
  if(d.chapter===1&&!hasKey(d,1)&&d.z> -46&&d.x> -14&&d.z< -19)return 13
  if(d.chapter===2&&!hasKey(d,3)&&d.z< -18&&d.z> -41)return 14
  if(d.lock<0&&(d.z< -65&&d.z> -82&&d.chapter===0||d.active%2520<173))return 12
  return 0
}
function filmLines(d:Row){
  const t=d.elapsed
  function line(n:number,a:number,b:number){
    return {text:n,volume:curve((t-a)/13)*curve((b-t)/14)}
  }
  switch(d.film){
    case 1:return t<166?line(1,19,164):t<332?line(2,175,329):line(3,354,521)
    case 2:return line(3+d.chapter,11,d.chapter===3?164:153)
    case 3:return t<244?line(7,118,242):line(8,249,365)
    case 4:return line(9,77,267)
    case 5:return t<142?line(10,6,137):line(11,151,275)
    case 6:return t<237?line(12,86,227):line(13,251,427)
    case 7:return t<214?line(14,32,207):line(15,236,422)
  }
  return {text:0,volume:0}
}
function dialLock(g:Deck,i:number){
  const {world:w,d}=g
  const mark=w.body(7630)!
  if(i<0){if(mark.position.y> -45)mark.place(0,-55,0);return}
  const f=g.enemy[i]
  const at=d.chapter===3?g.widow?.core||up(f,2.52):
        g.crew?.[i]?.ring||up(f,targetHeight(g,i))
  const ray=normal3(difference(at,g.eye),pt(0,0,-1))
  const p=sum3(g.eye,ray,1.396)
  setPart(w,7630,p,aimLine(g.eye,at))
}
function instrumentsFrame(g:Deck){
  const {d,world:w,pad}=g
  const old=(k:string)=>w.value("ui_"+k)
  const write=(k:string,x:number|boolean)=>{
    const v=Number(x)
    if(v!==old(k))w.set("ui_"+k,v)
  }
  const show=!d.hidden&&!d.paused
  const main=show&&!!d.started&&!d.film&&!d.decision&&!d.win
  const play=main&&d.hp>0
  const boss=play&&d.chapter===3&&!!d.ready
  const guide=play&&pad.held("guide")
  const inFilm=show&&!!d.film
  const caption=filmLines(d)
  const letterbox=inFilm?bounded((d.elapsed+1)/11):0
  const title=show&&!d.started
  write("title",title);write("pause",d.paused)
  write("invite",title?.871+.127*Math.sin(d.clock*.04):0)
  write("play",play)
  write("film",inFilm);write("box",letterbox)
  write("fade",inFilm?1-curve(d.elapsed/18):0)
  write("caption",inFilm&&caption.volume>0?caption.text:0)
  write("voice",caption.volume)
  // The final decision must stay actionable even during a clean capture.
  write("choice",d.decision&&!d.paused)
  const lost=main&&d.hp<=0
  write("end",lost?1:d.win&&show?d.choice+1:0)
  write("endfade",lost?curve((d.age-48)/25):1)
  const life=d.hp/fullLife(d)
  const trailing=d.torn>3?old("damage"):old("damage")-.0087
  write("hp",life);write("damage",Math.max(life,trailing))
  write("breath",d.breath/100)
  write("line",bounded(1-d.heat/81));write("scar",curve(d.pulse/24)*.67)
  const i=d.lock>=0?d.lock:d.victim_time?d.victim:-1
  const duel=play&&!boss&&i>=0
  const role=boss?3:i<0?0:g.map.spawnlist[i][0]
  write("boss",boss);write("phase",boss?d.phase:0)
  write("duel",duel);write("rival",duel?1+role:0)
  write("enemy",duel||boss?bounded(g.enemy[boss?0:i].hp/health[role]):0)
  if(!d.paused)dialLock(g,play&&!d.view_lost?d.lock:-1)
  const directions=guide?plotCourse(g):undefined
  write("guide",guide)
  write("goal",directions?.task||0)
  write("direction",directions?.direction||0)
  const n=play&&!guide&&d.notice>0?d.toast:0
  const district=n>=10&&n<=13
  write("port",district?n-9:0)
  write("notice",district?0:n===18&&hasKey(d,3)?20:n)
  const wash=district?d.notice-(d.chapter===0?153:42):d.notice
  write("wash",curve(wash/26));write("clean",play&&!guide?curve(d.clean_time/22):0)
  const verb=play&&!guide&&d.action===FREE?d.prompt:0
  // Bindings are logical actions. Only infer the input device from controls
  // unique to a stick or a keyboard. Leave the other dual labels in place.
  let stick=!!old("stick")
  if(pad.held("walk")||pad.held("strafe")||pad.held("view_y")||pad.held("view_x"))stick=true
  if(pad.held("north")||pad.held("south")||pad.held("west")||pad.held("east")||
     pad.held("pan")||pad.held("tilt"))stick=false
  write("stick",stick)
  const hint=play&&!guide&&!verb&&d.action!==FLY?advice(g,stick):0
  write("verb",verb);write("hint",hint);write("message",verb>0||hint>0)
}
