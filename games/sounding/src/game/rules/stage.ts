/** Pose sampling and effects. The rendered sockets are the collision data.
 * Sleeping guards keep their last full rig until they can be seen up close.
 */
function poseCast(g:Tide,force:boolean=false) {
  const {w,s,p}=g
  for(const f of g.actors) {
    const keeper=boss(f)
    if(!force && f.i>0 && !(keeper && s.phase)) {
      if(f.act===Act.dead && w.value('f'+f.i+'_t')>=f.total) continue
      if(!f.alert && f.act!==Act.dead && gap(p,f)>16) continue
    }
    const role=f.info.kind
    let action=ACTIONS[f.act].name
    let t=fraction(f)
    if(keeper && !s.phase) { action='rise'; t=0 }
    if(f.act===Act.chain) t=unit(chainTime(g)/56)
    if(f.i===0 && s.choice && s.mode===Mode.film && s.age>0 && s.age<=HANDS) {
      action='sluice'
      t=sluiceTime(s)
    }
    if((keeper || (f.i===0 && s.choice===2)) && portrait(s)) {
      action=s.choice===2?'accord':'farewell'
      t=unit((s.age-1-HANDS)/(SHORE-HANDS-1))
    }
    f.posed=f.act
    const target=f.act===Act.chain?castGoal(g):undefined
    const speed=Math.sqrt(f.vx*f.vx+f.vz*f.vz)
    const frame=castPose(w,{id:f.info.id,kind:role,x:f.x,y:f.y,z:f.z,yaw:f.yaw,
           vx:f.vx,vz:f.vz,gait:f.gait,action,t,phase:s.phase>=2?2:1,lean:f.lean,
           speed,gaitScale:castStrideScale(role,speed,lateralMotion(f)),target,
           ground:(x:number,z:number)=>groundAt(f,x,z)})
    f.frame=frame
  }
}

function socketHistory(g:Tide) {
  for(const f of g.actors) {
    if(!f.frame) continue
    f.ga=f.frame.grip.x; f.gb=f.frame.grip.y; f.gc=f.frame.grip.z
    f.ta=f.frame.tip.x; f.tb=f.frame.tip.y; f.tc=f.frame.tip.z
  }
}
function atPoint(b:Body,p?:Vec3) {
  if(p) b.place(p.x,p.y,p.z)
  else if(b.position.y>-32) b.place(0,-35,0)
}

function ribbon(g:Tide,f:Fighter|undefined,base:number,previous:number) {
  const spec=f?ACTIONS[f.act]:undefined
  const t=f?fraction(f):0
  if(!f||!f.frame||!f.hp||!spec||!spec.open||t<spec.open-.055||t>spec.close+.049) {
    if(previous>0) for(let i=0;i<6;i++) atPoint(g.w.body(base+i)!)
    return 0
  }
  const tip=f.frame.tip
  atPoint(g.w.body(base)!,tip)
  let begin=tip
  for(let i=1;i<6;i++) {
    const last=g.w.body(base+i-1)!.position
    const q=previous>0 && gap(last,begin)<1.86?last:begin
    atPoint(g.w.body(base+i)!,q)
    begin=q
  }
  return .54
}

function drawBreaker(g:Tide) {
  const {w,s}=g
  if(!s.wave && !s.ring) return
  const origin=point(s.wx,s.wy,s.wz)
  const radius=s.wave*WAVE_SPEED
  for(let i=0;i<40;i++) {
    const theta=i*TAU_TIDE/40
    const world=offset(origin,theta,radius+.046*Math.sin(i*1.7+s.wave*.078),0,.054*Math.cos(i*2.7+s.wave*.13))
    const show=s.wave && waveReaches(g,origin,world)
    atPoint(w.body(200+i)!,show?world:undefined)
    if(show && (i+s.wave*6)%20===0)
      emit(g,'spray',world,offset(point(0,.68,0),theta,.43))
  }
  const end=waveLimit(g)+1
  s.ring=s.wave?.664*(1-spanTime(s.wave,end-29,end)):0
}

