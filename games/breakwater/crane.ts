function clamp(n:number,v:number) { return Math.min(v,Math.max(-v,n)) }
rule("shift",w=>{
  const c=rig(), p=w.player(1)
  const t=w.value("elapsed"), end=w.value("end")
  if(p.pressed("retry") && t && !w.outcome) {
    w.set("reset",1)
    return
  }
  const carriage=w.body(2)!, ball=w.body(3)!, relay=w.body(4)!
  const a=carriage.position, b=ball.position, v=ball.velocity
  const speed=Math.hypot(v.x,v.y,v.z)
  const active=!end && (t>0 || p.pressed("start"))
  // Estimate the height reached if the load trades its speed for height.
  // Further work by the trolley and the moving cable can still raise it.
  const energyHeight=b.y+speed*speed/(2*c.gravity)
  // After a fast swing, keep the energy check active until the shift resets.
  const highSwing=energyHeight>7.5 && Math.max(speed,w.value("peak"))>7.8
  const brake=p.held("brake") || !active || speed>9.8 || b.y>7.1 || highSwing
  const drive=(plus:string, minus:string,key:string,at:number,bound:number)=>{
    const dir=active ? Number(p.held(plus))-Number(p.held(minus)) : 0
    const old=w.value(key)
    const vel=old+clamp((brake ? 0 : dir*(key==="vx" ? 6.2 : 2.45))-old,brake ? .62 : dir ? .23 : .12)
    const next=clamp(at+vel/60,bound)
    w.set(key,(next-at)*60)
    return next
  }
  const x=drive("right","left","vx",a.x,9), z=drive("front","back","vz",a.z,3.8)
  carriage.stop()
  carriage.push((x-a.x)*60, .095+18*(c.height-a.y), (z-a.z)*60)
  const length=Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z)
  let snags=0
  for(let id=40;id<43;id++)
    snags+=w.body(id)!.touching.filter(k=>k>=100 && k<200).length
  w.set("snags",snags)
  w.body(8)!.place(0,12.1,z)
  w.set("altitude",b.y)
  w.set("drift",Math.abs(a.y-c.height))
  let down=0, contacts=0, rubble:Vec3|undefined
  for(let i=100;i<100+c.width*c.rows*c.depth;i++) {
    const block=w.body(i)!
    if(i>=100+3*c.width*c.depth && block.position.y<2.7) down++
    contacts+=block.touching.length
    if(!rubble && block.touching.includes(1) && Math.hypot(block.velocity.x,block.velocity.z)>.9)
      rubble=block.position
  }
  const danger=Math.hypot(relay.position.x-c.guard,relay.position.z-c.guard_z)
  const impact=ball.touching.some(id=>id>=100 && id<200)
  const hit=impact && !w.value("last") && speed>1.3
  w.set("last",Number(impact))
  w.set("speed",speed)
  w.set("peak",Math.max(w.value("peak"),speed))
  w.set("load",contacts)
  w.set("stretch",Math.max(0,length-c.length))
  if(!w.tick) w.ambience("squall",.86)
  if(active && (p.pressed("left") || p.pressed("right") || p.pressed("front") || p.pressed("back"))) w.soundAt("motor",a)
  if(active && p.pressed("brake")) w.sound("brake")
  if(rubble && w.tick-w.value("grit")>8) {
    w.set("grit",w.tick)
    w.effect("dust",rubble)
    w.soundAt("grit",rubble,.74)
  }
  const shake=hit ? Math.min(1,speed*.18) : .89*w.value("shake")
  w.set("shake",shake)
  if(hit) {
    if(w.tick-w.value("rumble")>21) {
      w.soundAt("crash",b)
      w.set("rumble",w.tick)
    }
    w.effect("sparks",{x:b.x+.52,y:b.y+.32,z:b.z+.94})
    w.effect("dust",b)
    w.effect("dust",{x:b.x,y:b.y+.4,z:b.z+.7})
    w.set("hits",w.value("hits")+1)
    w.set("impact",t)
  }
  const side=p.pressed("angle") ? 1-w.value("side") : w.value("side")
  if(side!==w.value("side")) w.set("side",side)
  const yaw=side*.65
  const C=Math.cos(yaw), S=Math.sin(yaw)
  const pitch=side ? .18 : .05
  const d=side ? 15.6 : 20
  const eye={x:.22*(b.x+2)+.08*shake*Math.sin(w.tick*2)-S*d,
             y:(side ? 6.85 : 5.95)+.13*shake*Math.sin(w.tick*1.7),z:C*d+.24*b.z}
  w.view(90)!.look(eye,{x:eye.x+S,y:eye.y-pitch,z:eye.z-C})
  if(side!==w.value("side")) {
    w.body(6)!.place(42*S,13.2,-42*C)
    w.body(6)!.turn(0,-Math.sin(yaw*.5),0,Math.cos(yaw*.5))
  }
  if(active) {
    w.set("elapsed",t+1)
    w.set("danger",danger)
    w.set("cleared",down)
    const settle=down>=c.goal ? w.value("settle")+1 : 0
    w.set("settle",settle)
    const result=danger>.42 ? 2 : settle>=150 ? 1 : t+1>=c.limit ? 3 : 0
    if(result) {
      w.set("end",result)
      w.sound(result===1 ? "safe" : "warning")
      if(result===2) w.effect("sparks",relay.position)
    }
  }
  instruments(w,eye,yaw,pitch)
  if(end && !w.outcome && p.pressed("start"))
    w.report(end===1 ? "won":"lost",end===1 ? 100*w.value("cleared")+c.limit-t : 0)
})

function instruments(w:World,eye:Vec3,yaw:number,pitch:number) {
  const t=w.value("elapsed"), result=w.value("end"), c=rig()
  function show(id:number,x:number,y:number,visible=true) {
    const b=w.body(id)!
    if(!visible) {
      if(b.position.y>-10) b.place(0,-15,0)
      return
    }
    const d=id>=312 ? 1.98 : 2
    const k=2*d*.363970234/720
    const h=(360-y)*k
    const u=(x-640)*k
    const scale=1/Math.hypot(1,pitch)
    const forward=scale*(d+pitch*h)
    b.place(eye.x+Math.cos(yaw)*u+Math.sin(yaw)*forward,eye.y+scale*(h-d*pitch),
            eye.z+Math.sin(yaw)*u-Math.cos(yaw)*forward)
    const half=-.5*Math.atan(pitch)
    const sy=Math.sin(-.5*yaw),cy=Math.cos(-.5*yaw)
    b.turn(cy*Math.sin(half),sy*Math.cos(half),-sy*Math.sin(half),cy*Math.cos(half))
  }
  show(302,640,675)
  show(300,325,139,!t)
  show(301,325,266,!t)
  if(!t) return
  show(308,172,67)
  show(309,1139,67)
  show(313,1050+178*(1-t/c.limit),78)
  show(310,1142,130)
  show(311,640,90,!!w.value("settle") && !result)
  for(let i=0;i<c.goal;i++)
    show(320+i,58+i*17,78,w.value("cleared")>i)
  if(result) {
    show(302+result,640,171)
    show(306,640,238,!w.outcome)
    show(307,640,238,!!w.outcome)
  }
}
