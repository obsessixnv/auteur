/** Read the real register from four approaches and check both camera cuts. */
import assert from 'node:assert/strict'
import {Driver} from './driver.mjs'
import {project} from './view.mjs'

const source=process.argv[2]||'project'
const approaches=[[1.35,0],[-1.45,0],[0,1.52],[0,-1.62]]
const clips=[-1,1,147,148,149,150,297]
const poses=[]

function read([dx,dz],skip,reference) {
  const d=new Driver(source)
  const {Act,LANDMARKS,Story,Mode}=d.lib
  const p=LANDMARKS.relic
  Object.assign(d.state,{mode:Mode.explore,scene:0,relic:1,bottles:2,save:0,
    f0_act:Act.idle,f0_hp:89,f0_x:p.x+dx,f0_y:p.y,f0_z:p.z+dz,
    f0_yaw:Math.atan2(-dx,dz),f2_hp:0,f2_act:Act.dead})
  d.step({use:1})
  assert.equal(d.state.scene,Story.names)
  let t=0
  while(d.state.mode===Mode.film) {
    assert.ok(t<298)
    assert.equal(d.state.ui_caption,t<149?7:8)
    const v=d.camera
    const pose=[v.position,v.target,v.fov]
    if(reference) assert.deepEqual(pose,poses[t],'reader angle at '+t)
    else poses.push(pose)
    if(t>=149) {
      // Both ends of the final inscription must clear the black letterbox.
      for(const x of [.05,.4]) for(const z of [.137,.2]) {
        const letter=project(v,{x:p.x+z,y:p.y+1.173,z:p.z-x})
        assert.ok(letter.visible && letter.x>19 && letter.x<621 && letter.y>43 && letter.y<315,
                  'name clipped at '+t)
      }
    }
    t++
    d.step(t===skip?{skip:1}:{})
  }
  assert.equal(t,skip<0?298:skip)
  assert.equal(d.state.mode,Mode.explore)
  assert.equal(d.state.save,0)
  assert.equal(d.state.ui_caption,0)
  assert.equal(d.camera.fov,53)
  const s=d.state
  assert.equal(s.bottles,2)
  assert.equal(s.f0_hp,89)
  assert.equal(s.relic,1)
  return [s.f0_x,s.f0_y,s.f0_z,s.f0_yaw,s.seen,s.mode,s.scene,s.save,s.bottles,s.f0_hp]
}
for(const side of approaches) {
  const full=read(side,-1,poses.length>0)
  for(const time of clips.slice(1)) assert.deepEqual(read(side,time,true),full,'skip '+time)
}
console.log('Register holds both names in frame, 4 approaches and 24 skips.')
