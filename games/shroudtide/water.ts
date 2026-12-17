function waterFrame(g:Deck){
  const d=g.d,t=d.clock/60
  const heave=.119*Math.sin(t*.72)+.069*Math.cos(t*1.21)
  g.world.set("sea_lift",heave)
  g.world.set("sea_drift",2.63*Math.sin(t*.29))
  g.world.set("sea_swirl",.82*Math.cos(t*.49))
  if(d.chapter===3){
    d.waterline=29.826+d.tide*.359+Math.max(0,d.tide-1)*.64+.115*heave
    g.world.body(6088)!.place(0,d.waterline,-56)
  }else d.waterline=(d.chapter===2?18.9:.6)+heave
}
