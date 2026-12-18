/** Direct kinematic and socket checks on the same poses sampled by gameplay. */
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {stripTypeScriptTypes} from 'node:module'

const ts=readFileSync(process.argv[2]||'src/cast/cast.ts','utf8')
const api=Function(stripTypeScriptTypes(ts)+'\nreturn {castPose,castTurn,castScale,castSteel}')()
const {castPose,castTurn,castScale,castSteel}=api
const scores={
  diver:{light1:34,light2:32,light3:47,heavy:69,chain:56,heal:87,use:64,rise:150,dodge:35},
  thrall:{cut:68,lunge:78},
  warden:{strike:103,bash:73,torn:133},
  pike:{sweep:100,thrust:92},
  smith:{strike:103,bash:73,cut:68,lunge:78},
  cantor:{sweep:100,thrust:92,call:150},
  ora:{sweep:109,strike:121,thrust:94,rise:150,rage:150,call:150,kneel:105}
}
const bounds={
  diver:{light1:[2,2.14],light2:[2,2.14],light3:[2,2.14],heavy:[2,2.14]},
  thrall:{cut:[1.81,1.9],lunge:[1.98,2.04]},
  warden:{strike:[2.12,2.25],bash:[1.52,1.65]},
  pike:{sweep:[2.61,2.76],thrust:[2.99,3.16]},
  smith:{strike:[1.76,1.95],bash:[1.48,1.67],cut:[1.72,1.9],lunge:[1.85,2.1]},
  cantor:{sweep:[2.31,2.46],thrust:[2.66,2.84]},
  ora:{sweep:[3.52,3.67],strike:[3.55,3.73],thrust:[3.78,3.93]}
}
const point=(x,y,z)=>({x,y,z})
const add=(a,b,k=1)=>point(a.x+b.x*k,a.y+b.y*k,a.z+b.z*k)
const sub=(a,b)=>add(a,b,-1)
const dot=(a,b)=>a.x*b.x+a.y*b.y+a.z*b.z
const length=a=>Math.hypot(a.x,a.y,a.z)
const distance=(a,b)=>length(sub(a,b))
const turn=(p,v,k)=>add(p.position,castTurn(p.rotation,v),k)
const origin=point(0,0,0)
const max={shaft:0,socket:0,bone:0,carry:0}
let frames=0
function setup(kind){
  const values={},parts={},id=1000
  const world={
    tick:0,
    body(i){return parts[i-id]??={
      place(x,y,z){this.position=point(x,y,z)},
      turn(x,y,z,w){this.rotation={x,y,z,w}}
    }},
    value(key){return values[key]??-9999},
    set(key,v){assert.ok(Number.isFinite(v),key);values[key]=v}
  }
  const scale=castScale[kind]
  const pose=(action,t,options={})=>{
    const actor={id,kind,...origin,yaw:0,vx:0,vz:0,gait:0,lean:0,speed:0,phase:1,t,action,...options}
    const frame=castPose(world,actor)
    frames++
    world.tick++
    const label=kind+' '+action+' @ '+t.toFixed(3)
    const b={...parts}
    for(const [offset,item] of Object.entries(parts)) {
      const {rotation:q,position:p}=item
      assert.ok(Number.isFinite(p.x+p.y+p.z),label+' position '+offset)
      assert.ok(Math.abs(1-Math.hypot(q.x,q.y,q.z,q.w))<1e-7,label+' rotation '+offset)
      b[offset]={position:p,rotation:q}
    }
    for (const [i,n] of [[3,.44],[4,.429],[6,.44],[7,.429],[9,.324],[10,.365],[12,.324],[13,.365]]){
      const err=Math.abs(distance(b[i].position,b[i+1].position)-n*scale)
      max.bone=Math.max(max.bone,err)
      assert.ok(err<1e-6,label+' segment '+i)
    }
    const bash=kind==='warden'&&action==='bash'
    const latest=b[bash?14:11]
    const tip=turn(latest,bash?point(0,.03,-.225):point(0,0,-castSteel[kind]),scale)
    const err=Math.max(distance(tip,frame.tip),distance(frame.grip,latest.position))
    max.socket=Math.max(max.socket,err)
    assert.ok(err<1e-6,label+' physical tip')
    if(kind==='diver'){
      const muzzle=turn(b[13],point(-.069,-.397,-.012),1)
      assert.ok(distance(frame.chain,muzzle)<1e-6,label+' launcher')
      assert.ok(Math.abs(distance(muzzle,frame.seated)-.21)<1e-6,label+' harpoon')
    }
    const fast=t<.47?t*.6/.47:.6+(t-.47)*.4/.53
    const u=action==='light3'?fast:t
    if((kind==='pike'||kind==='smith')&&action!=='dead'||(action==='heavy'||action==='light3')&&u>=.38&&u<=.74){
      const axis=add(origin,sub(frame.tip,frame.grip),1/(scale*castSteel[kind]))
      const along=dot(sub(frame.offhand,frame.grip),axis)
      const place=kind==='pike'?along:(kind==='smith'?-.194:-.127)*scale
      const d=distance(frame.offhand,add(frame.grip,axis,place))
      max.shaft=Math.max(max.shaft,d)
      assert.ok(d<.003,label+' loose two-handed grip '+d)
      if(kind==='pike') assert.ok(along>.15&&along<1.38,label+' shaft position '+along)
    }
    return {b,frame}
  }
  return {pose,values}
}
for(const [kind,actions] of Object.entries(scores)){
  for(const [action,duration] of Object.entries({...actions,dead:88,hurt:20,broken:87})){
    const {pose}=setup(kind)
    pose('idle',0)
    const attack=bounds[kind][action]
    const strong=action==='strike'||action==='heavy'
    const left=strong?.51:.34,right=strong?.72:kind==='diver'?.62:.61
    let peak=-Infinity,when=0
    for(let i=0;i<=duration;i++) {
      const t=i/duration
      const {frame}=pose(action,t)
      if(attack&&t>=left&&t<=right&&-frame.tip.z>peak) {
        peak=-frame.tip.z
        when=t
      }
    }
    if(attack) {
      console.log(kind.padEnd(6),action.padEnd(6),peak.toFixed(3)+' m at '+when.toFixed(3))
      assert.ok(peak>=attack[0]&&peak<=attack[1],kind+' '+action+' reach')
    }
    // A fatal interruption must retain the actual pose of the last attack
    // and finish on a legal pose, including when it lands on a moving body.
    if(!attack) continue
    for(const moment of [.224,strong?.60:.47,.697]){
      const {pose}=setup(kind)
      const position={x:2.1,y:.89,z:-4.7,yaw:2.39,lean:.7}
      const {b:prior}=pose(action,moment,position)
      const {b:now}=pose('dead',0,position)
      for(const i of [0,1,2,5,8,11,14]){
        const d=distance(prior[i].position,now[i].position)
        max.carry=Math.max(max.carry,d)
        assert.ok(d<.01,kind+' '+action+' interruption jumps '+d+' at '+i)
      }
      for(let i=1;i<=88;i++) pose('dead',i/88,position)
    }
  }
}
function perform(){
  const {pose,values}=setup('ora')
  const rows=[]
  for(let i=0;i<150;i++){
    const row=pose('rage',i/150,{phase:2,x:2,y:5,z:-2,lean:.6,yaw:i*.06})
    rows.push([row.b[18],row.b[20],row.frame.tip,{...values}])
  }
  assert.ok(values.cast_1000_wrath>.4)
  return rows
}
assert.deepEqual(perform(),perform())
console.log(frames,'poses. Max error in metres',max)
