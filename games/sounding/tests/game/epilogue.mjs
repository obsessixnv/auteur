/**
 * Isolated fixtures for the two gates. Start at the confirmation prompt
 * with the same camera and actor state for a full viewing and each skip.
 * The native recordings exercise both entrances from the wreck.
 */
import assert from 'node:assert/strict'
import {Driver} from './driver.mjs'

const project=process.argv[2]||'project'
const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z)
function approach(open,behind) {
  const d=new Driver(project)
  const {Act,ROSTER,Mode,U,LANDMARKS}=d.lib
  const mark=open?LANDMARKS.break:LANDMARKS.quench
  const boss='f'+(ROSTER.length-1)+'_'
  Object.assign(d.state,{mode:Mode.choose,age:6,scene:0,order:open?U.break:U.quench,
    zone:12,phase:3,rest:2,bells:3,gate:1,flood:1,f0_act:Act.idle,
    f0_x:mark.x+(behind?1.34:-.85),f0_y:23,f0_z:mark.z+(behind?-.7:1.55),
    f0_yaw:behind?2.54:-.21,[boss+'act']:Act.kneel,[boss+'t']:105,
    [boss+'total']:105,[boss+'hp']:0,[boss+'x']:-2.3,[boss+'z']:-48})
  return d
}
function watch(open,skip,behind) {
  const d=approach(open,behind),{Mode,Story,LANDMARKS}=d.lib
  const wanted=open?2:1,lever=open?10057:10056,other=open?10056:10057
  const mark=open?LANDMARKS.break:LANDMARKS.quench
  d.step({use:1})
  assert.equal(d.state.mode,Mode.film)
  assert.equal(d.state.scene,open?Story.open:Story.seal)
  assert.equal(d.state.choice,wanted)
  let time=0,joint=0,staged=0
  const dark=[],bells=[]
  while(!d.outcome && time<531) {
    d.step(time===skip?{skip:1}:{})
    for (const sound of d.tones) {
      if(['lamps','drowned','win'].includes(sound)) bells.push([time,sound])
    }
    const {p,ora,s}=d.status
    assert.equal(d.body(other).rotation.x,0)
    assert.equal(s.links,0)
    assert.ok(d.body(58).position.y< -30)
    assert.equal(s.save,0)
    for(let i=0;i<6;i++) {
      const light=d.value('hearth_'+i)
      if(!open || (s.mode===Mode.film && time<348)) assert.equal(light,1)
      if(open && s.mode===Mode.end) assert.equal(light,0)
      if(open && s.mode===Mode.film && time>=348) {
        const onset=[.263,.345,.446,.534,.646,.819][i]
        const tide=(time-348-20)/138
        if(tide<=onset) assert.equal(light,1)
        else if(tide>=onset+.024) assert.equal(light,0)
        else assert.ok(light>0 && light<1)
      }
      if(light===0 && !dark.includes(i)) dark.push(i)
    }
    if(s.mode===Mode.film) {
      assert.equal(s.age,time+1)
      if(time<95) {
        assert.ok(distance(p,{x:mark.x+.275,y:23,z:mark.z+1.068})<1e-5)
        assert.equal(d.camera.fov,31)
        if(time===0) assert.equal(d.body(lever).rotation.x,0)
        if(time>=79) assert.ok(d.body(lever).rotation.x>.34)
      }
      if(open && time>=95 && time<348) {
        assert.ok(Math.abs(distance(p,ora)-1.65)<1e-5)
        assert.ok(Math.abs(p.yaw-Math.PI/2)<1e-5 && Math.abs(ora.yaw+Math.PI/2)<1e-5)
        assert.ok(d.camera.fov>29 && d.camera.fov<38)
        assert.ok(d.body(66).position.y>23)
        if(time>=192 && time<=275) joint++
        staged++
      } else {
        assert.ok(d.body(66).position.y< -30)
      }
    }
    time++
  }
  assert.equal(time,skip<0?529:skip+1)
  assert.deepEqual(bells,skip>0 && skip<=348?[[skip,'win']]:[[348,open?'drowned':'lamps']])
  assert.deepEqual(dark,open?[0,1,2,3,4,5]:[])
  if(skip<0 && open) assert.deepEqual({joint,staged},{joint:84,staged:253})
  const {s,p,ora}=d.status
  assert.deepEqual(d.outcome,{result:'won',score:wanted})
  assert.equal(s.mode,Mode.end)
  assert.equal(s.sluice,Number(open))
  assert.equal(s.flood,Number(open))
  assert.ok(d.body(lever).rotation.x>.4)
  assert.ok(d.body(66).position.y< -30)
  const actor=f=>[f.x,f.y,f.z,f.yaw,f.act,f.t]
  return {p:actor(p),ora:actor(ora),handle:d.body(lever).rotation,
    portrait:[d.camera.fov,d.camera.position,d.camera.target],
    flood:d.body(10041).position,gate:d.body(10042).position,sea:d.body(10055).position}
}
for(const open of [false,true]) {
  const d=approach(open,false)
  d.step({dodge:1})
  assert.equal(d.state.mode,d.lib.Mode.explore)
  assert.equal(d.state.choice,0)
  assert.equal(d.outcome,undefined)
  const final=watch(open,-1,false)
  for(const time of [1,71,94,95,214,348,422,527])
    assert.deepEqual(watch(open,time,true),final,'skip at '+time)
}
console.log('Both endings, both cancellations and 16 skips preserved the staged results.')
