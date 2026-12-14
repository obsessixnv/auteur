// Planar marine steering. The solver handles hulls, shoreline, cargo and rocks.
function clampThrust(v:number, limit:number):number {
  return Math.max(-limit, Math.min(v,limit));
}

function helm(p:Player):Vec3 {
  const x = Number(p.held("right")) - Number(p.held("left"));
  const z = Number(p.held("down")) - Number(p.held("up"));
  const k = 3.36/Math.max(1,Math.hypot(x,z));
  return {x:x*k,y:0,z:z*k};
}

function separation(a:Vec3,b:Vec3):number {
  return Math.hypot(a.x-b.x,a.z-b.z);
}

function drive(tug:Body, desired:Vec3, x:number, z:number):void {
  const v=tug.velocity, r=tug.angularVelocity;
  tug.push(clampThrust((desired.x-v.x)*.18-x*.12,.32),-v.y,
           clampThrust((desired.z-v.z)*.18-z*.12,.32));
  tug.spin(-r.x,-r.y,-r.z);
  const a = Math.hypot(v.x,v.z)>.15 ? -Math.atan2(v.z,v.x) : 0;
  tug.turn(0,Math.sin(a/2),0,Math.cos(a/2));
}

function tow(w:World, a:Body, b:Body, sun:Body, pilot:Vec3, crew:Vec3, wind:number):number {
  const q = sun.position, v = sun.velocity;
  let sx=0, sz=0, count=0;
  for(let i=0;i<2;i++) {
    const tug=i===0?a:b;
    const pos=tug.position, d=separation(pos,q);
    // Each line supplies tension in its own direction. It goes slack
    // inside one metre. Returning within range catches a broken line.
    const tension = d<3.4 ? Math.max(0,d-.98)*.33/Math.max(.01,d) : 0;
    const x=(pos.x-q.x)*tension, z=(pos.z-q.z)*tension;
    if(d<3.4) count++;
    sx+=x;
    sz+=z;
    drive(tug,i===0?pilot:crew,x,z);
    for(let j=0;j<6;j++) {
      const t=(j+1)/7;
      w.body(10+6*i+j)!.place(pos.x+(q.x-pos.x)*t,d<3.4?-.81:-2,pos.z+(q.z-pos.z)*t);
    }
    for(let j=0;j<2;j++) {
      const t=.16+.033*j+.018*Math.sin(.22*w.tick+i);
      w.body(70+i*2+j)!.place(pos.x-t*tug.velocity.x,-1.08,pos.z-t*tug.velocity.z);
    }
  }
  sun.push(clampThrust(sx-.063*v.x,.42),-v.y,clampThrust(sz+wind-.063*v.z,.42));
  return count;
}