function particles(g:Tide) {
  const {w,s,p,ora}=g
  const playing=s.mode===Mode.explore
  const active=playing && live(g,s.aim)?g.actors[s.aim]:undefined
  const eye=g.eye
  let mark:Vec3|undefined,halo:Vec3|undefined
  if(active && s.lost<2) {
    const target=active.frame?active.frame.chest:chest(active)
    mark=midway(target,eye,Math.min(.33,(active.info.radius+.41)/Math.max(1,gap(target,eye))))
  }
  const lock=w.body(60)!,handle=w.body(61)!
  atPoint(lock,mark)
  if(mark) orientAlong(lock,mark,eye)
  const ring=facingRing(g)
  if(playing && ring && p.act!==Act.chain)
    halo=ring===-1?LANDMARKS.ring_e:LANDMARKS.ring_w
  if(playing) for(const f of g.actors) {
    if(f.act!==Act.call || f.t>=CALL_IMPACT || !f.frame || !f.hp) continue
    halo=f.frame.offhand
    if(f.t%11===0) emit(g,'sparks',halo)
  }
  atPoint(handle,halo)
  if(halo) orientAlong(handle,halo,eye)
  let enemy:Fighter|undefined
  let closest=14
  s.danger=0
  for(const f of g.actors) {
    if(!f.i || !f.hp || !f.frame || !arming(f)) continue
    const d=dist2(p,f)
    if(d>closest) continue
    const t=fraction(f)
    if(t<ACTIONS[f.act].close && Math.abs(radians(bearing(p,f)-s.yaw))>1.12)
      s.danger=.72+.27*Math.sin(w.tick*.17)
    if(f.act===Act.call) continue
    closest=d
    enemy=f
  }
  const shine=enemy && fraction(enemy)<ACTIONS[enemy.act].open &&
    fraction(enemy)>ACTIONS[enemy.act].open-.186
  const glint=w.body(64)!,edge=shine&&enemy&&enemy.frame?enemy.frame.tip:undefined
  atPoint(glint,edge)
  if(edge) orientAlong(glint,edge,eye)
  atPoint(w.body(62)!,s.flash>0 && p.frame?p.frame.offhand:undefined)
  atPoint(w.body(63)!,halo)
  s.blade=ribbon(g,playing?p:undefined,70,s.blade)
  s.trail=ribbon(g,playing?enemy:undefined,80,s.trail)
  drawChain(g)
  drawBreaker(g)
  // Keep the salt-and-brass silhouette legible on the lee side.
  // This is a soft moving fill, following the view side of the mantle.
  const key=w.body(65)!
  const lit=gap(p,eye)<9 || (s.mode===Mode.film && s.scene===Story.wake)
  atPoint(key,lit?offset(eye,bearing(eye,g.lookAt),-1.08,-.29,1.82):undefined)
  atPoint(w.body(66)!,portrait(s) && s.choice===2?offset(p,p.yaw,.714,.84,2.29):undefined)
  weather(g)
}

function weather(g:Tide) {
  const {s,w,p}=g
  const side=w.tick%2?1:-1
  const r=Math.sin(w.tick*.743)
  if((s.zone===2 || s.zone===1 || s.scene===Story.lookout) && w.tick%13===2) {
    const beach=p.z<89 && s.scene!==Story.lookout
    emit(g,'spray',point((beach?15.2:5.7)*side,beach?-.03:-.35,beach?77+r*5:97+6*r),
         point(-side*.65,1.76,.11))
  }
  if(s.zone===2 && w.tick%35===3)
    emit(g,'spray',point(side*7.92,.46,63.05),point(-side*.35,.7,.21))
  if(s.zone===5 && w.tick%27===4) {
    const [x,y,z]=FEATURES.furnaces[side>0?1:0]
    emit(g,'sparks',point(x+.69,y+.3,z),point(.29,.83,.09))
  }
  if(s.zone===5 && w.tick%11===4) {
    const [x,y,z]=FEATURES.pourers[side>0?1:0]
    emit(g,'sparks',point(x+2.32,y-.29,z),point(.38,1.08,-side*.29))
  }
  if(g.sector==='cloister' && w.tick%11===5)
    emit(g,'spray',point(side>0?34.05:57.95,10.3,r<0?-14.5:-23.5),point(side*.47,.93,r*.24))
  if((s.zone===7||s.zone===8) && dist2(p,LANDMARKS.land_e)<18 && w.tick%9===1)
    emit(g,'spray',point(7.5,6.9,-8+r*2),point(.19,1.98,.12))
  if(s.flood>.63 && w.tick%7===1)
    emit(g,'spray',point(side*12.2,23.18,r>0?-47:-57),point(-side*1.1,1.52,.23*r))
  if(w.tick%47===2) {
    for(const light of [LANDMARKS.rest,LANDMARKS.high])
      if(dist2(p,light)<17) emit(g,'sparks',above(light,1.41),point(.11,.41,-.04))
  }
}

function wetFeet(g:Tide,f:Fighter) {
  return f.y<.14 || (f.y>22 && g.s.flood>.4 && f.z< -39) || (f.x>=32 && f.y===4)
}

