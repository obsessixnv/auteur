/** Spatial and encounter diagnostics using the recorded input, in the rule
 * mirror. These checks supplement independent native runs. They cannot see
 * textures, exported triangles, effects, or which frame reaches the display.
 */
import fs from 'node:fs'
import path from 'node:path'
import {Driver,asInput} from './driver.mjs'
import {project} from './view.mjs'

const [folder,name,output]=process.argv.slice(2)
if(!output) throw Error('usage: node audit.mjs PROJECT TAKE NEW_REPORT.json')
const take=JSON.parse(fs.readFileSync(path.join(folder,'auteur.json'))).cases[name]
const d=new Driver(folder)
const next=asInput(path.join(folder,take.inputs))
const {ACTIONS,ROSTER,blocked,Mode,deckAt,Act}=d.lib
const above=(a,h)=>({x:a.x,y:a.y+h,z:a.z})
const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z)
const horizontal=(a,b)=>Math.hypot(a.x-b.x,a.z-b.z)
const r=n=>Math.round(n*1000)/1000
const small=(p)=>[r(p.x),r(p.y),r(p.z)]
const values={ticks:take.ticks,label:'Instrumented controller mirror of editable rules',case:name,
  play:0,film:0,falling:0,guide:0,choose:0,retry:0,end:0,seconds:{},distance:0,walked:0,
  maxStep:0,chainInterval:0,camera:[],attacks:[],warnings:[],counts:{},cues:{},sequences:[]}
const add=(reason,frame)=>{
  const rows=values.counts
  if(!rows[reason]) rows[reason]={ticks:0,first:[],streak:1,longest:1}
  const row=rows[reason]
  if(row.last+1!==frame && row.first.length<10) row.first.push(frame)
  row.streak=row.last+1===frame?row.streak+1:1
  row.longest=Math.max(row.longest,row.streak)
  row.last=frame
  row.ticks++
}
function actor(i){
  const prefix='f'+i+'_',s=d.state
  return {x:s[prefix+'x'],y:s[prefix+'y'],z:s[prefix+'z'],hp:s[prefix+'hp'],act:s[prefix+'act'],
    t:s[prefix+'t'],index:i,info:ROSTER[i]}
}
const projection=q=>project(d.camera,q)
let lastScene=-1
let prev=actor(0)
let lastStruck=0,lastHit=0,lastSwing=-1
let previousEye,previousAim
values.angles={maxLocked:0,maxStep:0}
values.overhead={pictures:0,clipped:0}
for(let n=0;n<take.ticks;n++) {
  d.step(next(n,d.pad))
  const s=d.state,t=d.tick
  const p=actor(0)
  const mode=['film','play','falling','guide','choose','retry','end'][s.mode]
  values[mode]++
  for(const name of d.tones) values.cues[name]=(values.cues[name]||0)+1
  if(lastScene!==s.scene) {
    lastScene=s.scene
    values.sequences.push([t,lastScene])
  }
  if(s.mode===Mode.explore) {
    const eye=d.camera.position,head=above(p,1.58),chest=above(p,1.04)
    const crossing=p.act===Act.chain&&s.hook<0
    const goal=d.camera.target
    const pitch=Math.atan2(eye.y-goal.y,horizontal(eye,goal))*180/Math.PI
    if(s.aim) {
      if(pitch>50) add('lock_above_50_degrees',t)
      if(pitch>65) add('lock_above_65_degrees',t)
      if(pitch>values.angles.maxLocked) {
        values.angles.maxLocked=r(pitch)
        values.angles.steepest=t
      }
    } else if(!crossing && pitch>65 && s.pitch<.7) add('automatic_tilt_above_65_degrees',t)
    if(previousEye && !crossing && !previousAim.crossing) {
      const step=distance(eye,previousEye)
      if(step>values.angles.maxStep) {
        values.angles.maxStep=r(step)
        values.angles.sharpest=t
      }
      if(step>.55) add('camera_moved_over_55cm',t)
      if(Math.abs(pitch-previousAim.pitch)>9) add('camera_pitched_over_9_degrees',t)
    }
    previousEye=eye
    previousAim={pitch,crossing}
    const step=distance(prev,p)
    if(step>0 && step<.75) {
      values.distance+=step
      if(!crossing) {
        values.walked+=step
        values.maxStep=Math.max(values.maxStep,step)
      }
    }
    const subject=projection(chest)
    if(blocked({s},eye,chest,.04)<1) {
      add('chest_hidden_by_solids',t)
      if(values.camera.length<15) values.camera.push([t,small(eye),small(chest)])
    }
    if(blocked({s},eye,head,.04)<1) add('head_hidden_by_solids',t)
    if(!subject.visible) add('chest_outside_frame',t)
    if(distance(eye,chest)<.65) add('camera_closer_than_65cm',t)
    if(eye.y<p.y+.05) add('camera_below_foot_plane',t)
    if(crossing) values.chainInterval++
    else if(deckAt(p.x,p.y,p.z,.21)<0) add('off_floor',t)
    if(s.aim) {
      const f=actor(s.aim)
      const mark=above(f,f.info.height*.65),enemy=projection(mark)
      if(!enemy.visible) add('locked_foe_outside_frame',t)
      if(f.info.kind==='ora' && f.act===Act.strike && d.body(64).position.y>0) {
        // Check the position of the red attack tell, independently of
        // the lock marker at her chest. Allow a 10 px edge at 360p.
        const tip=projection(d.body(64).position)
        const record=values.overhead
        record.pictures++
        const room=Math.min(tip.x,640-tip.x,tip.y,360-tip.y)
        if(record.margin===undefined || room<record.margin) {
          record.margin=r(room)
          record.closest=t
        }
        if(!tip.visible || room<10) {
          record.clipped++
          add('overhead_tell_clipped',t)
        }
      }
      if(horizontal(p,f)<3.63 && Math.abs(enemy.x-subject.x)<35 && Math.abs(enemy.y-subject.y)<47)
        add('near_overlapping_centres',t)
    }
    if(lastStruck!==s.struck || lastHit!==s.light_hits+s.heavy_hits) {
      const incoming=lastStruck!==s.struck
      const f=actor(s.last_foe),fc=above(f,f.info.height*.61)
      const contact=projection(fc)
      const clear=blocked({s},chest,fc,.022)>=1
      const event={tick:t,action:incoming?'incoming':'outgoing',foe:f.index,range:r(horizontal(p,f)),
        height:r(f.y-p.y),hero_act:ACTIONS[p.act].name,enemy_act:ACTIONS[f.act].name,on_screen:contact.visible,
        separated:Math.abs(contact.x-subject.x)>30,clear}
      values.attacks.push(event)
      if(!clear || !contact.visible || Math.abs(f.y-p.y)>1.65) values.warnings.push(event)
    }
    lastHit=s.light_hits+s.heavy_hits
    lastStruck=s.struck
  }
  if(s.mode!==Mode.explore) previousEye=undefined
  prev=p
}
for(const k of ['play','film','falling','guide','choose','retry','end']) values.seconds[k]=r(values[k]/60)
for(const k of ['distance','walked','maxStep']) values[k]=r(values[k])
values.outcome=d.outcome
fs.writeFileSync(output,JSON.stringify(values,null,2)+'\n')
console.log(JSON.stringify({...values,attacks:values.attacks.length,cues:undefined,camera:undefined,sequences:undefined}))
