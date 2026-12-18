// Loose spray is visual. The moving ridge and the glowing well follow the
// very same radius and lifetime as the attack that can wound the diver.
function driftBand(w:World,name:string,n:number,p:Vec3,r:number,clock:number,foam:boolean){
  for(let i=0;i<n;i++){
    const a=2*pi*i/n
    const h=foam?.038*Math.cos(clock*.375+11*a):.013*Math.sin(5*a+clock*.136)
    hoistPoint(w,name,i,offset(p,a,0,h,r))
  }
}
function driftTower(g:Deck){
  const {world:w,d}=g,f=g.enemy[0]
  const wave=surgeReach(d,f)
  const crest=wave>0&&!d.film&&!d.win&&d.hp>0
  hoistVisible(w,"surf",crest)
  const h=Math.max(f.y,d.waterline)+.046
  if(crest)driftBand(w,"surf",44,pt(f.x,h,f.z),wave,d.clock,true)
  const well=f.mode===CHANT&&f.age>=11&&f.age<=blows[5].impact+8&&!d.film&&d.hp>0
  hoistVisible(w,"well",well)
  if(well)driftBand(w,"well",38,pt(f.tx,h,f.tz),wellRadius,d.clock,false)
}
function driftShot(g:Deck,i:number){
  const {world:w,d}=g,f=g.enemy[i]
  const name="ball"+i+"_"
  const since=f.age-blows[2].impact
  const showing=f.mode===ATTACK&&f.stroke===2&&since>=-12&&since<=4&&!d.film&&d.hp>0
  hoistVisible(w,name,showing)
  if(!showing||since>0)return
  const muzzle=g.crew?.[i]?.tip||powderAim(f).muzzle
  const fired=g.cues.find(c=>c.name==="shot"&&c.from===i)
  const end=fired?fired.at:powderPath(g,f).end
  const at=towards(muzzle,end,since<0?bounded(.012+.02*(1-Math.abs(since)/12)):1)
  hoistPoint(w,name,0,muzzle)
  hoistPoint(w,name,1,at)
}
function driftEdge(g:Deck){
  const {world:w,d}=g
  const gap=d.age-d.impact
  const live=d.action>=CUT&&d.action<=CLEAVE&&gap>=-9&&gap<=8&&!!g.hero
  hoistVisible(w,"edge",live)
  if(!live||!g.hero)return
  const tip=g.hero.tip
  const visible=w.value("edge_show")
  hoistPoint(w,"edge",0,tip)
  for(let i=1;i<=6;i++){
    const point=visible?hoistRead(w,"edge",i-1):tip
    hoistPoint(w,"edge",i,towards(point,tip,.02+.005*i))
  }
}
function driftBurst(g:Deck){
  const {world:w,d}=g
  let left=8
  function emit(type:"dust"|"sparks"|"spray",p:Vec3,v:Vec3){
    if(left<=0)return
    --left
    w.effect(type,p,v)
  }
  for(const cue of g.cues){
    const c=cue.name,p=cue.at,i=cue.from
    const f=i>=0?g.enemy[i]:undefined
    const back=pt(Math.sin(cue.angle),.261,Math.cos(cue.angle))
    if(c==="plate"||c==="skid"||c==="break"||c==="clasp"){
      const iron=c==="clasp"?(g.crew?.[i]?.ring||g.widow?.core||p):
        c==="break"&&d.film===6?cutStayMark(g):p
      emit("sparks",iron,back)
    }else if(c==="hurt"||c==="gash"){
      emit("spray",p,scale3(back,c==="hurt"?.37:.69))
      if(c==="gash"&&cue.amount>1.1)emit("sparks",p,back)
    }else if(c==="shot"){
      const nose=g.crew?.[i]?.tip||up(f!,1.3)
      emit("sparks",nose,scale3(back,-1))
      emit("dust",nose,pt(-back.x,.21,-back.z))
      emit("sparks",p,back)
    }else if(c==="shoot"){
      emit("spray",g.hero?.nozzle||p,scale3(back,-.55))
    }else if(c==="surface"||c==="surge"||c==="sea"||c==="plume"||c==="crash"){
      const n=c==="crash"?4:6
      for(let j=0;j<n;j++){
        const a=2*pi*j/n
        const rise=c==="plume"?1.73:c==="crash"?1.14:1.55
        const outward=c==="plume"?.44:1.05
        const point=offset(p,a,0,.07,c==="plume"?2.45:c==="crash"?.84:2.4)
        emit("spray",point,pt(-outward*Math.sin(a),rise,-outward*Math.cos(a)))
      }
    }else if(c==="mend"||c==="save"||c==="relic"){
      emit("sparks",p,pt(0,.92,0))
    }else if(c==="clean"){
      emit("spray",p,pt(.11,.447,.11))
    }else if(c==="land"||c==="evade"){
      emit("spray",up(p,.06),scale3(back,c==="land"?.43:.27))
    }else if(c==="boot"&&d.chapter===3&&d.z<=-36&&d.waterline>=d.y-.046){
      const step=Math.floor(d.distance/.89)
      const toe=offset(p,d.yaw,step%2?.17:-.17,.053,.16)
      emit("spray",toe,pt(.029,.24,.046))
    }
  }
  if(d.chapter!==3)return
  const f=g.enemy[0],y=Math.max(f.y,d.waterline)
  if(d.film===3||d.film===4){
    const rise=d.film===3?d.elapsed-72:d.elapsed-84
    if(rise>0&&rise<116&&rise%4===0){
      const a=rise*1.418
      emit("spray",offset(pt(f.x,y,f.z),a,0,.069,2.38+.011*rise),
           pt(-.369*Math.sin(a),1.46-.009*rise,-.369*Math.cos(a)))
    }
  }
  if(d.ready&&d.hp>0&&!d.film){
    if(f.mode===ATTACK&&f.stroke===6&&f.age>=20&&f.age<blows[6].impact&&f.age%3===0){
      emit("spray",offset(pt(f.x,y,f.z),f.yaw,f.age%2?1.06:-1.06,.037,.42),
           pt(.46*Math.sin(f.yaw),.634,.46*Math.cos(f.yaw)))
    }
    const wave=surgeReach(d,f)
    if(wave>0){
      const a=bearing(f,d)+Math.sin(f.age*2.39)*.58
      emit("spray",offset(pt(f.x,y,f.z),a,0,.026,wave),
           pt(-.29*Math.sin(a),.39,-.29*Math.cos(a)))
    }
    if(f.mode===CHANT&&f.age>7&&f.age<blows[5].impact&&f.age%5===0){
      const a=f.age*2.51
      emit("spray",offset(pt(f.tx,y,f.tz),a,0,.024,wellRadius-.1),
                    pt(.111,.32+.0057*f.age,.074))
    }
  }
}
function spindrift(g:Deck){
  driftEdge(g)
  if(g.d.chapter===3)driftTower(g)
  else for(let i=0;i<g.map.spawnlist.length;i++){
    if(g.map.spawnlist[i][0]===2)driftShot(g,i)
  }
  driftBurst(g)
}
