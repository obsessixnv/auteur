/** The high bridge can be defended, crossed at speed or revisited.
 * Test the specific sight line from the chapel and the actual local locks.
 */
import assert from 'node:assert/strict'
import {Driver} from './driver.mjs'

const source=process.argv[2]||'project'
function stage(x,y,z) {
  const d=new Driver(source)
  Object.assign(d.state,{scene:0,mode:d.lib.Mode.explore,bells:3,boon:1,rest:2,gate:1,
    f0_act:d.lib.Act.idle,f0_hp:150,f0_x:x,f0_y:y,f0_z:z,f0_yaw:.0624939})
  return d
}
for(const button of ['use','affirm']) {
  for(const alive of [0,1,2,3]) {
    const d=stage(-3.9863449,23,-34.3971847)
    if(!(alive&1)) d.state.f20_hp=0
    if(!(alive&2)) d.state.f21_hp=0
    d.step({})
    assert.equal(d.state.ui_hint,19)
    assert.equal(d.state.ui_quest,12)
    d.step({[button]:1})
    assert.equal(d.state.scene,d.lib.Story.ora)
    d.step({skip:1})
    assert.equal(d.state.phase,1)
    assert.equal(d.state.attempts,1)
    assert.equal(d.state.save,1)
    assert.equal(d.state.aim,d.status.ora.i)
    assert.equal(d.state.f20_hp>0,!!(alive&1))
    assert.equal(d.state.f21_hp>0,!!(alive&2))
  }
}
for(const rest of [1,2]) {
  const d=stage(-2,21,19)
  d.state.rest=rest
  d.step({})
  assert.equal(d.state.ui_quest,rest===2?12:11)
}
{
  const d=stage(0,23,-36.5)
  Object.assign(d.state,{f21_x:0,f21_y:23,f21_z:-34,f21_alert:1})
  d.step({use:1})
  assert.equal(d.state.ui_hint,46)
  assert.equal(d.state.scene,0)
  assert.equal(d.state.phase,0)
}
for(const vow of [1,2]) {
  const p=vow===1?[-56,11.1,38]:[46,10,-26]
  const d=stage(...p)
  d.state.bells=3-vow
  d.step({use:1})
  assert.equal(d.state.ui_hint,10)
  assert.equal(d.state.interact,0)
  assert.equal(d.state.bells,3-vow)
}
console.log('Passed 8 patrol states, both bridge objectives, one active pursuit and both guarded bells')
