function ramp(n:number,lo:number,hi:number) {
  const x=Math.max(0,Math.min(1,(n-lo)/(hi-lo)))
  return x*x*(3-2*x)
}

function mix(a:Vec3,b:Vec3,t:number):Vec3 {
  return add(scale(a,1-t),scale(b,t))
}

function levelAxis(v:Vec3):Vec3 {
  const length=Math.sqrt(v.x*v.x+v.z*v.z)
  return length>.001 ? {x:v.x/length,y:0,z:v.z/length} : {x:0,y:0,z:-1}
}

function rightOf(n:Vec3):Vec3 { return {x:-n.z,y:0,z:n.x} }

function shot(w:World,car:Body,van:Body,playing:boolean,active:boolean,brake:boolean,hooked:boolean) {
  const up={x:0,y:1,z:0}, view=w.view(90)!
  const facing=nose(car), at=car.position, forward=levelAxis(facing)
  const speed=norm(car.velocity)
  if(!playing) {
    // Begin with a view of the actual vehicle. Throttle cuts straight to play.
    const blend=ramp(w.tick,35,338)
    const angle=2.53*(1-blend)
    const radius=6.15+1.35*blend
    const base=along(at,up,1.12+1.47*blend)
    const eye=along(along(base,forward,-radius*Math.cos(angle)),rightOf(forward),radius*Math.sin(angle))
    // Keep the front of the cab clear of the call sheet.
    const sight=levelAxis(along(at,eye,-1))
    const aim=along(along(at,forward,4.6*blend),up,.24)
    view.look(eye,along(aim,rightOf(sight),-1.11))
    return
  }
  const override=chooseCamera(w,active)
  w.set("view",override)
  const prev={x:w.value("camx"),y:0,z:w.value("camz")}
  const axis=norm(prev)<.5 ? forward : levelAxis(mix(prev,forward,.125))
  w.set("camx",axis.x)
  w.set("camz",axis.z)
  const a=eyelet(car).point, b=eyelet(van).point
  const gap=along(b,a,-1), span=norm(gap)
  // Both rescue views need to show the ambulance. Lift the chase camera
  // over the roof so the driver can see the cable while reversing.
  const inside=span<27 && brake && speed<4.2
  const frame=hooked || inside || (!active && span<28)
  const old=w.value("focus")
  const focus=old+bound((frame ? 1 : 0)-old,1/41)
  w.set("focus",focus)
  // Keep the outside camera tracking while the driver looks through the glass.
  if(override===2) {
    driverEye(w,car)
    return
  }
  const action=ramp(focus,0,1)
  const airborne=ramp(-at.z,44,74)*(1-ramp(-at.z,88,107))
  const shift=override>0 ? ramp(span,27,34) : 0
  const back=7.5+.058*speed-1.6*shift
  const lift=2.59+.032*speed+airborne*1.25-1.11*shift
  const side=rightOf(axis)
  let eye=along(along(along(at,axis,-back),up,lift),side,1.67*shift)
  let aim=along(along(at,axis,4.6),up,.24+bound(facing.y*3,.45)-airborne*.66)
  if(action>0) {
    const mid=mix(a,b,override===1 ? .33 : .47)
    const look=levelAxis(gap)
    const extent=10.6+span*.85
    const rig=override===1
      ? along(along(along(mid,rightOf(look),.41*extent),look,-.91*extent),up,.88*extent)
      : along(along(along(mid,rightOf(look),-.824*extent),look,-.46*extent),up,.348*extent)
    eye=mix(eye,rig,action)
    aim=mix(aim,along(mid,up,.21),action)
  }
  if(!active && !hooked) {
    eye=along(along(at,axis,-8),up,3.8)
    aim=along(at,up,.5)
  }
  const ended=w.value("end")
  if(ended) {
    const blend=ramp(w.value("report_age"),0,57)
    if(ended===2){
      // When a vehicle rolls, its nose can point straight down. Move
      // above the water, keep the horizon level and let the wreck settle.
      const bank=at.x>0 ? 1 : -1
      const mount={x:at.x+bank*4.4,y:Math.max(setup().sea,at.y)+5.5,z:at.z+6.6}
      eye=mix(eye,mount,blend)
      aim=mix(aim,{x:at.x,y:Math.max(setup().sea,at.y),z:at.z},blend)
    }
    const bearing=levelAxis(along(aim,eye,-1))
    aim=along(aim,rightOf(bearing),-norm(along(aim,eye,-1))*.153*blend)
  }
  // Body-to-camera visibility uses the same solid geometry as the tyres.
  const pivot=along(at,up,.61)
  const wall=w.raycast(pivot,eye,[car.id,van.id])
  if(wall && wall.distance>.45) eye=along(wall.point,unit(along(pivot,eye,-1)),.38)
  eye={...eye,y:Math.max(1.13,eye.y)}
  if(norm(along(eye,aim,-1))<.2) eye=along(eye,axis,-1)
  view.look(eye,aim)
}
