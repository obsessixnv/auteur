// The guide points through reachable doors and turns around walls. It does
// not steer the diver. Every length and position comes from the current decks.
type Chart={blocks:number[][],routes:{task:number,flags:number,nodes:number[][]}[]}
function sightLane(d:Row,blocks:number[][],x:number,z:number,r:number) {
  const dx=x-d.x,dz=z-d.z
  for(const w of blocks){
    if(w[4]&&hasKey(d,w[4]))continue
    let a=0,b=1
    if(dx===0){if(d.x<w[0]-r||d.x>w[1]+r)continue}
    else{
      const k=(w[0]-r-d.x)/dx,l=(w[1]+r-d.x)/dx
      a=Math.max(0,Math.min(k,l));b=Math.min(1,Math.max(k,l))
      if(a>b)continue
    }
    if(dz===0){if(d.z<w[2]-r||d.z>w[3]+r)continue}
    else{
      const k=(w[2]-r-d.z)/dz,l=(w[3]+r-d.z)/dz
      if(Math.max(a,Math.min(k,l))>Math.min(b,Math.max(k,l)))continue
    }
    return false
  }
  return true
}
function lineOfTravel(d:Row,task:number,flags:number){
  const chart=charts[d.chapter]
  const route=chart.routes.find(p=>p.task===task&&p.flags===flags)!
  // Aiming farther down the same path keeps the pointer steady as the
  // diver passes the corner. Near walls, allow the actual boot clearance.
  const radius=sightLane(d,chart.blocks,d.x,d.z,.531)?.531:.344
  let best=Infinity,point:number[]|undefined
  for(const p of route.nodes){
    if(p[2]>best)break
    const total=p[2]*1.012+Math.hypot(p[0]-d.x,p[1]-d.z)
    if(total>=best||!sightLane(d,chart.blocks,p[0],p[1],radius))continue
    best=total;point=p
    if(p[2]===0)break
  }
  return point
}
function plotCourse(g:Deck){
  const {map:m,d}=g
  function mark(task:number,p:number[]|Vec3){
    const target=Array.isArray(p)?pt(p[0],0,p[1]):p
    const a=wrapAngle(d.azimuth-bearing(d,target))
    return {task,direction:(16+Math.round(a*8/pi))%16}
  }
  if(d.chapter===3){
    const f=g.enemy[0]
    if(!d.ready)return d.z> -9&&d.rest_index<0?mark(11,m.rests[0]):mark(12,[0,-39])
    return mark(f.mode===CHANT?13:f.mode===DRAINED?14:15,f)
  }
  let goal=0,flags=0
  if(hasKey(d,1<<d.chapter)){
    goal=3;flags=d.flags&((2<<d.chapter)-1)
  }else if(d.chapter===0)goal=2
  else if(d.chapter===1){
    goal=hasKey(d,1)?7:6;flags=d.flags&1
  }else if(hasKey(d,3)){goal=10;flags=3}
  else if(hasKey(d,1))goal=9
  else if(hasKey(d,2))goal=8
  else goal=d.x>4?9:8
  const p=lineOfTravel(d,goal,flags)
  if(!p||d.action===FLY)return undefined
  let task=goal
  if(d.chapter===0&&d.z> -66)task=1
  if(goal===6)task=d.z> -50?4:d.x< -16?5:6
  if(p[3]&&Math.hypot(d.x-p[0],d.z-p[1])<4.1){
    const link=m.links[0]
    return mark(task,p[0]===link.a[0]&&p[1]===link.a[1]?link.b:link.a)
  }
  return mark(task,p)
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
    // A single heavy cut can finish the first duel before its wind-up.
    // Teach the evade on the clear approach to the first pump as well.
    if(d.slain===1&&!d.escapes&&d.z> -39)return 4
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
  write("heart",play?(d.carried&2?2:1):0)
  const life=d.hp/fullLife(d)
  const trailing=d.torn>3?old("damage"):old("damage")-.0087
  write("hp",life);write("damage",Math.max(life,trailing))
  write("breath",d.breath/100)
  write("line",bounded(1-d.heat/81));write("scar",curve(d.pulse/24)*.67)
  const i=d.lock>=0?d.lock:d.victim_time?d.victim:-1
  // Briefly show the final drain, then leave the sightline clear.
  const duel=play&&!boss&&i>=0&&(g.enemy[i].hp>0||g.enemy[i].age<16)
  const role=boss?3:i<0?0:g.map.spawnlist[i][0]
  write("boss",boss);write("phase",boss?d.phase:0)
  write("duel",duel);write("rival",duel?1+role:0)
  write("enemy",duel||boss?bounded(g.enemy[boss?0:i].hp/health[role]):0)
  write("lock",play&&d.lock>=0?boss?2:1:0)
  if(!d.paused)dialLock(g,play&&!d.view_lost?d.lock:-1)
  const directions=guide?plotCourse(g):undefined
  write("guide",!!directions)
  write("goal",directions?.task||0)
  write("direction",directions?.direction||0)
  let n=play&&!guide&&d.notice>0?d.toast:0
  // A missed cast can precede the song by less than a notice's lifetime.
  if(n===2&&vulnerable(g,0))n=0
  const district=n>=10&&n<=13
  write("port",district?n-9:0)
  write("notice",district?0:n===18&&hasKey(d,3)?20:n)
  const wash=district?d.notice-(d.chapter===0?153:42):d.notice
  write("wash",curve(wash/26));write("clean",play&&!guide?curve(d.clean_time/22):0)
  // A return crossing is available as soon as the diver turns back.
  // Leave the outbound view free of directions toward the previous bank.
  const atLanding=d.crossed>0&&Math.hypot(d.x-d.end_x,d.z-d.end_z)<4.2
  const returning=d.prompt===10&&atLanding
  const busy=(d.prompt===9||d.prompt===10)&&readyFoe(g,d.lock,15)
  const verb=play&&!guide&&!returning&&!busy&&d.action===FREE?d.prompt:0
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
