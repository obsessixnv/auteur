/** Exercise early combo cancels, reactive turns, and actual guard breaks.
 * Accept a candidate pose rule and, optionally, a reference rule for A/B.
 * Without a reference compare contacts to the fresh, unblended pose.
 */
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {stripTypeScriptTypes} from 'node:module'

function load(file) {
  const ts=readFileSync(file,'utf8')
  return Function(stripTypeScriptTypes(ts)+'\nreturn {castPose,castStrideScale,castTurn,castScale,castSteel}')()
}
const {castPose,castStrideScale,castTurn,castScale,castSteel}=load(process.argv[2]||'src/cast/cast.ts')
const baseline=process.argv[3]?load(process.argv[3]):undefined
const duration={light1:34,light2:32,light3:47,heavy:69,chain:56,dodge:35}
const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z)
const clamp=(v,l=0,h=1)=>Math.max(l,Math.min(v,h))
const dot=(a,b)=>a.x*b.x+a.y*b.y+a.z*b.z+a.w*b.w
const angle=(a,b)=>2*Math.acos(Math.min(1,Math.abs(dot(a,b))))
const id=1000
const checks={}
let activeSamples=0,transitions=0,reactions=0
function world() {
  const values={},parts={}
  return {
    tick:0,
    body(i){return parts[i-id]??={
      place(x,y,z){this.position={x,y,z}},
      turn(x,y,z,w){this.rotation={x,y,z,w}}
    }},
    value(key){return values[key]??-9999},
    set(key,v){values[key]=v}
  }
}
function sample(w,a) {
  const frame=castPose(w,a)
  const pose=Array.from({length:15},(_,i)=>{
    const {position,rotation}=w.body(id+i)
    return {position,rotation}
  })
  // Bash exposes the shield as the contact socket. Follow the actual mace
  // throughout that interruption so both samples refer to the same point.
  const right=pose[11]
  const delta=castTurn(right.rotation,{x:0,y:0,z:-castScale[a.kind]*castSteel[a.kind]})
  const tool={x:right.position.x+delta.x,y:right.position.y+delta.y,z:right.position.z+delta.z}
  return {frame,pose,tool}
}
function record(worst,now,prev,enter){
  const shift=i=>distance(now.pose[i].position,prev.pose[i].position)
  const twist=i=>angle(now.pose[i].rotation,prev.pose[i].rotation)
  const values={
    hip:shift(0),foot:Math.max(shift(5),shift(8)),grip:shift(11),palm:shift(14),
    elbow:Math.max(shift(10),shift(13)),tip:distance(now.tool,prev.tool),
    leg:Math.max(...[3,4,6,7].map(twist)),arm:Math.max(...[9,10,11,12,13,14].map(twist))
  }
  for(const [k,v] of Object.entries(values)) {
    if(enter)worst[k+'0']=Math.max(worst[k+'0']??0,v)
    worst[k]=Math.max(worst[k]??0,v)
  }
  for(const [k,r,l] of [['knee',4,7],['ankle',5,8]]){
    const gap=distance(now.pose[r].position,now.pose[l].position)
    worst[k]=Math.min(worst[k]??10,gap)
  }
}

const links={}
function cancel(prior,next,offset,sign,turn){
  const w=world(),control=world(),kind='diver'
  let x=0,z=0,yaw=0,vx=sign*3.12,vz=0,gait=offset*2.32/16,lean=0
  let prev
  const label=prior+'-'+next
  const worst=links[label]??={}
  function pose(action,t,i) {
    const speed=Math.hypot(vx,vz)
    const gaitScale=castStrideScale(kind,speed,vx*Math.cos(yaw)+vz*Math.sin(yaw))
    gait+=speed/(60*gaitScale)
    const actor={id,kind,x,y:0,z,yaw,vx,vz,gait,gaitScale,lean,speed,phase:1,t,action}
    const now=sample(w,actor)
    control.tick=w.tick
    let base=baseline?.castPose(control,actor)
    // weaponContact sweeps from the previous point, so OPEN-1 is required.
    const open=action==='chain'?18:action==='dodge'?Infinity:Math.ceil(duration[action]*(action==='heavy'?.51:.34))
    const end=action==='chain'?45:Math.floor(duration[action]*(action==='heavy'?.72:.62))
    if(i>=open-1&&i<=end){
      base??=castPose({tick:w.tick,body(){return {place(){},turn(){}}}},actor)
      for(const field of ['grip','tip','chain','offhand','chest','head']){
        const delta=distance(base[field],now.frame[field])
        checks[field]=Math.max(checks[field]??0,delta)
        assert.ok(delta<1e-8,label+' '+field+' @'+i+' diverges '+delta)
      }
      activeSamples++
    }
    if(i>=0&&i<12)record(worst,now,prev,i===0)
    prev=now
    w.tick++
  }
  function step(action,i,report=false){
    const t=i/duration[action]
    if(i===0){
      // startAction reduces the former movement to a fifth.
      vx*=.2
      vz*=.2
      if(report)yaw+=turn
    }
    const heavy=action==='heavy'
    let speed=(heavy?2.36:2.97)*Math.sin(Math.PI*clamp(t/(heavy?.57:.48)))
    if(action==='chain')speed=t>.22&&t<.39?.64:0
    if(action==='dodge') speed=1.25+7.86*Math.pow(Math.sin(Math.PI*clamp((t+.03)/.94)),1.28)
    const a=action==='dodge'?94:36
    const u=vx,v=vz
    const dx=Math.sin(yaw)*speed-u,dz=-Math.cos(yaw)*speed-v
    const blend=Math.min(1,a/(60*Math.max(.0001,Math.hypot(dx,dz))))
    vx+=dx*blend
    vz+=dz*blend
    lean+=(clamp(((vx-u)*Math.cos(yaw)+(vz-v)*Math.sin(yaw))*2.2,-1,1)-lean)*.18
    x+=vx/60
    z+=vz/60
    pose(action,t,report?i:-1)
  }
  pose('move',0,-1)
  if(prior!=='move'){
    for(let i=0;i<Math.ceil((next==='dodge'?.68:.79)*duration[prior]);i++)step(prior,i)
  }
  for(let i=0;i<=Math.ceil(duration[next]*.81);i++) step(next,i,true)
  transitions++
}
const options={
  move:['light1','light2','light3','heavy','chain','dodge'],
  light1:['light2','heavy','dodge'],light2:['light3','heavy','dodge'],light3:['light1','heavy','dodge']
}
for(const [prior,acts] of Object.entries(options)){
  for(const act of acts){
    const turns=act==='dodge'?[-Math.PI,-Math.PI/2,0,Math.PI/2,Math.PI]:act==='chain'?[-.26,0,.26]:[-.72,0,.72]
    for(let i=0;i<16;i++){
      for(const sign of [-1,1]) for(const turn of turns) cancel(prior,act,i,sign,turn)
    }
  }
}

