/** Fingerprint all existing actions. Supply an older rule as the second
 * path to test for drift, then list any intentionally new actions to omit.
 */
import {readFileSync} from 'node:fs'
import {stripTypeScriptTypes} from 'node:module'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
const [candidate='src/cast/cast.ts',previous,...omitted]=process.argv.slice(2)
const sets={
  diver:'light1 light2 light3 heavy heal chain use rise dodge accord sluice',
  ora:'sweep strike thrust call rage rise kneel accord farewell',
  thrall:'cut lunge',
  warden:'strike bash torn',
  smith:'strike bash cut lunge',
  pike:'sweep thrust',
  cantor:'sweep thrust call'
}

let samples=0
function execute(path){
 const move=Function(stripTypeScriptTypes(readFileSync(path,'utf8'))+'\nreturn castPose')()
 const digest=createHash('sha256')
 let total=0
 for(const [kind,moves] of Object.entries(sets)){
  const bodies={},history={}
  const w={
    tick:0,
    body(index){return bodies[index]??={
      place(x,y,z){this.position={x,y,z}},
      turn(x,y,z,w){this.rotation={x,y,z,w}}
    }},
    value(key){return history[key]??-9999},
    set(key,v){history[key]=v}
  }
  for(const action of ('idle move '+moves+' hurt broken dead').split(' ')) {
   if(omitted.includes(action)) continue
   for(let i=0;i<195;i++){
    const t=(i%65)/64,phase=i>=65?2:1,heading=i/61
    w.tick+=1
    const a=move(w,{id:1000,kind,x:1,y:3,z:-8,yaw:heading,vx:Math.sin(heading)*2.7,vz:3*Math.cos(.16*i),speed:3,gait:t*1.6,
       phase,lean:.34,action,t})
    digest.update(JSON.stringify([bodies,history,a]))
    total++
   }
  }
 }
 samples=total
 return digest.digest('hex')
}
const actual=execute(candidate)
if(previous) {
  assert.equal(actual,execute(previous),'Independent action changed')
  console.log(samples,'identical full poses, sockets and world fields',actual)
} else {
  console.log(samples,'full poses, sockets and world fields',actual)
}
