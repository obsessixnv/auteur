// Local +X is the sword hand. A forward vector points down negative Z.
const PI = 3.141592653589793
type P = Vec3
type S = { [name:string]:number }
function V(x=0,y=0,z=0):P {return {x,y,z}}
function sum(a:P,b:P):P{return V(a.x+b.x,a.y+b.y,a.z+b.z)}
function diff(a:P,b:P):P{return V(a.x-b.x,a.y-b.y,a.z-b.z)}
function scale(a:P,w:number):P{return V(a.x*w,a.y*w,a.z*w)}
function norm(a:P):number{return Math.sqrt(a.x*a.x+a.y*a.y+a.z*a.z)}
function unit(a:P):P{return scale(a,1/Math.max(.00001,norm(a)))}
function cross(a:P,b:P):P{return V(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x)}
function clamp(x:number,a=0,b=1):number{return Math.min(b,Math.max(a,x))}
function mix(a:number,b:number,q:number):number{return a+(b-a)*q}
function ramp(a:number,b:number,x:number):number{return clamp((x-a)/(b-a))}
function ease(a:number,b:number,x:number):number{const t=ramp(a,b,x);return t*t*(3-2*t)}
function arc(a:number,b:number,x:number):number{return a+Math.atan2(Math.sin(b-a),Math.cos(b-a))*x}
function angles(a:number,b:number):number{return Math.atan2(Math.sin(b-a),Math.cos(b-a))}
function hyp(x:number,z:number):number{return Math.sqrt(x*x+z*z)}
function front(a:number,k=1):P{return V(k*Math.sin(a),0,-k*Math.cos(a))}
function side(a:number,k=1):P{return V(k*Math.cos(a),0,k*Math.sin(a))}
function heading(dx:number,dz:number):number{return Math.atan2(dx,-dz)}
function from(origin:P,a:number,right:number,up:number,fwd:number):P{
  return V(origin.x+right*Math.cos(a)+fwd*Math.sin(a),origin.y+up,origin.z+right*Math.sin(a)-fwd*Math.cos(a))
}
function up(p:P,h:number):P{return V(p.x,p.y+h,p.z)}
function player(s:S):P{return V(s.x,0,s.z)}
function keeper(s:S):P{return V(s.bx,0,s.bz)}
function separation(s:S):number{return hyp(s.bx-s.x,s.bz-s.z)}
function qx(t:number):Quat{return {x:Math.sin(t/2),y:0,z:0,w:Math.cos(t/2)}}
function qy(t:number):Quat{return {x:0,y:Math.sin(t/2),z:0,w:Math.cos(t/2)}}
function qz(t:number):Quat{return {x:0,y:0,z:Math.sin(t/2),w:Math.cos(t/2)}}
function mul(a:Quat,b:Quat):Quat{
  const c=cross(a,b)
  return {x:c.x+a.x*b.w+b.x*a.w,y:c.y+a.y*b.w+b.y*a.w,z:c.z+a.z*b.w+b.z*a.w,w:a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z}
}
function facing(a:number,b=0,c=0):Quat{return mul(mul(qy(-a),qx(b)),qz(c))}
function rotate(q:Quat,p:P):P{
  const t=scale(cross(q,p),2)
  return sum(p,sum(scale(t,q.w),cross(q,t)))
}
function pointDown(v:P):Quat{
  const u=unit(v)
  return facing(heading(u.x,u.z),Math.acos(clamp(-u.y,-1,1)))
}
function setPose(w:World,id:number,p:P,q?:Quat){
  const b=w.body(id)!
  b.place(p.x,p.y,p.z)
  if(q)b.turn(q.x,q.y,q.z,q.w)
}
function park(w:World,id:number){setPose(w,id,V(0,-50,0))}
function segment2(x:number,z:number,a:P,b:P):number{
  const dx=b.x-a.x,dz=b.z-a.z
  const u=clamp(((x-a.x)*dx+(z-a.z)*dz)/(dx*dx+dz*dz+.0000001))
  return hyp(a.x+dx*u-x,a.z+dz*u-z)
}
// These are centres at the level of the paving. The visible lathed shafts are exported here.
const pillars=[
  [-4.6,3.8,.78],[4.6,3.8,.78],[-4.6,-3.8,.78],[4.6,-3.8,.78],
  [-3.65,33,.76],[3.65,33,.76],[-3.65,27,.76],[3.65,27,.76],
  [-3.65,16,.76],[3.65,16,.76],
  [-3.65,39,.725],[3.65,39,.725],[-3.65,22,.725],[3.65,22,.725],
  [-3.65,45,.72],[3.65,45,.72],[-3.65,10,.74],[3.65,10,.74],
  [-4.6,-9.86,.86],[4.6,-9.86,.86]
]
function behindStone(a:P,b:P,margin=.05):boolean{
  for(const p of pillars)if(segment2(p[0],p[1],a,b)<p[2]+margin)return true
  return false
}
function constrain(s:S,x:number,z:number,boss:boolean):P{
  const r=boss?.57:.33
  for(const c of pillars){
    const d=hyp(x-c[0],z-c[1]),min=c[2]+r
    if(d<min&&d>0){x=c[0]+(x-c[0])*min/d;z=c[1]+(z-c[1])*min/d}
  }
  if(s.stage===0){
    z=clamp(z,(s.seals===0?39:s.seals===1?22:7.15)+r,48.9-r)
    x=clamp(x,-5.36+r,5.36-r)
    if(z<10.733&&Math.abs(x)>3.075-r){
      if(s.z>=10.733)z=10.733
      else x=Math.sign(x)*(3.075-r)
    }
  }else{
    z=clamp(z,-9.6+r,9.55-r)
    x=clamp(x,-9.45+r,9.45-r)
    // Chamfered corners of the cloister.
    const extra=(Math.abs(x)+Math.abs(z)+r*1.41-16.92)*.5
    if(extra>0){x-=Math.sign(x)*extra;z-=Math.sign(z)*extra}
  }
  return V(x,0,z)
}
function seal(i:number):P{return V(i===0?2.45:-2.45,1.25,i===0?39:22)}
function rope():P{return V(0,0,-6.8)}
