// Run through bearings.py on a visual project. Isolate the prompts from
// rendering, using the published decks, enemy positions and panel values.
function rule(){}
const assert=require("node:assert/strict")
function stage(chapter){
  const source=require("node:path").join(process.argv[2],maps[chapter].world)
  const data=require("node:fs").readFileSync(source,"utf8")
  const fields=Object.fromEntries(data.split("\n").filter(s=>s.startsWith("value.")).map(s=>{
    const [key,value]=s.slice(6).split(" ")
    return [key,Number(value)]
  }))
  const mark={position:pt(0,-55,0),place(x,y,z){this.position=pt(x,y,z)},turn(){}}
  const pad={held:()=>false,pressed:()=>false}
  const g=readDeck({
    player:()=>pad,body:()=>mark,view:()=>({position:pt(0,0,0)}),
    value:k=>fields[k],set:(k,v)=>fields[k]=v
  })
  Object.assign(g.d,{started:1,film:0})
  function check(expected){
    instrumentsFrame(g)
    for(const [k,v] of Object.entries(expected))assert.equal(fields["ui_"+k],v,maps[chapter].name+" "+k)
  }
  return {g,d:g.d,f:g.enemy[0],check}
}

{
  const {g,d,f,check}=stage(0)
  g.pad.pressed=k=>k==="lock"
  faceKey(g)
  check({lock:0,notice:6})
  Object.assign(d,offset(f,0,0,0,-6))
  faceKey(g)
  check({lock:1,notice:0})
  faceKey(g)
  check({lock:0,notice:0})
  d.slain=1;f.hp=0
  check({hint:4})
}
for(let i=0;i<3;i++){
  const {g,d,check}=stage(i)
  for(const {a,b} of g.map.links)for(const [to,from] of [[a,b],[b,a]]){
    Object.assign(d,here(g.map,to),{crossed:1,end_x:to[0],end_z:to[1]})
    d.azimuth=bearing(d,here(g.map,from))+pi
    inspectNear(g)
    check({verb:0})
    d.azimuth-=pi
    inspectNear(g)
    check({verb:9})
  }
}
{
  const {d,check}=stage(2)
  d.z=-29
  check({hint:14})
}
for(const film of [3,4]){
  const {g,d,f,check}=stage(3)
  Object.assign(d,offset(f,0,0,0,-6),{film,elapsed:lengthOf[film]-1,phase:film-2})
  project(g)
  check({lock:2})
  assert.ok(lineCast(g))
  d.age=d.impact;takeLine(g)
  d.age+=d.chain_age;takeLine(g)
  check({notice:2})
  foeAct(f,CHANT)
  check({notice:0,hint:9})
  foeAct(f,DRAINED)
  check({notice:0,hint:10})
}
for(const choice of [1,2]){
  const {g,d,check}=stage(3)
  const film=choice+5
  Object.assign(d,{choice,film,elapsed:lengthOf[film]-1})
  let result
  g.world.report=k=>result=k
  project(g)
  assert.equal(result,"won")
  check({end:choice+1,lock:0,hint:0})
}
console.log("Lock, evade, every landing, side docks, both tides and both ending cards passed.")
