function stormFrame(g:Deck){
  const d=g.d
  const portrait=d.film===1&&d.elapsed>=168&&d.elapsed<332
  const actor=d.film>=3&&d.film<=5?g.enemy[0]:d
  const bodyY=actor===d?0:1.75
  const yaw=portrait?pi:d.film?bearing(g.eye,actor):d.azimuth
  const a=offset(actor,yaw,-1.27,2.47+bodyY,-1.26)
  const b=offset(actor,yaw,1.28,1.98+bodyY,.41)
  g.world.body(10)!.place(a.x,a.y,a.z)
  g.world.body(11)!.place(b.x,b.y,b.z)
}
