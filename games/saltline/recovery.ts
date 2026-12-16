// The cable can rest against the lip of the ramp. The deck is flat
// above that point and has a constant grade below it. Check the bend
// itself as well as each sample along the suspended section.
function drop(a:Vec3,b:Vec3,distance:number,length:number) {
  const c=setup()
  let sag=Math.min(.48,.02+Math.sqrt(.375*Math.max(0,length*length-distance*distance)))
  const limit=(t:number)=>{
    if(t<=0 || t>=1) return
    const p=mix(a,b,t)
    if(Math.abs(p.x)>8) return
    const floor=c.deck-Math.max(0,-p.z-c.slip)*c.grade
    sag=Math.min(sag,(p.y-floor-.095)/(4*t*(1-t)))
  }
  if(Math.abs(a.z-b.z)>.001) limit((a.z+c.slip)/(a.z-b.z))
  for(let i=1;i<20;i++) limit(i/20)
  return Math.max(0,sag)
}

rule("recovery",w=>{
  const c=setup(), p=w.player(1), mate=w.player(2)
  const t=w.value("elapsed"), result=w.value("end")
  if(p.pressed("reset") && t>0 && !w.outcome) {
    w.set("retry",1)
    return
  }
  const car=w.body(2)!, van=w.body(3)!
  const active=!result && (t>0 || p.held("start") || p.held("gas"))
  const brake=!active || p.held("brake")
  const wheel=bound(Number(p.held("right"))-Number(p.held("left"))+p.value("steer")/1000,1)
  const gas=Number(p.held("gas"))-Number(p.held("back"))
  const reel=p.held("reel") || mate.held("reel")
  const pay=p.held("pay") || mate.held("pay")
  const a=eyelet(car), b=eyelet(van), span=along(b.point,a.point,-1)
  const distance=norm(span), dir=unit(span)
  const attached=w.value("hooked")>0
  const clear=distance>3 && distance<22 && dot(nose(car),dir)>.88 &&
              !w.raycast(a.point,b.point,[car.id,van.id])
  const ready=active && !attached && clear && brake && norm(car.velocity)<.65
  const hooked=attached || (ready && reel)
  let length=attached ? w.value("length") : distance
  let tension=0
  if(hooked) {
    const stall=Math.max(0,1-w.value("tension")/17000)
    const wind=active ? pay ? 2.8 : reel ? -2.05*stall : 0 : 0
    length=Math.max(3.25,Math.min(24,length+wind/60))
    const rate=dot(along(b.velocity,a.velocity,-1),dir)
    if(distance>length)
      tension=Math.max(0,Math.min(31000,16500*(distance-length)+5200*rate))
  }
  const strain=tension>21000 ? w.value("strain")+1 : Math.max(0,w.value("strain")-1)
  const failed=strain>=7 || (hooked && distance>length+2.3)
  const force=scale(dir,failed ? 0 : tension)
  if(active) breakers(w,car.position)
  const truck=wheels(w,car,active ? gas : 0,active ? wheel : 0,brake,force,a.arm)
  const ashore=-van.position.z<c.safe && van.position.y>3
  const crewBrake=!hooked || failed || !active || (brake && ashore)
  const patient=wheels(w,van,0,0,crewBrake,scale(force,-1),b.arm)
  w.set("length",length)
  w.set("slack",hooked && !failed ? drop(a.point,b.point,distance,length) : 0)
  w.set("tension",tension)
  w.set("strain",strain)
  w.set("load",Math.max(w.value("load"),tension))
  w.set("hooked",hooked && !failed ? 1 : 0)
  w.set("ready",ready ? 1 : 0)
  let end=result, safe=w.value("rescued")
  if(active) {
    const dry=hooked && ashore &&
          patient.grip===4 && patient.up.y>.91 && norm(van.velocity)<.7 &&
          brake && norm(car.velocity)<.7
    safe=dry ? safe+1 : 0
    w.set("rescued",safe)
    w.set("elapsed",t+1)
    const crash=car.position.y<.35 || truck.up.y<.27 || patient.up.y<.27
    end=crash ? 2 : failed ? 3 : safe>=90 ? 1 : t>=c.limit-1 ? 4 : 0
    if(end) w.set("end",end)
  }
  const filing=Boolean(result && !w.outcome && p.pressed("start"))
  if(filing)
    w.report(result===1 ? "won":"lost",result===1 ? c.limit-t+1000 : 0)
  dashboard(w,t+Number(active),end,car,van,distance,dir,brake,ready,hooked&&!failed,
            length,tension,safe,ashore,filing)
  shot(w,car,van,t>0 || active,active,brake,hooked && !failed)
})
