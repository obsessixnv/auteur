// Y is up. The nose of each vehicle points along its own -Z.
function add(a:Vec3,b:Vec3):Vec3 { return {x:a.x+b.x,y:a.y+b.y,z:a.z+b.z} }
function scale(a:Vec3,t:number):Vec3 { return {x:a.x*t,y:a.y*t,z:a.z*t} }
function along(a:Vec3,b:Vec3,t:number):Vec3 { return add(a,scale(b,t)) }
function dot(a:Vec3,b:Vec3):number { return a.x*b.x+a.y*b.y+a.z*b.z }
function cross(a:Vec3,b:Vec3):Vec3 {
  return {x:a.y*b.z-a.z*b.y,y:a.z*b.x-a.x*b.z,z:a.x*b.y-a.y*b.x}
}
function norm(a:Vec3) { return Math.sqrt(dot(a,a)) }
function unit(a:Vec3):Vec3 { return scale(a,1/Math.max(1e-8,norm(a))) }
function rotate(q:Quat,v:Vec3):Vec3 {
  const turn=scale(cross(q,v),2)
  return add(along(v,turn,q.w),cross(q,turn))
}
function bound(x:number,limit:number) { return Math.min(limit,Math.max(-limit,x)) }
function project(v:Vec3,n:Vec3) { return along(v,n,-dot(v,n)) }
function nose(b:Body) { return rotate(b.rotation,{x:0,y:0,z:-1}) }

function eyelet(b:Body) {
  if(b.shape.kind!=="box") throw Error("the tow frame needs a box")
  const [x,y,z]=(b.id===2 ? setup().truck : setup().van).hitch
  const arm=rotate(b.rotation,{x,y,z})
  return {arm,point:add(b.position,arm),velocity:add(b.velocity,cross(b.angularVelocity,arm))}
}

// A stationary tyre can sustain a tangential deflection under the handbrake.
// Release the contact patch when it slips. All forces still use the grip limit.
function parking(w:World,b:Body,brake:boolean):Vec3 {
  const at=b.position, tag=b.id===2 ? "truck_" : "van_"
  const set=w.value(tag+"parked")>0
  const offset=set ? {x:w.value(tag+"x")-at.x,y:w.value(tag+"y")-at.y,z:w.value(tag+"z")-at.z}
                   : {x:0,y:0,z:0}
  if(!brake || norm(offset)>.15 || norm(b.velocity)>.18) {
    if(set) w.set(tag+"parked",0)
    return {x:0,y:0,z:0}
  }
  if(!set) {
    w.set(tag+"x",at.x)
    w.set(tag+"y",at.y)
    w.set(tag+"z",at.z)
    w.set(tag+"parked",1)
  }
  return scale(offset,72)
}

