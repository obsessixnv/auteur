function cutContact(g:Deck){
  const d=g.d
  if(d.action<CUT||d.action>CLEAVE)return
  const gap=d.age-d.impact
  if(gap===0){
    // Use the physical contact before recoil displaces the victim.
    const impact=g.cues.find(c=>(c.name==="plate"||c.name==="gash")&&c.from===d.charge)
    return (impact||g.cues.find(c=>c.name==="plate"||c.name==="gash"))?.at
  }
  if(d.film&&d.film!==4&&d.film!==5)return
  const i=d.charge,f=g.enemy[i]
  if(!f||Math.abs(d.y-f.y)>1.24||gap>8||(gap>0&&f.scar<=0))return
  const role=g.map.spawnlist[i][0],card=attacks[d.action-CUT]
  if(gap<0&&(!readyFoe(g,i,card.reach+radius(role)+.65)||!inFront(d,f,card.arc)))return
  const height=role===3?1.47:d.action===CLEAVE?.89:1.16
  return offset(f,bearing(f,d),0,height,radius(role)*.72)
}

function cutterFrame(g:Deck){
  const d=g.d
  const moving=d.action===FREE&&Math.hypot(d.vx,d.vz)>.32
  let aim=pt(d.aim_x,d.aim_y,d.aim_z)
  if(d.action===HAUL)aim=pt(d.dart_x,d.dart_y,d.dart_z)
  if(d.film===7)aim=up(g.enemy[0],1.94)
  const actor={p:d,yaw:d.yaw,clock:d.clock,step:d.distance,vx:d.vx,vz:d.vz,
    act:moving?"move":motions[d.action],age:d.age,span:d.span,impact:d.impact,aim,contact:cutContact(g)}
  g.hero=cutPose(g.world,actor,footing(g.map,d))
}
