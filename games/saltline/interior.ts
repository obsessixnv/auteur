// V takes the driver's seat. C still selects the offset chase camera.
function chooseCamera(w:World,active:boolean) {
  const p=w.player(1), old=w.value("view")
  if(p.pressed("camera")) return old===1 ? 0 : 1
  if(active && p.pressed("cab")) return old===2 ? 0 : 2
  return !active && old===2 ? 0 : old
}

function driverEye(w:World,car:Body) {
  // Rules read pre-step poses. Follow the point velocity of the driver's head
  // so it stays in the cab even as the truck travels 27 cm in one picture.
  const head=rotate(car.rotation,{x:-.43,y:.926,z:-.104})
  const spin=car.angularVelocity
  const drift=add(car.velocity,cross(spin,head))
  const eye=along(add(car.position,head),drift,1/60)
  const front=nose(car)
  const next=along(front,cross(spin,front),1/60)
  // Keep the horizon level and soften the pitch over the broken deck.
  const upright=rotate(car.rotation,{x:0,y:1,z:0})
  const up=along(upright,cross(spin,upright),1/60)
  const sight=along(along(next,up,-.168),{x:0,y:1,z:0},-bound(next.y*.2,.016))
  w.view(90)!.look(eye,add(eye,sight))
}
