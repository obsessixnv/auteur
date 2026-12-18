const WAIT=0,ADVANCE=1,ATTACK=2,RETREAT=3,STAGGER=4,DEAD=5,
      CHANT=6,DRAINED=7,SURGE=8,EMERGE=9
const blows=[
  {name:"jab",span:64,impact:32,reach:2.17,angle:.95,harm:19},
  {name:"hew",span:85,impact:47,reach:2.71,angle:1.28,harm:27},
  {name:"snipe",span:98,impact:65,reach:16,angle:0,harm:20},
  {name:"sweep",span:105,impact:52,reach:5.7,angle:1.76,harm:25},
  {name:"crush",span:124,impact:69,reach:5,angle:.98,harm:39},
  {name:"howl",span:132,impact:80,reach:20,angle:pi,harm:33},
  {name:"dive",span:90,impact:44,reach:4.39,angle:1.34,harm:30}
]
const wellRadius=3.32,crushRadius=2.32
function surgeReach(d:Row,f:Row){
  if(d.phase!==2||f.mode!==ATTACK||f.stroke!==4)return 0
  const age=f.age-blows[f.stroke].impact
  return age>=8&&age<=44?1+(age-8)*.41:0
}
function foeAct(f:Row,mode:number){f.mode=mode;f.age=0;f.guard=0;f.retreat=0}

