// The harbour watch. Distances are in metres. A foot keeps its horizontal
// anchor while planted, including during turns and interrupted swings.
function watchBoot(g:Deck,i:number,f:Row,s:number,width:number,lead:number,
                   speed:number,drop:number,first:boolean){
  const key="watch"+i+"_"+(s===-1?"left_":"right_"),w=g.world
  const get=(k:string)=>w.value(key+k)
  const set=(k:string,n:number)=>{if(get(k)!==n)w.set(key+k,n)}
  const goal=offset(f,f.yaw,width*s,0,lead*s+.02+drop*.29)
  let x=get("x"),z=get("z"),yaw=get("yaw")
  let left=get("time"),steps=get("step")
  const err=Math.hypot(goal.x-x,goal.z-z)
  const high=Math.abs(wrapAngle(yaw-f.yaw))
  if(first||err>1.376){
    x=goal.x;z=goal.z;yaw=f.yaw;left=0
  }else if(!left&&(err>.143||high>.4)){
    const partner=w.value("watch"+i+"_"+(s===-1?"right_":"left_")+"time")
    // In a backstep the leading boot must leave first to keep its knee bent.
    const next=f.retreat&&f.age<=highPike.step?s<0:Math.sin(f.pace*4.43)*s>.02
    if(err>(f.retreat?.276:.404)||high>.97||(!partner&&(next||speed<.73))){
      steps=speed>3.64?9:speed>1.8?12:15
      left=steps
    }
  }
  let rise=0
  if(left>0){
    const t=1-(left-1)/steps
    const lift=Math.sin(t*pi)
    const forward=bounded(.086*speed,0,.286)*(1-.32*drop)
    const aim=sum3(goal,normal3(pt(f.vx,0,f.vz),pt(0,0,0)),forward)
    const weight=bounded((.48+1.17*Math.sin(t*.7*pi))/left)
    x+=(aim.x-x)*weight;z+=(aim.z-z)*weight
    yaw=wrapAngle(yaw+wrapAngle(f.yaw-yaw)*weight)
    rise=(.054+.061*bounded(speed/3.65))*lift
    left--
  }
  const floor=footing(g.map,f),u=Math.sin(yaw),v=Math.cos(yaw)
  const fore=floor(x-u*.201,z-v*.201),heel=floor(x+u*.068,z+v*.068)
  const pitch=bounded(Math.atan2(fore-heel,.269),-.42,.42)
  const roll=bounded(Math.atan2(floor(x+v*.07,z-u*.07)-floor(x-v*.07,z+u*.07),.14),-.36,.36)
  const y=Math.max(floor(x,z),heel+(fore-heel)*.252)+.087+rise
  set("x",x);set("y",y);set("z",z);set("time",left);set("yaw",yaw);set("step",steps)
  return {p:pt(x,y,z),q:ori(yaw-s*.084,pitch,roll)}
}
function crewPose(g:Deck,i:number){
  const f=g.enemy[i],c=g.map.spawnlist[i][0],w=g.world
  const id=200+22*i
  const k="watch"+i+"_present"
  const distance=planGap(f,g.d)
  const present=w.value(k)
  const dead=f.mode===DEAD
  if((distance>89&&!f.awake)||dead&&f.age>233){
    if(present){
      for(let j=0;j<(c===1?18:17);j++)w.body(id+j)!.place(0,-55,0)
      w.set(k,0)
    }
    return undefined
  }
  // An idle distant actor keeps its last placement. Movement, damage and
  // death always evaluate. Nearby weapons and tow rings are live each tick.
  if(present&&distance>39&&f.mode===WAIT&&f.age>1&&g.d.clock%17!==i%17)return undefined
  if(!present)w.set(k,1)
  const part=(slot:number,p:Vec3,q:Quat)=>setPart(w,id+slot,p,q)
  const armored=c===1,rifle=c===2,thin=c===0,age=f.age
  const speed=Math.hypot(f.vx,f.vz),walk=bounded(speed/3.3)
  const sway=Math.sin(f.pace*4.43)*walk
  const rest=Math.sin(g.d.clock*.047+i*2.37)
  const hit=blows[c].impact
  const attack=f.mode===ATTACK
  const veteran=g.map.veterans.includes(i)
  let raised=0
  if(veteran){
    const latch="watch"+i+"_latch",last=w.value(latch),p=highPike
    const lift=f.retreat?1-curve(age/(hit-14)):
      curve(f.guard/p.lift)*(1-curve((f.guard-p.lower)/(p.span-p.lower)))
    // Let the pike fall over several frames if a blow interrupts the hold.
    raised=Math.max(lift,last-.125)
    if(raised!==last)w.set(latch,raised)
  }
  const prep=attack?curve(age/(hit-14))*(1-curve((age-hit+15)/14)):0
  const drive=attack?curve((age-hit+13)/13)*(1-curve((age-hit-3)/(c===0?19:31))):0
  const aim=attack?curve(age/32)*(1-curve((age-hit-9)/20)):0
  const recoil=rifle&&attack?curve((age-hit)/3)*(1-curve((age-hit-4)/15)):0
  const hurt=f.mode===STAGGER?(1-curve((age-5)/26))*curve((age+1)/6):0
  const fall=dead?curve(age/43):0
  const sink=dead?2.36*curve((age-166)/67):0
  const hunch=thin?.128:armored?.058:.072
  const bend=rifle?.08*aim-.1*recoil:.364*drive-.125*prep
  const yaw=f.yaw
  const settle=dead?.19*curve(age/12)*(1-fall):0
  const radius=armored?.189:thin?.144:.131
  const step=armored?.096:.116
  const left=watchBoot(g,i,f,-1,radius,-step,speed,fall,!present)
  const right=watchBoot(g,i,f,1,radius,-step,speed,fall,!present)
  const mid=(left.p.y+right.p.y)*.5
  const mount=offset(f,yaw,.02*sway+.083*fall,0,.052*drive-.23*fall)
  const bob=(.011*rest-.047*Math.abs(sway)-.076*hurt-.058*prep-.037*drive)
  mount.y=Math.min(mid+.831+bob,f.y+.943)-.698*fall-settle-sink
  const lean=-(hunch+bend)+hurt*.34+fall*1.48-.019*rest
  const bank=sway*.071+(i%2?1:-1)*(.106*hurt+.39*fall)
  const twist=rifle?.34*aim:thin?(prep*.38-drive*.231):.282*prep-.33*drive
  const spine=ori(yaw+twist-.139*sway,lean,bank)
  const neck=local(mount,spine,0,.612,-.036)
  const head=ori(yaw-.079*rest+(dead?fall*.69:0),-.037+rest*.054-.38*hurt+.95*fall-.2*recoil,bank)
  part(0,mount,spine)
  part(1,neck,head)
  const eyes=local(neck,head,0,.153,armored?-.241:-.124)
  let tip=pt(0,0,0),ring=local(mount,spine,0,.32,-.136)
  const shafts:Place[]=[]
  for(const s of [1,-1]){
    const hip=offset(mount,yaw,s*(armored?.132:.101),0,0)
    const foot=s<0?left:right
    const knee=orient(ori(yaw),.154*s,0,-1)
    const legs=poseChain(hip,foot.p,knee,.457,.451)
    const row=s<0?10:13
    part(row,hip,lineBone(hip,legs.middle,yaw))
    part(row+1,legs.middle,lineBone(legs.middle,legs.end,yaw))
    part(row+2,foot.p,foot.q)
    const wave=bounded(walk+.15*drive)
    const flutter=.063*Math.sin(g.d.clock*.16+i)*wave+.079*rest
    part(s<0?2:3,mount,ori(yaw+.06*sway,.083+wave*.15+s*.16*sway+.91*fall,
          s*(.038+wave*.19)+flutter))
    const elbowId=s<0?4:7
    const armpit=local(mount,spine,s*(armored?.302:thin?.222:.2),.49,0)
    const down=fall>.66
    const flip=armored&&s<0&&f.broken>0?curve((212-f.broken)/15)*(1-curve((44-f.broken)/44)):0
    let x=s*(armored?.36:.291),y=.046,z=.178+s*.23*sway
    let prone:Quat=ori(yaw-.356,-.69)
    if(s>0&&thin){
      x+=.147*prep-.18*drive;y+=.213*prep+.139*drive
      z+=.209-.342*prep+.452*drive
      y+=.28*raised;z-=.12*raised
      prone=ori(yaw-.37*(1-drive)-.28*prep+.26*raised,
          -.43*(1-drive)+.686*prep-.037*drive+1.62*raised)
    }else if(s>0&&armored){
      x+=.121+.103*prep-.315*drive;y+=.118+.712*prep+.114*drive
      z+=.122-.154*prep+.56*drive
      prone=ori(yaw-.577*(1-drive)-.239*prep,-.197*(1-drive)+1.62*prep-.023*drive,.33-.267*drive)
    }else if(s>0){
      x=.209;y=.188+.321*aim+.043*recoil
      z=.365+.044*aim-.15*recoil
      prone=ori(yaw+.12*(1-aim),-.67*(1-aim)+.38*recoil)
    }else if(armored){
      x=-.267-.49*flip;y=.196-.196*flip-.092*prep
      z=.538-.416*flip-.245*drive
    }else if(rifle){
      const rifleTop=shafts[0]
      if(rifleTop){
        const side=poseChain(armpit,rifleTop,orient(ori(yaw),-.37,-1,.106),.329,.336)
        part(4,armpit,lineBone(armpit,side.middle,yaw))
        part(5,side.middle,lineBone(side.middle,side.end,yaw))
        part(6,side.end,ori(yaw,-.37,.19))
        continue
      }
    }else{
      x-=.143*prep;y+=.053+.149*prep
      z+=.211+.129*prep-.271*drive
    }
    const position=offset(mount,yaw,x,y+.027*rest,z)
    const collapse=local(mount,spine,x+s*.23,.177,.12)
    const sight=rifle&&s>0&&attack?powderAim(f):undefined
    const goal=sight?towards(position,sight.hand,aim):towards(position,collapse,fall)
    const pole=orient(ori(yaw),s*.61,-.77,.54)
    const arm=poseChain(armpit,goal,pole,.336,.333)
    part(elbowId,armpit,lineBone(armpit,arm.middle,yaw))
    part(elbowId+1,arm.middle,lineBone(arm.middle,arm.end,yaw))
    const hand=arm.end
    if(s>0){
      if(sight){
        prone=ori(yaw+wrapAngle(sight.yaw-yaw)*aim,-.67*(1-aim)+sight.pitch*aim+.38*recoil)
      }
      if(dead)prone=ori(yaw-.322-.95*fall,-.217*(1-fall),.4*fall)
      if(dead&&veteran&&present&&age<9){
        // Roll from the actual pike angle if killed during the lift or jab.
        const q=w.body(id+16)!.rotation
        const n=(q.x*prone.x+q.y*prone.y+q.z*prone.z+q.w*prone.w<0?-1:1)*(9-age)
        prone=rotation(prone.x+n*q.x,prone.y+n*q.y,prone.z+n*q.z,prone.w+n*q.w)
      }
      part(9,hand,prone)
      part(16,hand,prone)
      tip=local(hand,prone,0,rifle?.077:armored?.083:0,-(rifle?1.197:armored?1.697:1.318))
      if(rifle)shafts.push(local(hand,prone,0,.018,-.22))
    }else{
      const guard=ori(yaw+.115+1.49*flip,.058-.341*flip+(down?1.21*fall:0),-.103-.815*flip)
      part(6,hand,guard)
      if(armored){
        part(17,hand,guard)
        ring=local(hand,guard,0,.11,-.282)
      }
    }
  }
  return {tip,ring,eyes}
}
function crewFrame(g:Deck){
  if(g.d.chapter===3)return
  g.crew=g.enemy.map((_,i)=>crewPose(g,i))
}
