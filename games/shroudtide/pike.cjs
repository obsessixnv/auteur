// node games/shroudtide/pike.cjs path/to/generated-project
// Use a visual build to check the weapon, hand and boot poses as well.
const {readFileSync}=require("node:fs")
const {join}=require("node:path")
const {stripTypeScriptTypes}=require("node:module")
const script=stripTypeScriptTypes(readFileSync(join(process.argv[2],"rules/main.ts"),"utf8"))
new Function("rule","check",script+"\n;("+duels.toString()+")()")(
  ()=>{},require("node:assert/strict"))

function duels(){
  const blank=keys=>Object.fromEntries(keys.map(k=>[k,0]))
  const visual=typeof crewPose==="function"
  let tests=0,poses=0,travel=0,tipStep=0
  function trial({gap=2.4,delay=14,key="heavy",side=false,wall=false,edge=false,veteran=true}={}){
    // One level platform. The same attack can be repeated against an
    // ordinary sentry, or with only 42 cm to spare behind the veteran.
    const floor={x0:-20,x1:20,z0:edge?-.8:-20,z1:20,y0:0,y1:0}
    const solid=wall?[{x0:-5,x1:5,z0:-1,z1:-.8,h:4}]:[]
    const map={...maps[0],floors:[floor],walls:solid,fixtures:[],links:[],tools:[],rests:[],gates:[],
      spawnlist:[[0,0,0,1]],veterans:veteran?[0]:[]}
    const d={...blank(names),z:gap,hp:diverLife[0],started:1,breath:100,station:-1,link:-1,clock:1}
    const f={...blank(tags),mode:ADVANCE,hp:health[0],awake:331,yaw:pi}
    let input="",last="",fields={},next={},pose={},rotation={}
    const pad={held:k=>k===input,pressed:k=>k===input&&k!==last,value:()=>0}
    const world={view:()=>({look(){}}),value:k=>fields[k]||0,set:(k,v)=>next[k]=v,
      body:id=>({place:(x,y,z)=>pose[id]=pt(x,y,z),rotation:rotation[id],
        turn:(x,y,z,w)=>rotation[id]={x,y,z,w}})}
    const g={d,world,map,enemy:[f],solid,pad,cues:[]}
    let response=-1,back=0,miss=-1,hurt=-1,tip,high=0,strikes=0
    for(let n=-delay;n<88;n++){
      input=n<0?(side?"east":""):n===0?key:key==="light"&&n<=58?"light":key==="chain"&&n===42?"heavy":""
      const old=pt(f.x,f.y,f.z),held=d.freeze
      // Probe the committed jab with the diver a centimetre either side
      // of the reach limit. Leave the continuous trial untouched.
      if(f.retreat&&f.age===blows[0].impact-1){
        for(const extra of [-.01,.01]){
          const at=offset(f,f.yaw,0,0,blows[0].reach+extra)
          const copy={...g,d:{...d,...at},enemy:[{...f,age:f.age+1}],cues:[]}
          swing(copy,0,0)
          check.equal(copy.d.wounds,Number(extra<0))
        }
      }
      g.cues=[]
      tickVoyage(g);projection(g)
      last=input
      if(f.retreat){
        if(response<0)response=n
        travel=Math.max(travel,planGap(f,old))
        back=Math.max(back,-f.z)
      }
      check.ok(canStand(g,f.x,f.z,radius(0),f.y))
      for(const c of g.cues){
        if(c.name==="miss")miss=n
        if(c.name==="hurt")hurt=n
        if(c.name==="gash")strikes++
      }
      if(visual&&!held&&veteran){
        next={}
        const point=crewPose(g,0).tip
        Object.assign(fields,next)
        if(tip)tipStep=Math.max(tipStep,length3(difference(tip,point)))
        tip=point
        if(f.guard)high=Math.max(high,tip.y)
        if(f.retreat){
          check.ok(length3(difference(pose[209],pose[216]))<.001)
          for(const j of [211,214])check.ok(Math.abs(length3(difference(pose[j],pose[j+1]))-.451)<.001)
          if(n===hurt)check.ok(planGap(tip,d)<.35)
          poses++
        }
      }
    }
    tests++
    return {d,f,miss,hurt,response,back,high,strikes}
  }
  check.deepEqual(maps.map(m=>m.veterans.length),[1,1,2,0])
  for(const gap of [2.15,2.3,2.4,2.65,2.9]){
    const a=trial({gap})
    check.deepEqual([a.response,a.miss,a.hurt],[8,25,40])
    check.ok(a.back>.8&&a.back<1.47&&a.f.hp===health[0]&&a.d.wounds===1)
    if(visual)check.ok(a.high>2.3)
  }
  for(const opt of [{veteran:false,delay:0},{delay:5},{delay:62},{delay:22,side:true},
                    {gap:2.1},{gap:3.59},{key:"light"},{key:"chain"},{wall:true},{edge:true}]){
    const a=trial(opt)
    check.ok(!a.f.hp&&!a.d.wounds,JSON.stringify(opt))
    check.equal(a.strikes,opt.key==="light"?3:1)
    if(opt.wall||opt.edge)check.ok(a.response===8&&a.back>.3&&a.back<.42)
  }
  // With the ordinary nine steps into a cut, 3.59 m connects and 3.60 m misses.
  const short=trial({gap:3.6})
  check.ok(short.miss===25&&short.f.hp===health[0])
  check.ok(travel>.08&&travel<.1)
  console.log(tests,"duels. Worst counter step",travel.toFixed(4),"m.")
  if(visual){
    check.ok(poses>300&&tipStep<.5)
    console.log(poses,"counter poses. Worst pike travel",tipStep.toFixed(4),"m.")
  }
}