const breaks={}
function interrupt(kind,prior,next,at,speed){
  const w=world()
  let z=0,vz=-speed,gait=0
  const worst=breaks[kind+'-'+next]??={}
  function pose(action,t){
    const speed=Math.abs(vz)
    const gaitScale=castStrideScale(kind,speed,0)
    gait+=speed/(60*gaitScale)
    const actor={id,kind,x:0,y:0,z,yaw:0,vx:0,vz,gait,gaitScale,lean:0,speed,phase:1,t,action}
    const now=sample(w,actor)
    w.tick++
    return now
  }
  let prev=pose(prior,at)
  // Reactions interrupt after posing for the hit. The first new pose
  // therefore lands one tick in, while knockback is already moving the root.
  let slide=kind==='ora'?0:kind==='diver'?5.7:3.29
  for(let i=1;i<=10;i++) {
    vz=Math.min(0,vz+26/60)
    z+=(vz+slide)/60
    slide=Math.max(0,slide-27/60)
    const now=pose(next,i/(next==='hurt'?20:next==='torn'?133:kind==='ora'?107:87))
    record(worst,now,prev,i===1)
    prev=now
  }
  reactions++
}
const scenarios={
  diver:['move','light1','light2','light3','heavy','chain','dodge','heal'],
  thrall:['move','cut','lunge'],
  warden:['move','strike','bash','torn'],
  pike:['move','sweep','thrust'],
  smith:['move','strike','bash','lunge','cut'],
  cantor:['move','sweep','thrust','call'],
  ora:['move','sweep','thrust','strike','call']
}
for(const [kind,acts] of Object.entries(scenarios)){
  const modes=kind==='diver'?['hurt']:kind==='ora'?['broken']:kind==='warden'?['broken','torn','hurt']:['broken','hurt']
  for(const prior of acts) for(const act of modes){
    for(const speed of [0,2.1])for(let i=1;i<40;i++)interrupt(kind,prior,act,i/40,speed)
  }
}

function report(rows){
  const columns=['grip0','palm0','tip0','leg0','arm0','hip','foot','grip','palm','elbow','tip','leg','arm']
  console.log('link            '+columns.map(k=>k.padStart(5)).join(' '))
  for(const [key,r] of Object.entries(rows))console.log(key.padEnd(15),columns.map(k=>r[k].toFixed(3).padStart(5)).join(' '))
}
console.log(activeSamples,'active and lead-in frames, maximum socket error',checks)
console.log(transitions,'transitions, maximum displacement in m and rad at switch and first twelve ticks')
report(links)
console.log(reactions,'reactions, maximum displacement in m and rad at switch and first ten ticks')
report(breaks)
for(const [key,r] of Object.entries(links)){
  for(const field of ['hip','foot','grip','palm','elbow','tip','leg','arm']){
    assert.ok(r[field+'0']<1e-5,key+' entry discontinuity at '+field)
  }
  assert.ok(r.knee>.17&&r.ankle>.13,key+' crossover')
  assert.ok(r.leg<.52&&r.arm<1.04,key+' joint reversal')
  if(!key.endsWith('-dodge'))assert.ok(r.tip<1.06&&r.grip<.29,key+' abrupt draw')
}
for(const [key,r] of Object.entries(breaks)){
  assert.ok(r.grip0<.08&&r.palm0<.08&&r.arm0<.42,key+' entry')
  assert.ok(r.leg<.45&&r.arm<.92,key+' joint reversal')
  assert.ok(r.grip<.3&&r.palm<.37&&r.elbow<.37,key+' reach')
}
