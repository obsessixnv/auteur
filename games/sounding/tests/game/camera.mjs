/** Deterministic stress fixture. Position the diver on a stratified grid of
 * legal floors with the gates open, orbit through all the normal and limit
 * pitches, and check the nominal projection and solid intersections.
 * This is independent of playthroughs and creates no playable log.
 */
import fs from 'node:fs'
import {Driver} from './driver.mjs'
import {project} from './view.mjs'

const [folder='project',output]=process.argv.slice(2)
const d=new Driver(folder)
const {FLOORS,follow,blocked,Mode,walkable,heightAt,deckAt}=d.lib
const g=d.status
const {p,s}=g
s.mode=Mode.explore
s.gate=1;s.draw=1;s.entrance=0
const result={description:'Contrived free camera sweeps',floors:0,locations:0,views:0,counts:{},examples:{}}
const r=x=>Math.round(x*100)/100
const v=p=>[r(p.x),r(p.y),r(p.z)]
const note=(key,projection)=>{
  result.counts[key]=(result.counts[key]||0)+1
  const records=result.examples[key]||=[]
  if(records.length<12) records.push({p:v(p),yaw:r(s.yaw),pitch:s.pitch,eye:v(g.eye),projection})
}
for(const f of FLOORS) {
  result.floors++
  const grid=(a,b)=>[a+.48,a+.9,(3*a+b)*.25,(a+b)*.5,(a+3*b)*.25,b-.9,b-.48]
  for(const x of grid(f[0],f[2])) for(const z of grid(f[1],f[3])) {
    p.y=heightAt(f,x,z)
    if(!walkable(g,p,x,z)) continue
    result.locations++
    for(let k=0;k<8;k++) for(const pitch of [-.91,-.36,.15,.65,1.15]) {
      s.side=.54;s.cam=3.47;s.camera_y=p.y+1.26
      s.yaw=k*Math.PI*.25;s.pitch=pitch
      follow(g)
      const core={x,y:p.y+1.04,z}
      const angle=Math.abs(pitch)>.9?'extreme_':''
      const camera={position:g.eye,target:g.lookAt,fov:53}
      const projection=project(camera,core)
      if(!projection.visible) note(angle+'outside_frame',projection)
      if(blocked(g,g.eye,core,.035)<1) note(angle+'hidden_chest',projection)
      if(Math.hypot(g.eye.x-x,g.eye.y-core.y,g.eye.z-z)<.65) note(angle+'too_close',projection)
      const deck=deckAt(g.eye.x,g.eye.y,g.eye.z,1.8)
      if(deck>=0 && g.eye.y-heightAt(FLOORS[deck],g.eye.x,g.eye.z)<.10) note(angle+'camera_below_deck',projection)
      result.views++
    }
  }
}
if(output) fs.writeFileSync(output,JSON.stringify(result,null,2)+'\n')
console.log(JSON.stringify({...result,examples:undefined}))
