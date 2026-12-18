// Logic test rig only. The native game always uses the authored cast.
interface CastActor {
  id:number
  kind:'diver'|'thrall'|'warden'|'pike'|'ora'|'smith'|'cantor'
  x:number
  y:number
  z:number
  yaw:number
  vx:number
  vz:number
  gait:number
  gaitScale?:number
  action:string
  t:number
  phase:number
  lean:number
  speed:number
  target?:Vec3
  ground?:(x:number,z:number)=>number
}
interface CastFrame { grip:Vec3,tip:Vec3,chain:Vec3,seated?:Vec3,head:Vec3,chest:Vec3,offhand:Vec3 }
function castStrideScale(kind:CastActor['kind'],speed:number,lateralSpeed:number=0) { return 1 }
function castSluiceAngle(t:number) { return .906*t }
function castPose(w:World,a:CastActor):CastFrame {
  const scale=({diver:1,thrall:.96,warden:1.12,pike:1.095,ora:1.465,smith:.96,cantor:1.095})[a.kind]
  w.body(a.id)!.place(a.x,a.y+.9*scale,a.z)
  const reach=({diver:1.92,thrall:1.8,warden:2.1,pike:3.1,ora:3.5,smith:1.92,cantor:2.7})[a.kind]
  const angle=a.yaw+(a.t-(a.action==="heavy"||a.action==="strike"?.6:.47))*9
  const p=(x:number,y:number,d:number,rotation:number=a.yaw)=>({
    x:a.x+Math.sin(rotation)*d+Math.cos(rotation)*x,
    y:a.y+y*scale,
    z:a.z-Math.cos(rotation)*d+Math.sin(rotation)*x
  })
  return {grip:p(.3,1,.6,angle),tip:p(0,1.08,reach,angle),chain:p(-.3,1.25,.42),
          head:p(0,1.64,0),chest:p(0,1.22,0),offhand:p(-.35,1.17,.54)}
}