function footsteps(g:Tide) {
  for(const f of g.actors) {
    if(!f.step||!f.hp||!ready(f) || (f.i && gap(g.p,f)>8.1)) continue
    const stride=1.16*[1,.96,1.12,1.095,1.465][f.info.role]
    const right=Math.floor(f.gait/stride)%2
    const contact=offset(f,f.yaw,.24,right?.13:-.13,.06)
    const wet=wetFeet(g,f)
    cue(g,wet?right?'wetstep':'wetstep2':right?'step':'step2',contact,f.i?(boss(f)?.94:.71):.82)
    if(wet) emit(g,'spray',contact,point(-f.vx*.085,.42,-f.vz*.085))
  }
}

const SOUNDTRACK=['','shore','keep','forge','ora','deluge','elegy']
const AIR=['','sea','hall','storm']
function scoreTrack(g:Tide) {
  const {s}=g
  if(s.phase===3 || s.mode===Mode.end) return 6
  if(s.phase===2) return 5
  if(s.phase===1) return 4
  if(s.zone===5) return 3
  if(s.zone===3||s.zone===4||s.zone===6||s.zone===11) return 2
  return 1
}
function soundscape(g:Tide) {
  const {s,w}=g
  const next=scoreTrack(g)
  const room=s.phase===2 || s.sluice>.15?3:
    (s.zone===3||s.zone===5||s.zone===6||s.zone>=11||s.phase)?2:1
  const quiet=s.mode===Mode.guide||s.mode===Mode.retry
  const level=quiet?.38:s.mode===Mode.film?.83:s.phase?.95:.76
  if(!s.music) s.music=next
  if(!s.room) s.room=room
  const before=s.volume,wind=s.air
  s.volume=toward(s.volume,next===s.music?level:0,next===s.music?.023:.043)
  s.air=toward(s.air,room===s.room?(quiet?.42:.76):0,.045)
  if(s.volume===0) s.music=next
  if(s.air===0) s.room=room
  if(s.volume!==before || !w.tick) w.music(SOUNDTRACK[s.music],s.volume)
  if(s.air!==wind || !w.tick) w.ambience(AIR[s.room],s.air)
  if(!quiet && s.room===2 && w.tick%229===119)
    cue(g,'drip',offset(g.p,w.tick*.024,3.8,0,.32),.75)
  if(!quiet && s.zone===5 && w.tick%311===197) cue(g,'hiss',LANDMARKS.forge,.74)
}

function ui(g:Tide,key:string,value:number) {
  const field='ui_'+key
  if(g.w.value(field)!==value) g.w.set(field,value)
}
function overlay(g:Tide) {
  const {s,p,ora}=g
  const play=s.mode===Mode.explore
  const guide=s.mode===Mode.guide
  const fight=play && (s.phase===1||s.phase===2)
  const foe=s.aim||((s.focus_time && live(g,s.last_foe))?s.last_foe:0)
  const subject=fight?ora:g.actors[foe]
  const band=play && !!foe && !fight && !boss(subject) && near(p,subject,17.5)
  const alert=(play||s.mode===Mode.falling||s.mode===Mode.retry) && s.notice_time>0
  ui(g,'play',Number(play))
  ui(g,'pause',Number(guide))
  ui(g,'title',guide?0:g.title)
  ui(g,'hp',p.hp/p.info.maxhp)
  ui(g,'stamina',s.stamina/100)
  ui(g,'bottles',s.bottles)
  ui(g,'harpoon',unit(1-s.cool/93))
  ui(g,'boon',s.boon)
  ui(g,'boss',Number(fight))
  ui(g,'bosshp',ora.hp/ora.info.maxhp)
  ui(g,'lock',Number(band))
  const enemyName=subject.info.kind==='smith'?4:subject.info.kind==='cantor'?5:subject.info.role
  ui(g,'enemy',fight||band?enemyName:0)
  ui(g,'enemyhp',subject.hp/subject.info.maxhp)
  ui(g,'posture',subject.info.posture?subject.poise/subject.info.posture:0)
  ui(g,'hurt',play?unit(s.pain/25):0)
  ui(g,'danger',play?s.danger:0)
  ui(g,'quest',play?g.quest:0)
  ui(g,'cinema',guide?0:g.bars)
  ui(g,'alert',alert?s.notice:0)
  ui(g,'zone',play && !alert && !s.aim && s.area_time>0?s.zone:0)
  ui(g,'hint',guide||(play && (crossing(g)||p.act===Act.use))?0:g.hint)
  ui(g,'caption',guide?0:g.caption)
  ui(g,'shade',guide?0:g.shade)
  ui(g,'end',s.mode===Mode.end?s.choice:0)
}
