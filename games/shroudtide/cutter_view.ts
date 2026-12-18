// The iron stay crosses the last stroke. Both the line and the blade
// use the same material point, halfway from the chest to the deck.
function cutStay(g:Deck) {
  return offset(g.d,g.d.yaw,.148,.066,2.025)
}
function cutStayMark(g:Deck) {
  return towards(g.widow?.core||up(g.enemy[0],1.26),cutStay(g),.5)
}

function cutContact(g:Deck){
  const d=g.d
  if(d.action<CUT||d.action>CLEAVE)return
  const gap=d.age-d.impact
  if(d.film===6&&gap<8)return cutStayMark(g)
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

function cutWork(g:Deck){
  const {d,map}=g
  if(d.station<0)return
  const f=map.fixtures[d.station],pivot=pt(f.x,ground(map,f.x,f.z),f.z)
  const [radius,y,z]=f.grip!
  const wheel=f.style==="winch"
  const angle=crankAngle(d.age-d.impact)
  const p=wheel?offset(pivot,f.yaw,-radius*Math.sin(angle),y+radius*Math.cos(angle),-z):
                offset(pivot,f.yaw,radius,y,-z)
  const remaining=Math.min(d.age,d.span-d.age)-d.impact
  const weight=curve((remaining+11)/11)
  const load=wheel?.246*(1-Math.cos(angle))*.5:0
  return {p,weight,load,bow:bounded((remaining+13)/13)}
}
function cutterFrame(g:Deck){
  const d=g.d
  const moving=d.action===FREE&&Math.hypot(d.vx,d.vz)>.32
  let aim=pt(d.aim_x,d.aim_y,d.aim_z)
  if(d.action===HAUL)aim=pt(d.dart_x,d.dart_y,d.dart_z)
  if(d.bait>=0&&(d.action===CAST||d.action===HAUL)){
    aim=g.crew?.[d.bait]?.ring||g.widow?.core||aim
  }
  const tether=d.win&&d.choice===2?1:d.film===7?cutEase(d.elapsed,11,28):0
  if(d.film===7||tether)aim=g.widow?.core||up(g.enemy[0],1.94)
  const arrival=d.film===1?d.elapsed:undefined
  const foe=g.enemy[d.lock]
  const look=foe?up(foe,d.chapter===3?2.54:1.55):d.decision?g.widow?.core:undefined
  const age=d.win&&d.action===KNEEL?d.span:d.age
  const actor={p:d,yaw:d.yaw,clock:d.clock,step:d.distance,vx:d.vx,vz:d.vz,
    act:moving?"move":motions[d.action],age,span:d.span,impact:d.impact,aim,tether,
    arrival,look,contact:cutContact(g),work:cutWork(g)}
  g.hero=cutPose(g.world,actor,footing(g.map,d))
}