function wheels(w:World, b:Body, gas:number, wheel:number, brake:boolean, cable:Vec3, mount:Vec3) {
  const towing=b.id===2, c=towing ? setup().truck : setup().van
  const q=b.rotation, at=b.position, spin=b.angularVelocity
  const forward=nose(b)
  const up=rotate(q,{x:0,y:1,z:0})
  const right=rotate(q,{x:1,y:0,z:0})
  const speed=dot(forward,b.velocity)
  const wanted=wheel*(.54/(1+.012*speed*speed))
  const old=towing ? w.value("angle") : 0
  const turn=old+bound(wanted-old,.025)
  const travel=.235
  // Force and torque divided by chassis mass. The cable supplies equal
  // and opposite forces in newtons to the two different suspensions.
  const pull=scale(cable,1/c.mass)
  const hold=along(parking(w,b,brake),pull,-1)
  let force=pull, torque=cross(mount,pull), grip=0, wet=0
  if(b.shape.kind!=="box") throw Error("the sprung mass needs a box")
  const {x:width,y:height,z:length}=b.shape.size
  // Integrate the displaced hull in twelve cells. Each cell samples the
  // swell used by the water mesh, including when a vehicle rolls over.
  const ocean=setup()
  if(at.y<ocean.sea+3.45) {
    const lift=9.81*1025*width*height*length*c.displacement/c.mass
    const radius=.5*(Math.abs(right.y)*width/2+Math.abs(up.y)*height/2+Math.abs(forward.y)*length/3)
    for(const z of [-1,0,1]) for(const x of [-1,1]) for(const y of [-1,1]) {
      const lever=rotate(q,{x:x*width*.25,y:y*height*.25,z:z*length/3})
      const p=add(at,lever)
      if(p.y-radius>ocean.sea+.55) continue
      let level=ocean.sea
      for(const [a,b,h,phase] of ocean.waves)
        level+=h*Math.sin(2*Math.PI*(a*(p.x/96+.5)+b*((p.z-160)/96+.5))+phase)
      const immersed=Math.max(0,Math.min(1,.5+(level-p.y)/(2*radius)))/12
      if(!immersed) continue
      const v=add(b.velocity,cross(spin,lever))
      const drag=scale(v,-.92-.43*norm(v))
      const push=scale(add(drag,{x:0,y:lift,z:0}),immersed)
      force=add(force,push)
      torque=add(torque,cross(lever,push))
      wet+=immersed
    }
  }
  w.set(towing ? "truck_wet" : "van_wet",wet)
  for(const z of [-1,1]) for(const x of [-1,1]) {
    const lever=rotate(q,{x:x*c.track,y:-c.mount,z:z*c.axle})
    const a=add(at,lever)
    const h=w.raycast(a,along(a,up,-(c.rest+travel)),[b.id])
    const id=(towing ? 10 : 14)+(z<0 ? 0 : 2)+(x<0 ? 0 : 1)
    w.set("travel"+id,h ? bound(c.rest-h.distance,travel) : -travel)
    const rolling=dot(add(b.velocity,cross(spin,lever)),forward)
    w.set("roll"+id,(w.value("roll"+id)-rolling/(60*c.radius))%(2*Math.PI))
    if(!h || dot(h.normal,up)<.25) continue
    const n=h.normal, arm=along(h.point,at,-1)
    const v=add(b.velocity,cross(spin,arm))
    const load=Math.max(0,Math.min(34,9.81+87*(c.rest-h.distance)-13*dot(v,n)))
    if(!load) continue
    grip++
    const steering=z<0 ? turn : 0
    const path=unit(project(add(scale(forward,Math.cos(steering)),scale(right,Math.sin(steering))),n))
    const across=cross(path,n)
    const lon=dot(v,path), lat=dot(v,across)
    // Parking adds a static hold, still limited by the wet tyre's grip.
    const drive=brake ? 9.81*path.y+dot(hold,path)-23*lon :
        towing ? (gas<0 ? 3.65 : 4.65)*gas-.15*lon-.009*lon*Math.abs(lon) : -.36*lon
    const lateral=brake ? 9.81*across.y+dot(hold,across)-19*lat : -11*lat
    const tire=add(scale(path,drive),scale(across,lateral))
    const traction=Math.min(1,.94*load/Math.max(.00001,norm(tire)))
    const push=scale(along(scale(n,load),tire,traction),.25)
    force=add(force,push)
    torque=add(torque,cross(arm,push))
  }
  b.push(force.x/60,force.y/60,force.z/60)
  // Inverse moments of inertia of the box along its local principal axes.
  const axis=(a:Vec3,b:number,c:number)=>scale(a,12*dot(torque,a)/(b*b+c*c))
  const acceleration=add(add(axis(right,height,length),axis(up,width,length)),axis(forward,width,height))
  b.spin(acceleration.x/60,acceleration.y/60,acceleration.z/60)
  if(towing) {
    w.set("angle",turn)
    w.set("speed",speed)
    w.set("contact",grip)
    w.set("upright",up.y)
    w.set("height",at.y)
    w.set("offset",at.x)
    w.set("route",-at.z)
  } else {
    w.set("vanspeed",speed)
    w.set("vanup",up.y)
    w.set("vanrange",-at.z)
  }
  return {speed,grip,up}
}
