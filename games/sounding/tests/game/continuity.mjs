/** Short reproductions for the moving camera. Each begins with posed
 * actors, then uses normal input and the actual previous view.
 */
import assert from 'node:assert/strict'
import {Driver} from './driver.mjs'
import {project} from './view.mjs'

const source=process.argv[2]||'project'
const point=(x,y,z)=>({x,y,z})
const gap=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z)
function axis({position:a,target:b}) {
  const size=gap(a,b)
  return point((b.x-a.x)/size,(b.y-a.y)/size,(b.z-a.z)/size)
}
function stage(x,y,z,yaw=0) {
  const d=new Driver(source)
  Object.assign(d.state,{scene:0,mode:d.lib.Mode.explore,gate:1,draw:1,f0_act:d.lib.Act.idle,
    f0_hp:150,f0_x:x,f0_y:y,f0_z:z,f0_yaw:yaw,yaw,pitch:.14,cam:3.47,side:.54,camera_y:y+1.26})
  for(const f of d.status.actors) if(f.i) d.state['f'+f.i+'_hp']=0
  d.camera.position=point(x-3.47*Math.sin(yaw),y+1.74,z+3.47*Math.cos(yaw))
  d.camera.target=point(x,y+1.26,z)
  d.hold({},24)
  return d
}
function frame(d,pad,metres=.55,degrees=9) {
  const from=d.camera.position,before=axis(d.camera)
  d.step(pad)
  const g=d.status,{p,s,eye}=g
  const movement=gap(eye,from),turn=2*Math.asin(gap(before,axis(d.camera))/2)*180/Math.PI
  assert.ok(movement<=metres && turn<=degrees,'camera step at '+d.tick+' was '+movement+' m, '+turn+' degrees')
  assert.equal(d.lib.blocked(g,from,eye,.05),1,'through corner at '+d.tick)
  for(const h of [1.04,1.58]) {
    const subject=point(p.x,p.y+h,p.z)
    assert.ok(project(d.camera,subject).visible,'lost diver at '+d.tick)
    assert.equal(d.lib.blocked(g,eye,subject,.04),1,'hidden diver at '+d.tick)
  }
  if(s.aim) {
    const f=g.actors[s.aim]
    assert.ok(project(d.camera,point(f.x,f.y+f.info.height*.65,f.z)).visible,'lost lock at '+d.tick)
  }
}

// A clear shoulder should answer the mouse in the same tick.
{
  const d=stage(0,23,-52)
  frame(d,{turn:21,look:-13})
  const v=axis(d.camera)
  assert.ok(Math.abs(Math.atan2(v.x,-v.z)-.0026*21)<.00001)
  assert.ok(Math.abs(Math.asin(-v.y)-(.14-.0023*13))<.00001)
}
// Looking right up while dodging brings the eye close to the floor.
// Check the animated helmet and harness as well as standing height.
for(const side of ['left','right']) {
  const d=stage(0,23,-52)
  d.hold({aim_up:1},40)
  for(let i=0;i<36;i++) {
    frame(d,i?{[side]:1}:{[side]:1,dodge:1})
    for(const id of [1001,1002]) assert.ok(project(d.camera,d.body(id).position).visible)
  }
}
// Both lamp columns and the wheel rise above the low eastern parapet.
{
  const d=stage(29,10,31.43),g=d.status
  for(const [x,z] of [[24,31.43],[35,44.88],[24,33.57]]) {
    assert.ok(d.lib.blocked(g,point(x,12.15,z),point(29,12.15,z))<1)
  }
  assert.ok(d.lib.walkable(g,g.p,26.48,31.43),'walk remains clear beside the lamp')
}
// Turn through the shoulder switch at a parapet and look up under a lintel.
for(const [x,y,z,tilt] of [[-9.52,10,-2.48,false],[0,4,12.48,true],[1.25,20,46.9,true]]) {
  const d=stage(x,y,z)
  for(let i=0;i<180;i++) {
    const look=tilt?Math.round((.1+.9*Math.sin(i/17)-d.state.pitch)/.0023):0
    frame(d,look?{aim_right:1,look}:{aim_right:1})
  }
}
// A thrall dies in the cloister. Swing round during hit stop, then lock
// the second attacker before the first orbit has unwound.
{
  const d=stage(47.882,10,-7.25,-.163)
  Object.assign(d.state,{aim:13,orbit:-1.34,cam:4.22,side:.09,pitch:.19,target_lock:1.058,
    freeze:4,shake:.065,f12_hp:47,f12_x:48.79,f12_y:10,f12_z:-8.39,f12_yaw:-2.445})
  d.camera.position=point(49.976,12.482,-11.165)
  d.camera.target=point(47.77,11.12,-7.89)
  frame(d,{})
  assert.equal(d.state.aim,0)
  for(const pad of [{turn:61,look:-34},{turn:61},{turn:61}]) frame(d,pad,.82,10.5)
  frame(d,{focus:1})
  assert.equal(d.state.aim,12)
  for(let i=0;i<16;i++) frame(d,{})
}
// The storm scene ends over the shoulder, close to the next lock.
{
  const d=stage(.55,23,-51.57,-.767)
  Object.assign(d.state,{scene:d.lib.Story.storm,mode:d.lib.Mode.film,phase:2,age:226,aim:0,
    target_lock:1.013,side:.169,f22_hp:600,f22_x:-.19,f22_y:23,f22_z:-52.34,f22_yaw:2.375})
  d.step({})
  for(let i=0;i<10;i++) frame(d,{})
  assert.equal(d.state.aim,22)
}
// Cross from opposite edges of the breach. A launch beside the pier
// passes close to it, but the lens and ring should remain clear.
for(const [x,z,sign] of [[2,-5,1],[15.5,-11,-1]]) {
  const d=stage(x,10,z,sign*Math.PI/2)
  for(let i=0;i<103;i++) {
    frame(d,i?{}:{chain:1},.72)
    if(i<70) assert.ok(project(d.camera,d.lib.castGoal(d.status)).visible,'lost ring at '+i)
  }
  assert.equal(d.state.crossings,1)
  assert.equal(d.status.p.x,sign>0?14:2)
}
console.log('Passed free look, parapet, wall orbit, lock handoff, the storm return and two chain crossings')
