// The helmets begin coincident. Only 22 was struck. After separation 33
// remains at the old contact point and the blade turns across the light.
rule("receivers", w => {
  const t = motionSmooth(w.tick + 1, 16, 106)
  const blade = w.body(11)!, helmet = w.body(22)!
  blade.place(-.476 + .143*t, .47 - .072*t, .025*t)
  const q = motionCompose(motionAxis(motionVec(0,1), -.54 + 1.12*t),
                          motionAxis(motionVec(0,0,1), -.26 + .56*t))
  blade.turn(q.x, q.y, q.z, q.w)
  helmet.place(.39*t, 1 + .046*t, .022*t)
  const r = motionCompose(motionAxis(motionVec(0,1), Math.PI - .46*t),
                          motionAxis(motionVec(0,0,1), .36*t))
  helmet.turn(r.x, r.y, r.z, r.w)
  if (w.tick === 2) {
    w.stain(11, motionVec(-.005, .544, .014), motionVec(1.6,-7.2,-4.2))
    w.stain(22, motionVec(.03, .058, -.14), motionVec(-3.2,-1.7,7.1))
  }
  if (w.tick === 52) w.set("mark", 1)
})
