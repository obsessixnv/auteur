/** Nominal 16:9 vertical-FOV projection. No hidden-surface test is implied. */
const sub=(a,b)=>({x:a.x-b.x,y:a.y-b.y,z:a.z-b.z})
const r=n=>Math.round(n*1000)/1000
function norm(p) {
  const scale=1/Math.hypot(p.x,p.y,p.z)
  return {x:p.x*scale,y:p.y*scale,z:p.z*scale}
}
function dot(a,b) { return a.x*b.x+a.y*b.y+a.z*b.z }
function cross(a,b) { return {x:a.y*b.z-a.z*b.y,y:a.z*b.x-a.x*b.z,z:a.x*b.y-a.y*b.x} }
export function project(camera,q) {
  const eye=camera.position
  const p=sub(q,eye),u=norm(sub(camera.target,eye))
  const v=norm(cross(u,{x:0,y:1,z:0})),w=cross(v,u)
  const depth=dot(u,p)
  const scale=180/Math.tan(camera.fov*Math.PI/360)/Math.max(depth,.01)
  const x=320+dot(v,p)*scale, y=180-dot(w,p)*scale
  return {x:r(x),y:r(y),depth:r(depth),visible:depth>.1 && x>0&&x<640&&y>0&&y<360}
}
