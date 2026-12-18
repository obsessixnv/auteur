/** Exercise the full gait circle and quick attacks out of a lateral run. */
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {stripTypeScriptTypes} from 'node:module'

const ts=readFileSync(process.argv[2]||'src/cast/cast.ts','utf8')
const api=Function(stripTypeScriptTypes(ts)+'\nreturn {castPose,castStrideScale,castTurn,castScale,castSteel}')()
const {castPose,castStrideScale,castTurn,castScale,castSteel}=api
const tau=2*Math.PI
const point=(x,y,z)=>({x,y,z})
const add=(a,b,k=1)=>point(a.x+b.x*k,a.y+b.y*k,a.z+b.z*k)
const sub=(a,b)=>add(a,b,-1)
const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z)
const hip=0,rt=5,lt=8
let samples=0
function rig(kind='diver'){
  const history={},parts={},id=1000
  const w={
    tick:0,
    body(i){return parts[i-id]??={
      place(x,y,z){this.position={x,y,z}},
      turn(x,y,z,w){this.rotation={x,y,z,w}}
    }},
    value(key){return history[key]??-9999},
    set(key,v){history[key]=v}
  }
  const stride=(vx,vz)=>castStrideScale(kind,Math.hypot(vx,vz),vx)
  function pose(vx,vz,gait,action='move',t=0,lean=0,elapsed=1) {
    samples++
    w.tick+=elapsed
    const frame=castPose(w,{id,kind,x:0,y:0,z:0,yaw:0,vx,vz,gait,
      gaitScale:stride(vx,vz),lean,speed:Math.hypot(vx,vz),phase:1,t,action})
    return frame
  }
  const at=i=>parts[i].position
  const tread=(i,z)=>add(at(i),castTurn(parts[i].rotation,point(0,-.045,z)))
  return {at,tread,pose,stride}
}

let knee=2,ankle=2,shoe=2,shin=2,h=2
for(const speed of [.35,1,1.8,2.1,2.7,3.12,3.65,5.85]){
  for(let turn=0;turn<90;turn++){
    const theta=tau*turn/90
    const vx=speed*Math.sin(theta),vz=-speed*Math.cos(theta)
    const {at,tread,pose}=rig()
    for(let i=0;i<80;i++){
      pose(vx,vz,i*2.32/80)
      h=Math.min(h,at(hip).y)
      knee=Math.min(knee,distance(at(4),at(7)))
      ankle=Math.min(ankle,distance(at(rt),at(lt)))
      // Three spheres approximate the boot, weighted to toe and heel.
      const heights=[.02,-.055,-.128]
      const right=heights.map(f=>tread(rt,f))
      for(const f of heights){
        const left=tread(lt,f)
        for(const p of right) shoe=Math.min(shoe,distance(left,p))
      }
      for(const t of [.3,.5,.7]){
        shin=Math.min(shin,distance(add(at(4),sub(at(rt),at(4)),t),add(at(7),sub(at(lt),at(7)),t)))
      }
    }
  }
}
console.log(samples,'steady samples, lowest measured centre spacing in metres',{knee,shin,ankle,shoe,h})
assert.ok(knee>.16&&shin>.16&&ankle>.15&&shoe>.145&&h>.73)

const periods={light1:34,light2:32,light3:47,heavy:69,chain:56}
let gap=0,release=0,handshake=0
const ranges={}
for(const [action,duration] of Object.entries(periods)){
  let low=10,high=0
  const heavy=action==='heavy'
  for(const speed of [-3.65,-3.12,3.12,3.65]){
    for(let offset=0;offset<16;offset++){
      const {pose,stride}=rig('diver')
      let vx=speed,vz=0,gait=offset*2.32/16
      const start=pose(vx,vz,gait)
      // Compare on the same breathing frame, isolating the switch of action.
      const enter=pose(vx,vz,gait,action,0,0,0)
      gap=Math.max(gap,distance(start.grip,enter.grip),distance(start.tip,enter.tip))
      let peak=0
      for(let tick=1;tick<=duration;tick++){
        const t=tick/duration
        // Match the controlled forward advance out of a strafe, with a
        // maximum change of 0.6 metres per second on each simulation tick.
        const target=action==='chain'?(t>.22&&t<.39?.64:0):
          (heavy?2.36:2.97)*Math.sin(Math.PI*Math.min(1,t/(heavy?.57:.48)))
        const amount=Math.min(1,.6/Math.max(1.e-10,Math.hypot(vx,-target-vz)))
        vx*=1-amount
        vz+=(-target-vz)*amount
        gait+=Math.hypot(vx,vz)/(60*stride(vx,vz))
        const f=pose(vx,vz,gait,action,t,Math.sign(speed)*.51*(1-t))
        if(t===1) {
          const exit=pose(vx,vz,gait,'move',0,0,0)
          release=Math.max(release,distance(exit.grip,f.grip),distance(exit.tip,f.tip))
        }
        if(action!=='chain'&&t>=(heavy?.52:.35)&&t<=(heavy?.70:.60)) peak=Math.max(peak,-f.tip.z)
        const u=action==='light3'?(t<.47?t*.6/.47:.6+(t-.47)*.4/.53):t
        if((heavy||action==='light3')&&u>=.38&&u<=.74){
          const left=add(f.grip,sub(f.tip,f.grip),-.127/castSteel.diver)
          handshake=Math.max(handshake,distance(left,f.offhand))
        }
      }
      low=Math.min(low,peak)
      high=Math.max(high,peak)
    }
  }
  if(action!=='chain') {
    ranges[action]=[low,high]
    assert.ok(low>=1.97&&high<=2.16)
  }
}
console.log('Mid-strafe attack ranges in metres',ranges)
console.log('Largest transition displacement in metres',{enter:gap,release,brace:handshake})
assert.ok(gap<.001&&release<.001&&handshake<.001)
