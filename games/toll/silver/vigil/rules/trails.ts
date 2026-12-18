function trails(w:World,s:S){
  const t=s.attack
  const charge=s.kind===2?s.ba:0
  const wind=s.kind===1?s.ba:0
  const active=s.stage===2
  s.guard=active?clamp(ease(1,21,wind)-ease(46,66,wind)+ease(1,18,charge)-ease(63,80,charge)+(s.kind===4?.65:0)+s.blocked*.043):0
  s.cold=(s.counter?1:0)+ease(1,7,t)-ease(17,29,t)+.44*Math.sin(PI*s.dodge/33)
  s.heat=active?clamp(ease(14,54,wind)-ease(69,91,wind)+ease(8,67,charge)-ease(80,113,charge)+(s.enraged?.12:0)):0
  const p=from(keeper(s),s.bdir,0,1.96,.464)
  setPose(w,392,p,facing(s.bdir,0,w.tick*.022))
  const swipe=s.stage===6&&s.age<60?s.age*.582:t
  const hand=ease(4,11,swipe)-ease(21,27,swipe)+.61*Math.sin(PI*s.dodge/33)
  const hammer=active?ease(49,58,wind)-ease(73,82,wind)+ease(58,70,charge)-ease(81,89,charge):0
  for(let j=0;j<2;j++){
    const weight=j?hammer:hand
    for(let i=0;i<7;i++){
      const n=500+j*10+i
      const old=w.body(i===0?113+j*100:n-1)!
      setPose(w,n,old.position,old.rotation)
      w.set("tail"+(j*7+i),w.tick<10?0:weight*(1-i/7)**1.56)
    }
  }
}
