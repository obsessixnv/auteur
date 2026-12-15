// A reusable pool of fragments. All trajectories start at the impact tick,
// in metres. Only the ship's collision envelope can trigger a break.
function scatter(w:World, f:Flight, obstruction:number, age:number) {
  const [d,x,h,kind]=course()[obstruction]
  const t=age/60
  const side=w.value("strike_x")
  const centre=w.value("strike_y")
  for(let i=0;i<17;i++) {
    const piece=w.body(850+i)!
    const beam=i<5, block=i>=5 && i<10
    if((beam && kind!==1) || (block && kind!==0)) continue
    const a=obstruction*13+i*5.7
    const px=beam ? (i-2)*6 : block ? x : side+.42*Math.cos(a)
    const py=beam ? h : block ? (i-5)*1.95 : centre+.35*Math.sin(a)
    const dx=px-side, dy=py-centre
    const dir=dx===0 ? (i%2 ? 1 : -1) : Math.sign(dx)
    const energy=1/(1+.18*Math.hypot(dx,dy))
    const vx=dir*energy*(beam ? 11 : block ? 8 : 3+7*Math.abs(Math.sin(a)))
    const vy=energy*((beam ? 2 : block ? 3 : 7)+2.5*Math.cos(a)+dy*.8)
    const vz=energy*(8+5*Math.sin(a))
    const y=py+vy*t-4.905*t*t
    const z=-d-vz*t
    // Emit a splash once, at the downward crossing of the water plane.
    const prev=t-1/60
    if(t>0 && y<=0 && py+vy*prev-4.905*prev*prev>0 && (block || beam))
      w.effect("dust",{x:(px+vx*t)*unit(),y:0,z:z*unit()})
    if(y< -3 || z+f.range>3 || age===148) {
      piece.place(0,-12,0)
      continue
    }
    const turn=t*energy*(block ? 1.8 : beam ? 1.1 : 7)
    piece.place((px+vx*t)*unit(),y*unit(),z*unit())
    piece.turn(Math.sin(a)*Math.sin(turn),0,dir*Math.cos(a)*Math.sin(turn),Math.cos(turn))
  }
}

function wreckage(w:World,s:Flight,f:Flight) {
  if(s.broken!==f.broken) {
    // At most one break per 65 ticks. Clear every part on pool reuse.
    for(let i=0;i<17;i++) w.body(850+i)!.place(0,-12,0)
    w.set("strike",w.tick)
    w.set("strike_x",f.x)
    w.set("strike_y",f.y)
    w.set("fractures",w.value("fractures")+1)
    w.body(99+f.broken)!.place(0,-12,0)
    const [d]=course()[f.broken-1]
    for(const dir of [-1,1]) {
      const p={x:(f.x+.7*dir)*unit(),y:f.y*unit(),z:-d*unit()}
      w.effect("sparks",p,{x:dir,y:.8,z:-.3})
      w.effect("dust",p,{x:dir,y:.45,z:0})
    }
  } else if(f.broken && w.tick-w.value("strike")<=148) {
    scatter(w,f,f.broken-1,w.tick-w.value("strike"))
  }
}
