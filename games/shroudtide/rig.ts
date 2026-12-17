// Rigid pieces share the same local axes as the stage. A long implement
// points down -Z. Limb patterns extend from a joint along negative Y.
function difference(a:Vec3,b:Vec3){return pt(a.x-b.x,a.y-b.y,a.z-b.z)}
function length3(v:Vec3){return Math.hypot(v.x,v.y,v.z)}
function scale3(v:Vec3,s:number){return pt(v.x*s,v.y*s,v.z*s)}
function cross3(a:Vec3,b:Vec3){return pt(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x)}
function dot3(a:Vec3,b:Vec3){return a.x*b.x+a.y*b.y+a.z*b.z}
function normal3(a:Vec3,backup:Vec3={x:1,y:0,z:0}){
  const n=length3(a)
  return n>1e-8?scale3(a,1/n):pt(backup.x,backup.y,backup.z)
}
function rotation(x:number,y:number,z:number,w:number):Quat{
  const k=1/Math.hypot(x,y,z,w)
  return {x:x*k,y:y*k,z:z*k,w:w*k}
}
function combine(a:Quat,b:Quat){
  return rotation(a.w*b.x+a.x*b.w+a.y*b.z-a.z*b.y,
                  a.w*b.y-a.x*b.z+a.y*b.w+a.z*b.x,
                  a.w*b.z+a.x*b.y-a.y*b.x+a.z*b.w,
                  a.w*b.w-a.x*b.x-a.y*b.y-a.z*b.z)
}
function ori(yaw:number,pitch=0,roll=0){
  const a=Math.sin(yaw*.5),b=Math.cos(yaw*.5),c=Math.sin(pitch*.5),
    d=Math.cos(pitch*.5),e=Math.sin(roll*.5),f=Math.cos(roll*.5)
  return rotation(b*c*f+a*d*e,a*d*f-b*c*e,b*d*e-a*c*f,b*d*f+a*c*e)
}
function orient(q:Quat,x:number,y:number,z:number){
  const i=2*(q.y*z-q.z*y),j=2*(q.z*x-q.x*z),k=2*(q.x*y-q.y*x)
  return pt(x+q.w*i+q.y*k-q.z*j,y+q.w*j+q.z*i-q.x*k,z+q.w*k+q.x*j-q.y*i)
}
function local(p:Vec3,q:Quat,x:number,y:number,z:number){return sum3(p,orient(q,x,y,z))}
function aimLine(p:Vec3,q:Vec3,roll=0){
  return ori(bearing(p,q),Math.atan2(q.y-p.y,planGap(p,q)),roll)
}
function lineBone(p:Vec3,q:Vec3,yaw:number){
  const dir=normal3(difference(q,p),pt(0,-1,0))
  const basis=ori(yaw),a=orient(basis,0,-1,0),b=cross3(a,dir)
  if(dir.y>.99999)return ori(yaw,pi)
  return combine(rotation(b.x,b.y,b.z,1+dot3(a,dir)),basis)
}
function setPart(world:World,id:number,p:Vec3,q:Quat){
  const b=world.body(id)!
  b.place(p.x,p.y,p.z)
  b.turn(q.x,q.y,q.z,q.w)
}
function poseChain(root:Place,end:Place,pole:Place,first:number,second:number){
  const v=difference(end,root),gap=bounded(length3(v),Math.abs(first-second)+.0001,first+second-.0001)
  const u=normal3(v,pt(0,-1,0))
  let p=sum3(pole,u,-dot3(u,pole))
  if(length3(p)<1e-4)p=Math.abs(u.z)<.88?cross3(u,pt(0,0,1)):cross3(u,pt(1,0,0))
  const a=(gap*gap+first*first-second*second)*.5/gap
  const side=Math.sqrt(Math.max(0,first*first-a*a))
  const elbow=sum3(sum3(root,u,a),normal3(p),side)
  return {middle:elbow,end:sum3(root,u,gap)}
}
