// The crown remembers the count of blows still owed. Its rays fall away
// in pairs of health points. The small, faster flash always marks commitment.
function vows(w:World,s:S){
  const active=s.stage===2
  s.flare=active?clamp(s.flashcue/9):0
  if(s.flare){
    const c=from(keeper(s),s.bdir,0,1.946,.496)
    setPose(w,693,c,facing(s.bdir,0,-s.flashcue*.058))
  }else park(w,693)
  const loose=s.stage===3
  if(!s.enraged||(!active&&!loose)){
    if(s.stage===4||s.stage===7||s.stage===2&&s.age<2){
      for(let i=680;i<=692;i++)park(w,i)
      park(w,694)
    }
    return
  }
  const pos=from(keeper(s),s.bdir,0,2.652,-.491)
  const r=s.kind===4?1.13+.34*Math.sin(PI*ease(0,59,s.ba)):1.049+.176*s.guard
  const spread=loose?ease(2,88,s.age):0
  const sink=loose?8.2*ramp(18,115,s.age)**2:0
  const birth=s.kind===4?ease(0,26,s.ba):1
  const base=up(pos,2.711*(birth-1)-sink)
  const axis=facing(s.bdir,.12*Math.sin(w.tick*.051),w.tick*.0081)
  setPose(w,680,base,axis)
  setPose(w,694,up(base,.512))
  for(let i=0;i<12;i++){
    const q=mul(axis,qz(PI*i/6))
    const offset=r+.029*Math.cos(i*.9+w.tick*.087)+spread*(.79+.41*Math.cos(i*1.498))
    const aim=sum(base,rotate(q,V(0,offset,0)))
    if(s.life>=((i*7)%12)*2-1||loose&&i===0){
      setPose(w,681+i,aim,mul(q,qx(-.127+.238*Math.sin(i+.015*w.tick)+spread*(i%2?.87:-.87))))
    }else park(w,681+i)
  }
}

// The first two spirits point the way to the bell. In the choir, each
// broken tether carries a captive home to the player's heart.
function heralds(w:World,s:S){
  if(s.stage===5||s.stage===6)return
  const road=s.stage===0&&s.seals>0
  const freed=s.stage===2&&s.enraged&&s.links!==3
  if(!road&&!freed&&s.stage!==7){
    park(w,630);park(w,631)
    return
  }
  const t=road?122-s.herald:freed?65-s.herald:s.age
  const count=road?s.seals:1
  for(let i=0;i<2;i++){
    if(i>=count||t<0||(road&&t>=122)||(freed&&t>=65)||s.stage===7&&t>=128){
      park(w,630+i)
      continue
    }
    const sign=i===0?1:-1
    const path=(u:number):P=>{
      if(road){
        const p=seal(s.seals-1)
        const q=ramp(0,122,u)
        return sum(p,V(.716*sign*Math.sin(q*7.51)+q*(sign-p.x),q*(3.28+2*i)+.57*Math.sin(q*5.2),-q*12.361))
      }
      if(freed){
        const p=resonator(1-s.goal)
        const q=ease(-3,67,u)
        return V(mix(p.x,s.x,q)+.448*Math.sin(q*6.28),1.2+1.231*Math.sin(PI*q),mix(p.z,s.z,q)-.554*Math.sin(q*PI))
      }
      return up(player(s),.652+.054*u)
    }
    w.set("flap"+i,.13+.84*Math.sin(.253*w.tick+i))
    const p=path(t),v=diff(path(t+1),p)
    setPose(w,630+i,p,facing(heading(v.x,v.z),Math.atan2(v.y,hyp(v.x,v.z)),.283*Math.sin(t*.036)))
  }
}
