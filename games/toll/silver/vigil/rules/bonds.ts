// The gate seals return at half health. For this movement the tower, rather
// than the keeper, sends the floor waves. Stone still cuts a literal gap.
function resonator(index:number):P{return V(index?6.735:-6.735,1.246,.381)}
function timedTarget(s:S):P{
  return s.stage===2&&s.kind===4&&s.links&&s.ba>=44?resonator(s.goal):keeper(s)
}
function conducting(s:S):boolean{return s.stage===2&&s.kind===4&&s.links>0}
function beginChant(w:World,s:S){
  s.enraged=1;s.kind=4;s.ba=0;s.bwalk=0;s.beat=0;s.wt=0;s.lanes=0
  s.links=3;s.goal=s.x>0?1:0;s.oldfocus=s.focus;s.focus=1
  cue(w,"phase")
}
function cutBond(w:World,s:S){
  if(!conducting(s)||s.ba<48)return false
  for(let i=0;i<2;i++){
    const bit=1<<i
    if(!(bit&s.links))continue
    const p=resonator(i)
    if(hyp(p.x-s.x,p.z-s.z)>2.57||behindStone(player(s),p,-.08))continue
    w.effect("sparks",p);w.effect("sparks",p,V(.3,.4,.7));w.effect("dust",p)
    shake(s,.982);cue(w,"seal",p)
    s.freeze=5;s.links-=bit;s.bonds++;s.goal=1-i
    if(s.health<5){s.health++;s.restored=80}
    s.herald=65
    if(!s.links){
      s.kind=6;s.ba=0;s.wt=0;s.lanes=0;s.focus=s.oldfocus
      s.guard=0;s.counter=142
      cue(w,"breathe")
    }
    return true
  }
  return false
}
function chant(w:World,s:S){
  const to=heading(s.x-s.bx,s.z-s.bz)
  s.bdir=arc(s.bdir,to,.089)
  const d=hyp(s.bx,s.bz+3.173)
  const sunset=s.lightleft<=0
  const interval=sunset?158:201
  const beat=(s.ba-113)%interval
  if(s.ba===44){w.effect("sparks",up(keeper(s),1.4));shake(s,1.25);cue(w,"toll")}
  if(beat===0){
    cue(w,"warning")
    s.windflash=65
  }
  if(beat===61){
    s.volley=0
    release(w,s,V(clamp(s.x,-5.61,5.61),.02,-8.957),PI)
  }
  if(d>.137&&s.ba<118){
    const dx=-s.bx/d,dz=(-3.173-s.bz)/d
    return V(dx*.096,0,dz*.096)
  }
  return V()
}
function placeBonds(w:World,s:S){
  const active=conducting(s)
  for(let i=0;i<2;i++){
    const show=active&&((s.links&(1<<i))!==0)&&s.ba>14
    w.set("chain"+i,show&&s.ba>34?1:0)
    if(show){
      const p=resonator(i)
      const pos=up(p,(ease(14,48,s.ba)-1)*2.22)
      const a=heading(p.x-s.x,p.z-s.z)
      setPose(w,410+i,up(pos,-p.y))
      setPose(w,412+i,up(pos,.085*Math.sin(w.tick*.066)),facing(a,0,w.tick*.021+i*PI*.5))
      if(s.ba===40)w.effect("dust",V(p.x,.011,p.z))
    }else{
      park(w,410+i);park(w,412+i)
    }
  }
}
