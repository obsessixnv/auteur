function cutterFrame(g:Deck){
  const d=g.d
  const moving=d.action===FREE&&Math.hypot(d.vx,d.vz)>.32
  let aim=pt(d.aim_x,d.aim_y,d.aim_z)
  if(d.action===HAUL)aim=pt(d.dart_x,d.dart_y,d.dart_z)
  if(d.film===7)aim=up(g.enemy[0],1.94)
  const actor={p:d,yaw:d.yaw,clock:d.clock,step:d.distance,vx:d.vx,vz:d.vz,
    act:moving?"move":motions[d.action],age:d.age,span:d.span,impact:d.impact,aim}
  g.hero=cutPose(g.world,actor,footing(g.map,d))
}
