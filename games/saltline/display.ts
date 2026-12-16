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
  // Use the distance between the tow points. Braking immediately must
  // reach the hook, while a later stop still needs room above the ramp.
  const closing=Math.max(0,dot(car.velocity,dir))
  const stopping=closing*closing/(2*setup().grip*9.81)
  if(brake && speed>=.65 && approach>183) return 6
  if(!brake && distance-stopping<=21.2 && closing>1.3) return 5
  if(distance>=22) return approach>196 ? 7 : 19
  const facing=nose(car)
  if(dot(facing,dir)<=.88) return dot(rightOf(facing),dir)<0 ? 9 : 10
  if(!brake) return 17
  return speed>=.65 ? 6 : approach<205 ? 7 : 16
}

function dashboard(w:World,elapsed:number,end:number,car:Body,van:Body,distance:number,dir:Vec3,
                   brake:boolean,ready:boolean,hooked:boolean,length:number,tension:number,
                   safe:number,ashore:boolean,filing:boolean) {
  const p=w.player(1)
  const hidden=p.pressed("hud") ? 1-w.value("hud") : w.value("hud")
  const display=end ? 2 : hidden ? 3 : elapsed>0 ? 1 : 0
  const age=end ? Math.min(120,w.value("report_age")+1) : 0
  const fade=end===2 ? ramp(age,69,101) : ramp(age,8,37)
  w.set("report_age",age)
  w.set("report_fade",filing || w.outcome ? 1 : fade)
  const live=display===1
  const active=live && hooked
  const speed=dot(nose(car),car.velocity)
  // The gauge can still read zero when reversing into a loose line. Signal
  // that risk on the pedal press and keep it visible through the coast.
  const prior=w.value("loose")!==0, free=length-distance
  const loose=hooked && !end && !brake && (p.held("back") || speed<-.45) &&
              free>(prior ? 0 : .65)
  w.set("loose",Number(loose))
  const quiet=w.value("audio_warn")
  if(loose && !prior && !quiet) {
    w.sound("loose")
    w.set("audio_warn",45)
  } else if(quiet) w.set("audio_warn",quiet-1)
  const move=!live ? 0 : loose ? 24 :
      guidance(car,van,distance,dir,brake,ready,hooked,length,tension,safe,ashore)
  const remaining=Math.max(0,setup().limit-elapsed)
  const seconds=Math.ceil(remaining/60)
  const deci=Math.round(tension/100)
  const extent=Math.round(length*10)
  const operator=w.player(2)
  const crew=active && (operator.held("reel") || operator.held("pay"))
  w.set("hud",hidden)
  w.set("display",display)
  w.set("prompt",!crew ? move : move===12 ? 21 : move===13 ? 22 : move===15 ? 23 : move)
  w.set("kph",3.6*Math.abs(speed))
  w.set("reverse",speed<-.05 || p.held("back") ? 1 : 0)
  w.set("revs",(w.value("audio_rpm") || 724)/2500)
  w.set("range",distance)
  w.set("clock_min",Math.floor(seconds/60))
  w.set("clock_sec",seconds%60)
  w.set("clock_bar",remaining/setup().limit)
  w.set("winch",active ? 1 : 0)
  w.set("winch_whole",Math.floor(deci/10))
  w.set("winch_frac",deci%10)
  w.set("line_whole",Math.floor(extent/10))
  w.set("line_frac",extent%10)
  w.set("line_bar",tension/25960)
  w.set("operator",crew ? 1 : 0)
  w.set("danger",active && tension>16700 ? 1 : 0)
  w.set("stable",active ? safe/90 : 0)
  w.set("verdict",end)
  w.set("buttons",end ? filing || w.outcome ? 2 : 1 : 0)
  w.set("points",remaining+1000)
}
