// The same rules drive the native HUD, captures and the recorded inspector.
function guidance(car:Body,van:Body,distance:number,dir:Vec3,brake:boolean,ready:boolean,
                  hooked:boolean,length:number,tension:number,safe:number,ashore:boolean) {
  const approach=-car.position.z
  const speed=norm(car.velocity)
  if(hooked) {
    if(tension>16700) return 15
    if(safe>0) return 18
    if(ashore && approach<200) return 14
    if(length<5.4 || !brake && approach<206 && -van.position.z<216) return 13
    return 12
  }
  if(approach<14) return 1
  if(approach<52) return 2
  if(approach<89) return 3
  if(approach<152) return 4
  if(ready) return 11
  if(distance<=3 || approach>222) return 8
  if(approach>214) return 20
  // Leave the driver about 0.4 seconds between seeing the warning and
  // pressing the brake. The last approach is at walking speed.
  const stopping=speed*speed/17+speed*.4+.5
  if(approach+stopping>=206 && speed>1.3) return brake ? 6 : 5
  if(distance>=22) return approach>196 ? 7 : 19
  const facing=nose(car)
  if(dot(facing,dir)<=.88) return dot(rightOf(facing),dir)<0 ? 9 : 10
  if(!brake) return 17
  return speed>=.65 ? 6 : 16
}

function dashboard(w:World,elapsed:number,end:number,car:Body,van:Body,distance:number,dir:Vec3,
                   brake:boolean,ready:boolean,hooked:boolean,length:number,tension:number,
                   safe:number,ashore:boolean,filing:boolean) {
  const p=w.player(1)
  const hidden=p.pressed("hud") ? 1-w.value("hud") : w.value("hud")
  const display=hidden ? 3 : end ? 2 : elapsed>0 ? 1 : 0
  const age=end ? Math.min(120,w.value("report_age")+1) : 0
  const fade=end===2 ? ramp(age,69,101) : ramp(age,8,37)
  w.set("report_age",age)
  w.set("report_fade",filing || w.outcome ? 1 : fade)
  const live=display===1
  const active=live && hooked
  const move=live ? guidance(car,van,distance,dir,brake,ready,hooked,length,tension,safe,ashore) : 0
  const speed=dot(nose(car),car.velocity)
  const remaining=Math.max(0,setup().limit-elapsed)
  const seconds=Math.ceil(remaining/60)
  const deci=Math.round(tension/100)
  const extent=Math.round(length*10)
  const operator=w.player(2)
  w.set("hud",hidden)
  w.set("display",display)
  w.set("prompt",move)
  w.set("kph",3.6*Math.abs(speed))
  w.set("reverse",speed<-.05 || p.held("back") ? 1 : 0)
  w.set("revs",(w.value("audio_rpm") || 724)/2500)
  w.set("range",norm(along(van.position,car.position,-1)))
  w.set("clock_min",Math.floor(seconds/60))
  w.set("clock_sec",seconds%60)
  w.set("clock_bar",remaining/setup().limit)
  w.set("winch",active ? 1 : 0)
  w.set("winch_whole",Math.floor(deci/10))
  w.set("winch_frac",deci%10)
  w.set("line_whole",Math.floor(extent/10))
  w.set("line_frac",extent%10)
  w.set("line_bar",tension/25960)
  w.set("operator",active && (operator.held("reel") || operator.held("pay")) ? 1 : 0)
  w.set("danger",active && tension>16700 ? 1 : 0)
  w.set("stable",active ? safe/90 : 0)
  w.set("verdict",hidden ? 0 : end)
  w.set("buttons",!hidden && end ? filing || w.outcome ? 2 : 1 : 0)
  w.set("points",remaining+1000)
}
