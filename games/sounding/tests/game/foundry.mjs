/** Focused reproductions from a first-time player's trip up the foundry steps.
 * These start in posed fixtures. The route and package tests start at the wreck.
 */
import assert from 'node:assert/strict'
import {Driver} from './driver.mjs'
import {project} from './view.mjs'

const source=process.argv[2]||'project'
const point=(x,y,z)=>({x,y,z})
const chest=f=>point(f.x,f.y+f.info.height*.64,f.z)
const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z)
function fixture(eye,values) {
  const d=new Driver(source)
  d.camera.position=eye
  Object.assign(d.state,{scene:0,mode:d.lib.Mode.explore,side:.09,aim:6,stamina:97,...values})
  for(const f of d.status.actors) if(f.i) d.state['f'+f.i+'_hp']=0
  return d
}
function pose(d,n,x,y,z,yaw,vx,vz,hp,act,t=0,cd=0,tactic=0) {
  const fields={x,y,z,yaw,vx,vz,hp,act,t,cd,tactic,alert:n?1:0,total:d.lib.ACTIONS[act].ticks}
  for(const [k,v] of Object.entries(fields)) d.state['f'+n+'_'+k]=v
}
function track(d,buttons,foes) {
  const before=d.camera.position
  d.step(buttons)
  const {p,actors}=d.status
  const projected=f=>project(d.camera,chest(f))
  assert.ok(projected(p).visible,'diver at '+d.tick)
  assert.ok(foes.some(i=>projected(actors[i]).visible),'lost the fight at '+d.tick)
  return distance(d.camera.position,before)
}

// Release lock while retreating and strafe along the back wall.
{
  const d=fixture(point(-42.25,11.412,51.757),{yaw:.41728,pitch:.20446,target_lock:.25727,
    orbit:-1.03,cam:4.1394,camera_y:10.46})
  pose(d,0,-45.4653,9.1954,49.3946,.41728,-1.26447,2.85228,111,1)
  pose(d,5,-42.4999,9,45.4759,-2.49379,-1.39901,1.84871,180,1,0,0,1)
  pose(d,6,-42.6938,9,43.1428,-2.72249,0,0,125,14,40,117,2)
  for(const [count,pad] of [[38,{back:1,focus:1}],[36,{left:1}],[59,{back:1,left:1}],[46,{forward:1}]]) {
    for(let n=0;n<count;n++) {
      const travel=track(d,pad,[5,6])
      assert.ok(travel<.55,'abrupt shoulder switch at '+d.tick)
      assert.equal(d.state.aim,0)
      assert.equal(d.state.yaw,.41728)
    }
  }
  assert.ok(d.status.p.x< -50,'finished the stairs')
}

// A post comes between the lens and the diver while circling a locked warden.
{
  const d=fixture(point(-43.991,11.369,46.984),{yaw:-1.83837,pitch:.18841,target_lock:.78281,
    orbit:-1.145,cam:4.22,camera_y:10.29})
  pose(d,0,-40.63,9,49.992,-1.83837,1.544,-2.711,100,1)
  pose(d,6,-44.6933,9,51.1442,1.29457,1.616,-.458,125,1,0,0,8)
  pose(d,7,-43.2444,9,50.864,1.99462,0,0,318,12,86,0,1)
  for(let n=0;n<68;n++) {
    const travel=track(d,n<25?{back:1,right:1}:{back:1,left:1},[6])
    assert.equal(d.state.aim,6)
    assert.ok(travel<.72,'abrupt swing at '+d.tick)
    const g=d.status
    assert.equal(d.lib.blocked(g,chest(g.p),d.camera.position,.04),1)
  }
}

// A warden over 16.5 m from the post can still see the diver within reach.
// Resetting the delay on every tick used to replay a breath at 60 Hz.
{
  const d=fixture(point(-56.38,13.58,51.44),{aim:5})
  pose(d,0,-53.256,11.1,50.022,1.7048,0,0,77,8,23)
  pose(d,5,-51.505,11.1,50.57,-1.282,-.57,1.51,47,1,0,33,4)
  const g=d.status,f=g.actors[5]
  const spot={x:f.x,z:f.z,y:f.y}
  for(let i=0;i<100;i++) {
    // Isolate the same boundary decision from locomotion.
    Object.assign(f,spot)
    f.cd=12
    d.lib.guards(g)
    assert.equal(f.alert,1)
    assert.equal(f.cd,12,'delay reset at '+i)
    assert.equal(d.tones.length,0)
  }
  Object.assign(f,spot)
  g.p.x=f.x-4.8
  d.lib.guards(g)
  assert.equal(f.alert,2,'return to the post after leaving reach')
  g.p.x=f.x-3.85
  d.lib.guards(g)
  assert.equal(f.alert,2,'still returning')
  g.p.x=f.x-3.2
  d.lib.guards(g)
  assert.equal(f.alert,1)
  assert.deepEqual(d.tones,['breath'],'one fresh alert')
}
console.log('Foundry retreat, pillar orbit, pursuit and one-shot cue checks passed.')
