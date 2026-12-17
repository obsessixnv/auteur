// Input planner for the logic export only. Append this file to the compiled
// rules. It selects ordinary stick, trigger and button events for the next
// tick. Auteur replays the output separately and decides the actual result.
const fs=require("node:fs")
var dive
function rule(name,fn){if(name!=="dive")throw Error(name);dive=fn}
function readChapter(chapter){
  const text=fs.readFileSync(maps[chapter].world,"utf8")
  const fields=text.split("\n").filter(l=>l.startsWith("value."))
  return Object.fromEntries(fields.map(l=>{
    const [key,value]=l.slice(6).split(" ")
    return [key,Number(value)]
  }))
}
const carried=fs.readFileSync("game.levels","utf8").split("\n")
  .filter(l=>l.startsWith("carry ")).map(l=>l.slice(6))
const origins=maps.map((_,k)=>readChapter(k))
const variant=process.argv[2]||"sever"
const choice=variant==="bind"?"use":"light"
const slow=process.argv.includes("--walk")
const mute=process.argv.includes("--quiet")
const endOnly=process.argv.includes("--skip")
let values={...origins[0]},last={},input={},lines=[],events=[],total=0
let outcome="",score=0,delta={},state
const pad={
  held:k=>!!input[k],
  pressed:k=>!!input[k]&&!last[k],
  released:k=>!input[k]&&!!last[k],
  value:k=>input[k]||0
}
const view={position:pt(0,0,0),target:pt(0,0,-1),
  look(a,b){this.position=a;this.target=b}}
