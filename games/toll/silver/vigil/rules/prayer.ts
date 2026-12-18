// The little bronze has no collision with waves. The knot can be cut once
// in each duel. Its fall, the enemy's interruption and the floor wave are
// independent clocks.
function votivePoint():P{return V(-2.4,1.091,5.52)}
function knot():P{return up(votivePoint(),.576)}
function nearBell(s:S):number{
  const c=votivePoint()
  return hyp(c.x-s.x,c.z-s.z)
}
function inReach(s:S):boolean{
  return s.stage===2&&!s.votive&&nearBell(s)<=2.343&&!behindStone(player(s),votivePoint(),.023)
}
function appeals(s:S):boolean{
  return s.stage===2&&s.kind===2&&s.ba<80
}
function hangAgain(s:S){
  s.votive=0;s.answer=0;s.singlecut=0;s.severangle=0;s.chargefall=0
}
function cutPrayer(w:World,s:S):boolean{
  if(!s.singlecut||!inReach(s)||nearBell(s)>1.979)return false
  const p=knot()
  const a=heading(p.x-s.x,p.z-s.z)
  if(Math.abs(angles(s.dir,a))>.88)return false
  const open=appeals(s)
  s.answer=open?1:s.wt||s.kind===2&&s.ba>=80?2:3
  s.votive=1;s.dropcount++;s.severangle=a
  cue(w,open?"absolve":"unheard",p)
  w.effect("sparks",p,side(a,-s.combo))
  // On the contact frame the sword resolves first. If release() has
  // already run, this path never mutates the keeper or a wave in flight.
  if(open){
    s.silenced++
    s.chargefall=s.ba
    s.kind=7;s.ba=0;s.beat++
    s.flashcue=0;s.blocked=0
    const chest=from(keeper(s),s.bdir,0,1.97,.41)
    w.effect("sparks",chest,V(0,1,0))
    w.effect("dust",keeper(s))
    shake(s,.717)
  }
  return true
}
function smallBell(s:S):P{
  const n=s.votive
  if(!n)return up(votivePoint(),.023*Math.sin(s.age*.071))
  // Analytic flight under gravity. Model lip is 36 cm below its origin.
  const t=n-1
  const h=t<=23?.733*(1-(t/23)**2):t<30?.079*(1-((t-26.5)/3.5)**2):t<34?.018*(1-((t-32)/2)**2):0
  const launch=(1-(1-clamp(t/37))**2)*.314
  return from(V(-2.4,.363+h,5.52),s.severangle,0,0,launch)
}
function advancePrayer(w:World,s:S){
  if(!s.saved||!s.votive||s.votive>=150)return
  s.votive++
  if(s.votive===24){
    const p=up(smallBell(s),-.36)
    w.effect("dust",p)
    w.effect("sparks",p,front(s.severangle))
    cue(w,"bronze",p)
  }
}
function prayer(w:World,s:S){
  // The hanging is visible from within the tower court.
  if(!s.saved)return
  const n=s.votive,t=s.age
  const c=votivePoint()
  const pos=smallBell(s)
  const open=appeals(s)&&!n
  const roll=!n?.057*Math.sin(t*.048):(.29*Math.sin(n*.152)+.081)*Math.max(0,1-ease(11,51,n))
  const spin=!n?.046*Math.sin(t*.061):1.164*ease(0,41,n)
  const rot=facing(spin,0,roll)
  s.prayeron=1;s.litline=Number(open)
  setPose(w,701,V(c.x,3.47,c.z))
  setPose(w,702,pos,rot)
  setPose(w,703,V(c.x,2.52,c.z))
  const recoil=ease(0,18,n)
  const tug=ease(0,4,n)*(1-ease(21,101,n))
  const cutEnd=from(knot(),s.severangle,.19*Math.cos(.203*n)*tug,.462*recoil+.068*tug*Math.sin(.182*n),.087*Math.sin(.175*n)*tug)
  setPose(w,704,n?cutEnd:sum(pos,rotate(rot,V(0,.485,0))))
  s.prayerglow=open?(.529+.396*Math.sin(.108*s.ba)**2):0
  if(open){
    const yaw=heading(c.x-s.x,c.z-s.z)
    const poise=s.singlecut?ease(4,13,s.attack):0
    setPose(w,706,up(c,.011+.532*poise),facing(yaw,0,t*.016))
    setPose(w,707,from(c,yaw,0,.263,-.617))
  }else if(n>0&&s.answer===1&&n<41){
    const start=up(c,.549),q=ease(0,24,n)
    const end=from(keeper(s),s.bdir,0,1.94,.436)
    const place=up(sum(scale(start,1-q),scale(end,q)),1.174*Math.sin(PI*q))
    s.prayerglow=1-ease(22,41,n)
    setPose(w,706,place,facing(s.bdir,0,n*.237))
    setPose(w,707,up(place,.151))
  }else{
    park(w,706);park(w,707)
  }
  for(let i=0;i<9;i++){
    const u=n-17-i%4*2
    if(s.answer!==1||u<=0||u>=39){
      if(n===0||n<=64)park(w,710+i)
      continue
    }
    const a=PI*2*i/9
    const burst=.46+.034*u
    const p=from(keeper(s),s.bdir,burst*Math.cos(a),1.964+burst*Math.sin(a)-.00246*u*u,.56+.013*u)
    setPose(w,710+i,p,facing(a,.21*u,a-PI*.5+.068*u))
  }
}
