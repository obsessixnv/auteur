/** Exercise both orders, the two unlit seals and the shared lift.
 * The longer 'vows' option in route.mjs makes the visit with ordinary inputs.
 */
import assert from 'node:assert/strict'
import {Driver} from './driver.mjs'
import {project} from './view.mjs'

const source=process.argv[2]||'project'
const full=new Map()
function read(fire,dx,dz,skip) {
  const d=new Driver(source)
  const {Act,LANDMARKS,Story,Mode}=d.lib
  const p=fire?LANDMARKS.forge:LANDMARKS.cloister
  const vow=fire?1:2
  Object.assign(d.state,{mode:Mode.explore,scene:0,bells:vow,boon:vow,bottles:1,save:0,
    f0_act:Act.idle,f0_hp:92,f0_x:p.x+dx,f0_y:p.y,f0_z:p.z+dz,f0_yaw:Math.atan2(-dx,dz)})
  for(const a of d.status.actors) if(a.info.band===(fire?3:5)) d.state['f'+a.i+'_hp']=0
  d.step({use:1})
  assert.equal(d.state.scene,Story.vow)
  const poses=[]
  const reference=full.get(vow)
  let t=0
  while(d.state.mode===Mode.film) {
    assert.ok(t<304)
    const v=d.camera
    assert.equal(d.state.ui_caption,(fire?27:29)+Number(t>=151))
    const pose=[v.position,v.target,v.fov]
    if(reference) assert.deepEqual(pose,reference[t],'approach changed shot at '+t)
    poses.push(pose)
    for(const x of [-.42,.42]) for(const y of [3.05,3.89]) {
      const centre=fire?{x:p.x+.99,y:p.y+y,z:p.z-x}:{x:p.x+x,y:p.y+y,z:p.z+.99}
      const q=project(v,centre)
      assert.ok(q.visible && q.y>=40 && q.y<=320,'seal outside the letterbox at '+t)
    }
    t++
    d.step(t===skip?{skip:1}:{})
  }
  assert.equal(t,skip<0?304:skip)
  if(!reference) full.set(vow,poses)
  const s=d.state
  assert.deepEqual([s.mode,s.scene,s.save,s.bottles,s.f0_hp,s.bells,s.boon,s.ui_caption],
    [Mode.explore,0,0,1,92,vow,vow,0])
  return [s.f0_x,s.f0_y,s.f0_z,s.f0_yaw,s.seen,d.camera.position,d.camera.target,d.camera.fov]
}

for(const fire of [true,false]) {
  for(const [x,z] of [[2.6,0],[-2.6,0],[0,2.6],[0,-2.6]]) {
    const expected=read(fire,x,z,-1)
    for(const skip of [1,150,151,152,303])
      assert.deepEqual(read(fire,x,z,skip),expected,'different return after skip '+skip)
  }
}
for(const state of [0,1,2,3]) {
  const d=new Driver(source)
  const {Act,Mode}=d.lib
  Object.assign(d.state,{scene:0,mode:Mode.explore,bells:state,boon:state===3?1:state,
    f0_act:Act.idle,f0_x:0,f0_y:4,f0_z:16})
  const origin=[10030,10060,10061].map(id=>d.body(id).position)
  for(let t=0;t<100;t++) {
    d.step({})
    if(t===0 && state!==3) assert.equal(d.state.ui_hint,[15,44,45][state])
    const [gate,fire,rain]=[10030,10060,10061].map(id=>d.body(id).position)
    for(const [v,i] of [[fire,1],[rain,2]]) {
      const out=v.z-origin[i].z
      if(state&i) assert.ok(out>.24)
      else assert.equal(out,0)
      assert.ok(Math.abs((v.y-origin[i].y)-(gate.y-origin[0].y))<.00001)
    }
  }
  assert.equal(d.state.gate,Number(state===3))
}
console.log('Both vows, eight approaches, forty skips, four gate states and both inlays passed.')