const play={
  tick:0, view:()=>view,player:()=>pad,
  value(k){if(!(k in values))throw Error("missing "+k);return values[k]},
  set(k,v){
    if(!Number.isFinite(v))throw Error("bad number "+k)
    if(!(k in values))throw Error("missing key "+k)
    delta[k]=v
  },
  report(k,x){outcome=k;score=x}
}
function refresh(){state=readDeck(play)}
function brief(){
  const p=state.d,f=state.enemy
  return [total,state.map.level,+p.x.toFixed(2),+p.z.toFixed(2),
    p.hp,p.action,p.age,p.lock,p.film,"foes",...f.map((a,i)=>a.hp?
      i+"="+a.hp+"@"+planGap(p,a).toFixed(1)+"/"+a.mode+":"+a.age:"").filter(Boolean)]
}
const marks=[]
function mark(what){
  if(!mute)console.log(total,state.map.level,what, +state.d.x.toFixed(2),+state.d.z.toFixed(2),
     "life",state.d.hp,"killed",state.d.slain,"casts",state.d.hooks)
  marks.push([total,state.map.level,what])
}
function trace(){
  const d=state.d
  events.push([total,d.chapter,d.hp,d.flags,d.phase,d.slain,d.action,d.escapes,d.hooks,d.attempts,
    d.crossed,d.paralysed,d.film,d.choice,Number(d.x.toFixed(3)),Number(d.z.toFixed(3))])
}
function step(held={}){
  if(total>=120000)throw Error("input budget")
  const changes=[]
  input={}
  for(const k of Object.keys(held)){
    const v=Math.round(held[k])
    if(v)input[k]=v
  }
  for(const k of new Set([...Object.keys(input),...Object.keys(last)])){
    if(input[k]===last[k])continue
    changes.push(input[k]?"+"+k+(input[k]===1?"":"="+input[k]):"-"+k)
  }
  if(changes.length)lines.push(total+" 1 "+changes.join(" "))
  const prev=state.d
  delta={};dive(play)
  Object.assign(values,delta)
  last=input;++total;++play.tick
  if(values.departure){
    const fields={...origins[values.chapter+1]}
    for(const k of carried)fields[k]=values[k]
    values=fields;play.tick=0
  }
  refresh()
  const d=state.d
  if(d.film&&d.film!==prev.film)mark("scene "+d.film)
  if(d.action!==prev.action&&[FALL,RISE,FLY,DRAUGHT].includes(d.action))mark(motions[d.action])
  if(d.slain!==prev.slain)mark("defeated")
  if(d.flags!==prev.flags)mark("key "+d.flags)
  if(d.checkpoint)mark("checkpoint")
  if(d.paralysed!==prev.paralysed)mark("interrupted")
  if(d.escapes!==prev.escapes)mark("clean")
  if(total%60===0||d.win)trace()
}
function hold(n,keys={}){for(let j=0;j<n;j++)step(keys)}
function filmed(){
  while(state.d.film)step(endOnly&&!last.enter?{enter:1}:{})
}
function calm(){
  for(let i=0;i<270;i++){
    const d=state.d
    if(d.action===FREE&&d.freeze===0&&d.queue_left===0)return
    if(d.film)filmed()
    else step()
  }
  throw Error("cannot rest")
}
function moveTo(goal,run=false,face=true){
  const d=state.d
  const heading=bearing(d,goal)
  const turn=wrapAngle(heading-d.azimuth)
  const look=d.lock<0&&face?bounded(Math.round(-turn/.00281),-21,21):0
  const a=turn+look*.00281
  const gain=bounded(planGap(d,goal)*1.45,.31,1)
  return {pan:look,walk:-1000*Math.cos(a)*gain,strafe:-1000*Math.sin(a)*gain,run:run?1:0}
}
function context(i){
  const d=state.d,f=state.enemy[i],role=state.map.spawnlist[i][0]
  return {d,f,gap:planGap(d,f),role,boss:role===3}
}
function nearby(range=7){
  const d=state.d
  let nearest=range,found=-1
  for(let i=0;i<state.enemy.length;i++){
    const {f,gap,role}=context(i)
    if(!f.hp||gap>=nearest||!readyFoe(state,i,range)||!connected(state,d,f))continue
    if(f.awake||gap<6.2||role===3){
      found=i;nearest=gap
    }
  }
  return found
}
function danger(){
  const d=state.d
  for(const f of state.enemy){
    if(f.mode!==ATTACK&&f.mode!==CHANT)continue
    const card=blows[f.stroke],left=card.impact-f.age
    const gap=planGap(f,d)
    if(left<=10&&left>=3&&gap<=card.reach+1.3)return true
    if(f.stroke===4&&d.phase===2&&left< -6&&left>= -42){
      const distance=gap-(1+(-left-8)*.41)
      if(distance>.91&&distance<3.36)return true
    }
  }
  return false
}
function fight(i){
  const {d,f,role,gap,boss}=context(i)
  if(d.film)return {}
  if(d.action===FALL)throw Error("defeat")
  if(d.action===REEL||d.action===EVADE||d.action===FLY||d.action===HAUL||d.action===CAST||
    d.action===DRAUGHT||d.action===KNEEL||d.action===SEARCH||d.action===RISE)return {}
  const inside=d.lock===i
  const canAct=d.action===FREE||d.action===CUT&&d.age>=d.span-8||d.action===BACK&&d.age>=d.span-8
  const face=!inside&&d.lock<0&&gap<15&&readyFoe(state,i,19)
  let cmd={}
  if(!inside&&d.lock>=0&&!last.lock)cmd.lock=1
  if(face){
    const diff=wrapAngle(bearing(d,f)-d.azimuth)
    if(Math.abs(diff)<1.17&&selectFoe(state,d.azimuth,20,2.38)===i&&!last.lock)cmd.lock=1
    else cmd.pan=bounded(Math.round(-diff/.00281),-32,32)
  }
  const action=f.mode===ATTACK||f.mode===CHANT
  const to=action?blows[f.stroke].impact-f.age:999
  if(!canAct)return cmd
  if(danger()&&d.breath>=17&&!last.evade)return {...cmd,strafe:1000,evade:1}
  if(!d.heat&&d.breath>=19&&gap<13.7&&inside&&
    (role===1&&f.shield||role===2&&gap>3||boss&&f.mode===CHANT&&to>=19)&&!last.chain)
    return {...cmd,chain:1}
  if(d.hp<55&&d.flasks&&d.action===FREE&&!last.drink&&(!action&&gap>5||f.stagger>85))return {...cmd,drink:1}
  const range=boss?3.13:role===1?2.54:2.33
  if(gap>range){
    return {...moveTo(f,!slow&&gap>6&&d.breath>43,!face),...cmd}
  }
  if((action&&to>=-1&&to<25)||d.breath<(boss?22:14))return cmd
  const heavy=f.broken>31||f.stagger>42||role===1&&f.shield||role===0&&f.hp>76&&!action
  if(d.action===FREE&&heavy&&d.breath>=32&&!last.heavy&&to>36)return {...cmd,heavy:1}
  if(d.breath>=14)return {...cmd,light:1}
  return cmd
}
function battle(i){
  const start=total
  mark("engage "+i)
  while(state.enemy[i].hp){
    if(total-start>12000)throw Error("battle timeout "+i)
    if(state.d.film){filmed();continue}
    const other=nearby(3.1)
    step(fight(other>=0&&planGap(state.d,state.enemy[i])>3.5?other:i))
  }
}
function go(x,z,options={}){
  const origin=total
  const goal=pt(x,0,z)
  const {tolerance=.66,pass=false}=options
  for(;;){
    if(total-origin>3200)throw Error("stuck approaching "+x+","+z)
    const d=state.d
    if(d.film){filmed();continue}
    if(d.action===FALL)throw Error("fell on the road")
    if(d.action!==FREE&&!([CUT,BACK].includes(d.action))){step();continue}
    const i=nearby(6.7)
    if(!pass&&i>=0){battle(i);continue}
    const gap=planGap(d,goal)
    if(gap<=tolerance)break
    if(d.lock>=0){step(last.lock?{}:{lock:1});continue}
    if(d.hp<71&&d.flasks&&d.action===FREE&&!last.drink){step({drink:1});continue}
    step(moveTo(goal,!slow&&gap>=4&&d.breath>52))
  }
}
function dispatch(k){
  if(typeof k==="number"){
    const f=state.enemy[k]
    if(f.hp)battle(k)
    return
  }
  if(Array.isArray(k)){go(k[0],k[1]);return}
  if(k==="cast"){
    calm()
    const previous=state.d.crossed
    const ring=findRing(state)
    if(ring<0)throw Error("missing landing")
    const goal=moor(state,ring)
    for(let i=0;i<138;i++){
      const d=state.d
      if(d.crossed>previous)return
      const diff=wrapAngle(bearing(d,goal)-d.azimuth)
      if(d.lock>=0)step(last.lock?{}:{lock:1})
      else if(Math.abs(diff)>.024)step({pan:bounded(Math.round(-diff/.00281),-19,19)})
      else if(d.action===FREE&&!last.chain)step({chain:1})
      else step()
    }
    throw Error("gap")
  }
  if(k==="use"||k==="next"||k==="rest"){
    calm()
    const d=state.d
    const mode=d.prompt
    if((k==="use"&&!(mode>=3&&mode<=6))||(k==="next"&&mode!==8)||(k==="rest"&&mode!==1))
       throw Error("unavailable "+k+" with prompt "+mode)
    step({use:1})
    if(k==="next"){
      if(d.chapter===state.d.chapter)throw Error("exit failed")
      filmed()
    }else calm()
    return
  }
  throw Error(k)
}
function route(){
  hold(76);step({enter:1});filmed()
  if(variant==="fall"){
    go(0,-23,{pass:true})
    hold(1240)
    if(!state.d.attempts||!state.d.hp)throw Error("missing recovery")
    return
  }
  const path=[
    [[0,-23],0,[-3,-51],1,[-4,-43],"rest",[0,-59.2],"cast",[0,-81],2,[0,-103],3,
      [0,-116],[5,-119],4,[7,-127],5,[15,-127],[31,-127],6,[37,-125],"use",
      [32,-126],[14,-126],[0,-126],[-10,-129],"rest",[0,-130],[-1,-148],7,
      [0,-167],9,8,[6.8,-172],"use",[0,-177],[0,-198],"next"],
    [[0,-23],0,[6,-24],"rest",[-7,-26],[-23,-33],1,[-27,-40],[-27,-58],2,[-30,-63],3,
      [-32,-72],[-35,-81],4,[-32,-86],[-24.4,-86],"cast",[-4,-86],6,5,[2.4,-73],"use",
      [7,-83],[16,-85],7,[20,-75],"rest",[21,-89],[37,-88],[37,-68],8,[40,-54],9,
      [41,-53],"use",[39,-64],[37,-90],[14,-90],[13,-100],[12,-113],10,[12,-127],
      12,13,11,[12,-144],"use",[12,-159],"next"],
    [[0,-25],0,[15,-34],1,[20,-38],[20,-55],"cast",[20,-76],5,[25,-74],"use",
     [18,-77],[19,-94],6,[19,-113],10,[16,-124],[-6,-125],9,[-19,-125],11,
     [-24,-121],"use",[-17,-119],[-18,-106],[-19,-86],4,3,[-27,-82],"use",
     [-18,-80],[-18,-64],2,[-20,-36],[0,-34],[2,-60],7,[3,-72],[-2,-91],8,
     [0,-111],[-7,-127],"rest",[0,-130],[0,-150],[0,-157],12,13,14,[0,-170],"use",
     [0,-183],"next"],
    [[2,-10],"rest",[0,-18],[0,-35],[0,-38],0]
  ]
  for(const leg of path){
    for(const command of leg)dispatch(command)
  }
  filmed()
  if(!state.d.decision)throw Error("no choice")
  step({[choice]:1});filmed();hold(136)
  if(outcome!=="won")throw Error("no ending")
}
function write(label){
  const metadata={variant,ticks:total,outcome,score,marks}
  fs.writeFileSync(label+".log","# ticks "+total+"\n"+lines.join("\n")+"\n")
  fs.writeFileSync(label+".json",JSON.stringify(metadata,null,1)+"\n")
  fs.writeFileSync(label+".tsv",events.map(row=>row.join("\t")).join("\n")+"\n")
}
refresh();trace()
try{
  route();write(variant)
  console.log(variant,total,outcome,score,...events.at(-1))
}catch(err){
  console.error(...brief());write(variant+"-failed")
  throw err
}
