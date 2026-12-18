/**
 * Generate ordinary action logs by playing a local mirror of the editable
 * TypeScript rules. The controller reads the save fields, sees no future
 * frames and never writes to the rule state. A separate Auteur replay is
 * required for each result. This driver is an instrumented player.
 */
import fs from 'node:fs'
import path from 'node:path'
import {stripTypeScriptTypes} from 'node:module'

function compile(base) {
  const sources=fs.readdirSync(path.join(base,'rules')).filter(n=>n.endsWith('.ts')).sort()
  const ts=sources.map(n=>fs.readFileSync(path.join(base,'rules',n),'utf8')).join('\n')
  const js=stripTypeScriptTypes(ts)
  const callbacks={}
  const expose='return {Act,ACTIONS,ROSTER,FLOORS,WALLS,Mode,Story,LANDMARKS,loadTide,visible,blocked,groundAt,heightAt,deckAt,walkable,arenaReady,weaponContact,evaded,steel,haul,poseCast,socketHistory,throwWave,wavePhysics,gesture,moveBy,castGoal,beginCast,chainPhysics,follow,closestSteel,selectStrike,nearRing,advance,fracture,operate,callLantern,standing,startUse,cinema,U,separate,routeGoal,FEATURES,provoke,shieldMate,roundFont,approach,waveReaches,CALL_IMPACT,accept,startAction,takeBlow,guards,machinery}'
  const defs=Function('rule',js+'\n'+expose)((name,fn)=>callbacks[name]=fn)
  return [defs,...Object.values(callbacks)]
}
const v=(x,y,z)=>({x,y,z})
const original=(x,y,z,w)=>({x,y,z,w})
const identity=original(0,0,0,1)

class Part {
  constructor(id){ this.id=id; this.position=v(0,0,0); this.rotation=identity; this.moves=false }
  place(x,y,z){ this.next=v(x,y,z) }
  turn(x,y,z,w){ this.spin=original(x,y,z,w) }
  update(){
    if(this.next) {this.position=this.next; this.next=undefined}
    if(this.spin) {this.rotation=this.spin; this.spin=undefined}
  }
}

export class Driver {
  constructor(base) {
    this.base=base
    const [defs,tide]=compile(base)
    this.lib=defs
    this.tide=tide
    this.tick=0
    this.parts={}
    this.state=Object.create(null)
    this.pending=Object.create(null)
    this.camera={id:1,position:v(0,0,0),target:v(0,0,0),fov:53,look(from,to,angle=this.fov){
      if(!(angle>0 && angle<180)) throw Error('bad field of view '+angle)
      this.next=[from,to,angle]
    }}
    for(const line of fs.readFileSync(path.join(base,'scene.world'),'utf8').split(/\r?\n/)) {
      const match=line.match(/^(value|\d+)\.([a-z0-9_]+)\s+([^#]+)/)
      if(!match) continue
      const [,owner,field,val]=match
      if(owner==='value') this.state[field]=Number(val)
      else {
        const id=Number(owner)
        if(field==='body') this.parts[id] ||= new Part(id)
        if(!['position','target','rotation','shape'].includes(field)) continue
        const part=id===1?this.camera:this.parts[id]
        if(!part) continue
        const nums=val.trim().split(/\s+/).map(Number)
        if(field==='rotation') part.rotation=original(...nums)
        else if(field==='shape') {
          const type=val.trim().split(/\s+/)[0]
          part.shape={kind:type,size:v(...nums.slice(1)),radius:nums[1],length:nums[2]}
        } else part[field]=v(...nums)
      }
    }
    this.names=Object.keys(this.state)
    this.all=Object.values(this.parts)
    this.before={}
    this.pad={}
    this.outcome=undefined
    this.log=[]
    this.events=[]
    this.tones=[]
    this.inputs=Object.create(null)
    this.previous={}
    this.commands=0
    this.press=(k)=>!!this.pad[k]&&!this.before[k]
    this.down=(k)=>!!this.pad[k]
    this.actor={number:1, pressed:this.press,held:this.down,released:(k)=>!this.pad[k]&&!!this.before[k],
                value:(k)=>this.pad[k]||0,actions:[]}
    this.allowed=new Set(fs.readFileSync(path.join(base,'play.keys'),'utf8').split(/\r?\n/)
      .filter(s=>s && s[0]!=='#').map(row=>row.split(/\s+/)[1]))
  }
  player(){return this.actor}
  view(){return this.camera}
  value(k){
    if(!(k in this.state)) throw Error('undeclared '+k)
    return this.state[k]
  }
  set(k,v){
    if(!Number.isFinite(v) || !(k in this.state)) throw Error('bad '+k+'='+v)
    this.pending[k]=v
  }
  body(id){return this.parts[id]}
  effect(){}
  sound(name){ this.tones.push(name) }
  soundAt(name){ this.tones.push(name) }
  ambience(){}
  music(){}
  report(result,score){this.outcome={result,score}}
  step(action={}) {
    const changes=[]
    for(const name in this.pad) if(!action[name]) changes.push('-'+name)
    for(const [name,value] of Object.entries(action)){
      if(!this.allowed.has(name) || !value || !Number.isInteger(value)) throw Error('invalid input '+name+' '+value)
      if(value!==this.pad[name]) changes.push('+'+name+(value!==1?'='+value:''))
    }
    if(changes.length) {
      this.log.push([this.tick,1,...changes].join(' '))
      this.commands++
    }
    this.before=this.pad; this.pad=action
    this.actor.actions=Object.keys(action)
    this.tones.length=0
    this.tide(this)
    const s=this.state
    for(const [k,v] of Object.entries(this.pending)) s[k]=v
    this.pending=Object.create(null)
    for(const b of this.all) b.update()
    if(this.camera.next) {
      ;[this.camera.position,this.camera.target,this.camera.fov]=this.camera.next
      this.camera.next=undefined
    }
    this.tick++
  }
  hold(action,n) { for(let i=0;i<n;i++) this.step(action) }
  get status(){ return this.lib.loadTide(this) }
  save(file) {
    fs.writeFileSync(file,this.log.join('\n')+(this.log.length?'\n':''))
  }
}

export function asInput(file) {
  const frames={}
  for(const row of fs.readFileSync(file,'utf8').split('\n')) {
    if(!/^[0-9]+\s+1\s+/.test(row)) continue
    const [tick,seat,...actions]=row.split(/\s+/)
    frames[+tick]=actions
  }
  return (t,past)=>{
    if(!frames[t]) return past
    const held={...past}
    for(const word of frames[t]) {
      const [name,value]=word.slice(1).split('=')
      if(word[0]==='-') delete held[name]
      else if(word[0]==='+') held[name]=value?+value:1
    }
    return held
  }
}

if(import.meta.main) {
  const [dir='scratch/game/logic',file='takes/wake.log',ticks='420',snap='']=process.argv.slice(2)
  const d=new Driver(dir)
  const input=asInput(path.resolve(dir,file))
  console.time('replay')
  for(let i=0;i<+ticks;i++) d.step(input(i,d.pad))
  console.timeEnd('replay')
  console.log(d.tick,d.outcome,d.status.p,d.status.s)
  if(snap) fs.writeFileSync(snap,JSON.stringify(d.state,null,2))
}
