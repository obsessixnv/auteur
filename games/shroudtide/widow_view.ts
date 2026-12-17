function widowFrame(g:Deck){
  const d=g.d
  if(d.chapter!==3)return
  const f=g.enemy[0]
  let act="idle",age=f.age,span=1,impact=-1
  if(!d.ready||d.film===3){
    act="surface";span=lengthOf[3];age=d.film===3?d.elapsed:0
  }else if(d.film===4){
    act="rage";span=lengthOf[4];age=d.elapsed
  }else if(f.mode===DEAD){
    const fasten=d.choice===2
    act=fasten?"bind":"drown";span=fasten?180:lengthOf[5]
    // Hold the final breath until the player cuts or fastens the link.
    const after=d.win?235:Math.max(0,d.elapsed-24)
    age=d.film===5?Math.min(169,d.elapsed):d.decision?169:fasten?after:169+after
  }else if(f.mode===DRAINED){
    act="drained";span=168
  }else if(f.mode===ATTACK||f.mode===CHANT){
    const card=blows[f.stroke]
    act=card.name;span=card.span;impact=card.impact
  }else if(f.mode===ADVANCE&&Math.hypot(f.vx,f.vz)>.18)act="move"
  const a={p:f,yaw:f.yaw,clock:d.clock,step:f.pace,vx:f.vx,vz:f.vz,act,age,span,
     impact,aim:pt(d.x,d.y+1,d.z),phase:d.phase}
  g.widow=widPose(g.world,a,footing(g.map,f))
}
