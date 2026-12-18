// Dawn takes a life. Night takes a prison.
// Each bird leaves the point of loss along a rising spiral. The velocity
// determines its pitch and direction. Their wing beats fall into five phases.
function flight(i:number,t:number,dawn:boolean):P{
  const side=i%3===0?-1:1
  const spread=i*2.39996323
  const turn=spread+side*(.015+.003*(i%3))*t
  const leave=ease(-9,dawn?115:132,t)
  const rise=ease(-7,234,t)
  const orbit=4.2+Math.sin(spread)*1.87+.119*i
  const r=leave*orbit
  const bob=.24*Math.sin(t*.06+i*.81)+.627*Math.sin(t*.027+spread)
  const y=dawn?1.27+.012*i:6.16
  const home=dawn?-5.56:-6.8
  const z=mix(home,-2.496,leave)
  const end=6.9+3.4*Math.cos(spread)+.071*i
  const arc=Math.sin(leave*PI)
  return V(Math.sin(turn)*r,mix(y,end,rise)+bob*leave+arc*(dawn?2.23:-1.3),z+Math.cos(turn)*r*.714)
}
function aftermath(w:World,s:S){
  const t=s.age
  if(s.stage===3&&t>=43&&t<111&&t%8===0){
    const p=up(keeper(s),.631+.39*Math.sin(t*.261))
    w.effect("sparks",p,V(.673*Math.sin(t),1,.856*Math.cos(t)))
  }
  if(s.stage!==5&&s.stage!==6)return
  const dawn=s.stage===5
  if(t===24&&!dawn)w.effect("sparks",V(0,1.819,-6.8),V(-1,.157,.128))
  if(t<93)return
  if(dawn){
    // Leave the sword and the red ribbon behind.
    const give=ease(85,159,t)
    if(t>132){
      for(let i=100;i<116;i++)if(i!==113)park(w,i)
      park(w,391);park(w,363);park(w,370);park(w,371)
      setPose(w,390,V(.313,1.204,-5.7),facing(-.29,.061*Math.sin(t*.063),.173*Math.sin(t*.046)))
      setPose(w,113,V(.314,1.337,-5.703),facing(.13,-1.58,.123))
      setPose(w,374,V(.392,.88,-5.41))
    }
    const a=1-give
    setPose(w,660,V(-1.36,2.61+6*a,-5.32))
    setPose(w,661,V(-4.083,5.63+5*a,-1.049))
    setPose(w,662,V(2.694,7.93+4*a,-6.15))
    if(t>115&&t<210&&t%5===0){
      const p=V(.248*Math.sin(t),1.136+.36*Math.cos(t*1.028),-5.67)
      w.effect("sparks",p,V(.328*Math.sin(t),1,.117))
    }
  }else if(t>=108){
    const open=ease(108,235,t)
    const hinge=qz((1-open)*s.bell)
    const crown=sum(V(0,11,-6.8),rotate(hinge,V(0,-1.19-open*1.872,0)))
    const speed=.0038*open
    park(w,315)
    if(t>=135){
      s.frayed=0
      park(w,317)
      park(w,320)
    }
    for(let i=0;i<12;i++){
      const swirl=qy(i*PI/6+speed*t)
      const tilt=qx(-open*(1.494+.195*(i%2)+.087*Math.sin(t*.018+i)))
      setPose(w,610+i,crown,mul(hinge,mul(swirl,tilt)))
    }
    const pulse=.115*Math.cos(t*.032)
    const heart=V(0,6.54-.68*open+pulse,-6.355)
    setPose(w,622,heart,facing(.112*Math.sin(t*.026),.27,t*.014))
    setPose(w,623,heart,facing(.47*Math.cos(t*.02),-.25,-t*.023))
    setPose(w,663,V(-.037,6.553,-5.235))
    setPose(w,664,V(3.073,3.126,-3.246))
    setPose(w,665,V(-3.76,3.527,-2.613))
    if(t%7===0&&t<258)w.effect("sparks",heart,V(Math.sin(t),-.673,Math.cos(t)))
  }
  if(t<123)return
  for(let i=0;i<5;i++)w.set("flap"+i,.183+.759*Math.sin(.254*t+1.378*i)+.121*Math.sin(.51*t+2.736*i))
  for(let i=0;i<26;i++){
    const u=t-123-4*i
    if(u<0)continue
    const p=flight(i,u,dawn)
    const v=diff(flight(i,u+1,dawn),p)
    const a=heading(v.x,v.z),b=Math.atan2(v.y,hyp(v.x,v.z))
    setPose(w,630+i,p,facing(a,b,.369*(i%3===0?-1:1)+.274*Math.cos(i+.024*t)))
  }
}