// Once per opening, a brake guard plants his feet and lifts the pike.
// His facing stays fixed. Only a visible wind-up can draw the counter.
const highPike={mark:3.72,lift:12,lower:48,span:60,step:16}
function holdPike(g:Deck,i:number,gap:number){
  const f=g.enemy[i],d=g.d,k=highPike
  ++f.guard
  if(d.action!==CLEAVE||d.age!==8||f.guard-d.age<=k.lift||f.guard>k.lower||
     !inFront(f,d,.48)||!inFront(d,f,.65))return
  // Commit to one step. The jab still has to land by its usual rules.
  if(planAttack(g,i,0,gap))f.retreat=Math.min(1.46,k.mark-gap)
}
function wound(g:Deck,i:number,damage:number){
  const d=g.d,f=g.enemy[i]
  if(d.hp===0||d.grace||d.action===FLY||d.film)return
  if(d.action===EVADE&&d.age>=2&&d.age<=17){
    if(!d.clean_time){
      d.escapes++;d.breath=Math.min(100,d.breath+16);d.clean_time=28
      d.heat=Math.max(0,d.heat-57)
      note(g,"clean",up(d,.82),d.axis)
    }
    return
  }
  d.hp=Math.max(0,d.hp-damage);d.wounds++;d.shudder=14
  d.pulse=22;d.torn=19;d.grace=31
  d.axis=bearing(f,d);d.hooked=0;d.queue_left=0
  if(!d.hp){
    d.lock=-1;d.falls++;d.attempts++
    perform(d,FALL,119);note(g,"fall",d)
  }else{
    if(!(d.action===CLEAVE&&d.age>=18&&d.age<=26))perform(d,REEL,21)
    note(g,"hurt",up(d,1.14),d.axis,1,i)
  }
}
function planAttack(g:Deck,i:number,role:number,gap:number) {
  const d=g.d,f=g.enemy[i]
  const set=d.phase===1?[3,4,5,3,6,4]:[6,3,5,4,3,6,5]
  const k=role===3?(gap>7.5?(f.serial%3===2?5:6):set[f.serial%set.length]):role
  const card=blows[k]
  const range=role===3?(k===6?13:card.reach+.68):card.reach+(role===0?.75:role===1?.37:-1)
  if(gap>range||!inFront(f,d,role===3?.48:.625)||!pathOpen(g,f,d))return false
  let others=0
  for(const a of g.enemy){
    if(a.mode!==ATTACK)continue
    ++others
    if(Math.abs(blows[a.stroke].impact-a.age-card.impact)<25)return false
  }
  if(others>=2)return false
  foeAct(f,k===5?CHANT:ATTACK);f.stroke=k;f.serial++;f.hit=0
  f.tx=d.x;f.ty=d.y;f.tz=d.z
  note(g,k===5?"scream":k===2?"prime":role===3?"timber":"warn",f,f.yaw,1,i)
  return true
}
function swing(g:Deck,i:number,role:number){
  const f=g.enemy[i],d=g.d,k=f.stroke,card=blows[k]
  const until=card.impact-f.age
  const target=pt(f.tx,f.ty,f.tz)
  if(until>(k===2?24:role===3?25:14)){
    f.yaw=slew(f.yaw,bearing(f,d),role===3?.057:.077)
    f.tx=d.x;f.ty=d.y;f.tz=d.z
  }
  if(f.retreat&&f.age<=highPike.step){
    const weight=f.age===1||f.age===highPike.step?.5:1
    thrust(g,f,f.yaw,-60*f.retreat*weight/(highPike.step-1),radius(role))
  }
  if(k===6&&until>0&&until<28)
    thrust(g,f,f.yaw,18.48*curve((28-until)/8),radius(role))
  if((k===0||k===1||k===4)&&until>0&&until<=13){
    thrust(g,f,f.yaw,k===1?2.36:3.72,radius(role))
  }
  if(until===13)note(g,"tell",up(f,targetHeight(g,i)),f.yaw,1,i)
  if(k===3&&f.age>=41&&f.age<=63&&!f.hit){
    const a=wrapAngle(bearing(f,d)-f.yaw-widSweepYaw(f.age))
    const gap=planGap(f,d)
    // The head and shaft move through the arc over 23 poses. Resolve
    // contact once, even when a dodge carries the diver along with it.
    if(gap<=card.reach&&Math.abs(a)<.14+Math.atan2(.336,gap)&&
       pathOpen(g,f,d)&&Math.abs(f.y-d.y)<1.76){
      wound(g,i,card.harm)
      f.hit=1
    }
  }
  if(!until){
    const gap=planGap(f,d)
    const slam=k===4
    const front=k===2||k===5?target:offset(f,f.yaw,0,0,slam?4.5:card.reach*.75)
    const near=planGap(front,d)
    const y=ground(g.map,front.x,front.z)
    front.y=y< -100?f.y:y
    const shot=k===2?powderPath(g,f):undefined
    const at=shot?shot.end:up(front,k===5?.18:slam?.13:1.04)
    const valid=pathOpen(g,f,d)&&Math.abs(f.y-d.y)<(k===2?4:2.08)
    let hit=gap<=card.reach&&inFront(f,d,card.angle)
    if(slam)hit=near<crushRadius
    if(k===3)hit=false
    if(k===6){
      const delta=wrapAngle(bearing(f,d)-f.yaw)
      hit=gap<=card.reach&&Math.cos(delta)>0&&Math.abs(gap*Math.sin(delta))<1.17
    }
    if(shot)hit=shot.hit
    if(k===5)hit=near<wellRadius
    if(hit&&valid)wound(g,i,card.harm)
    if(k!==3)f.hit=1
    note(g,k===5?"plume":k===2?"shot":slam?"crash":"whip",at,f.yaw,1,i)
    if(role===3)d.shudder=Math.max(d.shudder,k===4?14:7)
  }
  // The second phase sends a ridge of brine out from the oar.
  // Once it reaches the opposite side the ground becomes safe again.
  const wave=surgeReach(d,f)
  if(wave){
    if(until===-8)note(g,"break",f,f.yaw)
    if(f.hit===1&&Math.abs(planGap(d,f)-wave)<.573&&pathOpen(g,f,d)){
      wound(g,i,19);f.hit=2
    }
  }
  if(f.age>=card.span){
    foeAct(f,RETREAT)
    f.delay=role===3?(d.phase===1?38:22):[36,51,59][role]
  }
}
function stalk(g:Deck,f:Row,role:number,speed:number,goal:number){
  const forward=(step:number)=>{
    const dest=offset(f,step,0,0,.91)
    return canStand(g,dest.x,dest.z,radius(role),ground(g.map,dest.x,dest.z))&&
      Math.abs(f.y-ground(g.map,dest.x,dest.z))<.625
  }
  if(!forward(goal)){
    const side=f.sway<0?-1:1
    for(const angle of [.61,-.61,1.12,-1.12,1.6,-1.6]){
      if(!forward(goal+side*angle))continue
      f.sway=angle<0?-side:side
      goal+=angle*side
      break
    }
  }
  thrust(g,f,goal,speed,radius(role))
}
function watch(g:Deck,i:number){
  const d=g.d,f=g.enemy[i],home=g.map.spawnlist[i],role=home[0],boss=role===3
  ++f.age
  elapse(f,["scar","wait","awake","broken","stagger"])
  if(f.mode===DEAD||!d.hp||boss&&!d.ready)return
  if(f.mode===ATTACK||f.mode===CHANT){swing(g,i,role);return}
  if(f.mode===STAGGER||f.mode===DRAINED){
    if(f.stagger)return
    if(boss)f.wait=24
    foeAct(f,ADVANCE)
  }
  if(f.mode===RETREAT){
    if(f.age<f.delay)return
    foeAct(f,ADVANCE)
  }
  if(role===1&&!f.shield&&f.broken===0)f.shield=1
  const gap=planGap(f,d)
  const sight=gap<(role===2?16.8:role===1?12:14.5)&&Math.abs(f.y-d.y)<4&&pathOpen(g,f,d)
  if(boss||sight&&(role===2||connected(g,f,d)))f.awake=331
  if(!f.awake){
    if(f.mode===WAIT)return
    const to=pt(home[1],0,home[2])
    if(planGap(to,f)>.39){
      f.yaw=slew(f.yaw,bearing(f,to),.11)
      stalk(g,f,role,2.38,f.yaw)
    }else{foeAct(f,WAIT);f.yaw=pi}
    return
  }
  if(f.mode===WAIT){foeAct(f,ADVANCE);note(g,"see",f,f.yaw,.75,i);f.wait=17}
  if(f.guard>0&&f.guard<highPike.span){holdPike(g,i,gap);return}
  const angle=bearing(f,d)
  f.yaw=slew(f.yaw,angle,boss?.053:.129)
  if(!f.guard&&!f.serial&&!f.wait&&gap<highPike.mark&&sight&&inFront(f,d,.4)&&
     g.map.veterans.includes(i)&&f.hp===health[role]){
    f.guard=1
    return
  }
  if(!f.wait&&planAttack(g,i,role,gap))return
  const near=role===2?5.4:boss?3.7:1.72
  const distance=gap-near
  if(distance>.37&&role!==2)stalk(g,f,role,[3.69,2.49,2.1,d.phase===2?4.7:3.25][role],angle)
  else if(role===2&&distance<0)stalk(g,f,role,1.87,angle+pi)
  else if(role!==3&&role!==2&&gap>.88&&f.wait>10)
    stalk(g,f,role,.89,angle+(i%2?1:-1)*1.51)
}
