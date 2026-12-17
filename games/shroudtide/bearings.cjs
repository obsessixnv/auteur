// Run via bearings.py. Advance on the displayed 16-way compass, not an
// unquantized waypoint. This isolates navigation. It does not simulate
// opponents, charge time, finite stamina or the flight between moorings.
function rule(){}
const limit=process.argv[2]||"grid"
const pairs=[
 [[0,[0,1.8]], [0,[37,-125]], [1,[7,-172]], [1,[-4,-43]]],
 [[0,[0,1]], [0,[40,-50]], [1,[2.4,-74]], [1,[0,1]], [2,[12,-143]], [3,[12,-140]]],
 [[0,[0,1]], [1,[-27,-82]], [2,[25,-74]], [3,[25,-74]], [3,[-27,-82]], [7,[0,-171]]]
]
function start(chapter,flags,x,z,azimuth=0){
  const map=maps[chapter],d={chapter,x,z,y:ground(map,x,z),flags,azimuth,action:0}
  const solid=map.walls.concat(map.fixtures)
  for(const gate of map.gates)if(!hasKey(d,gate.key))
    solid.push({x0:gate.x-gate.w*.5,x1:gate.x+gate.w*.5,z0:gate.z-.49,z1:gate.z+.49,h:5,style:"bars"})
  return {d,map,solid}
}
function waypoint(g){
  const {d,map}=g
  if(hasKey(d,1<<d.chapter))return [map.exit]
  if(d.chapter===0)return [map.tools[1]]
  if(d.chapter===1)return [map.tools[hasKey(d,1)?2:0]]
  if(hasKey(d,3))return [map.tools[2]]
  if(hasKey(d,2))return [map.tools[0]]
  if(hasKey(d,1))return [map.tools[1]]
  return map.tools.slice(0,2)
}
let checks=0,steps=0,swings=0,dead=0,invalid=0
function go(g,show=false){
  const {d,map}=g
  const p=waypoint(g)
  const origin=[d.chapter,d.flags,d.x,d.z,d.azimuth]
  let last=0,idle=0
  checks++
  for(let i=0;i<580;i++){
    if(p.some(a=>Math.hypot(d.x-a[0],d.z-a[1])<2.64))return true
    const a=plotCourse(g)
    steps++
    if(!a){invalid++;break}
    const h=d.azimuth-a.direction*Math.PI/8
    let x=d.x,z=d.z
    const ring=findRing(g)
    if(ring>=0&&planGap(d,moor(g,ring))>8&&Math.abs(wrapAngle(bearing(d,moor(g,ring))-h))<.32){
      Object.assign(d,moor(g,ring));swings++
    }else stride(g,d,-.72*Math.sin(h),-.72*Math.cos(h),.346)
    if(show)console.log(i,x,z,a,d.x,d.z)
    if(Math.hypot(d.x-x,d.z-z)<.001)idle++
    else idle=0
    if(idle>4)break
    last=i
  }
  if(dead++<16)console.log("stuck",origin.map(x=>+x.toFixed(2)),last,+(d.x).toFixed(2),+(d.z).toFixed(2),plotCourse(g))
  return false
}
if(limit==="one")go(start(...process.argv.slice(3).map(Number)),true)
else{
 for(let k=0;k<3;k++){
  for(const [mask,[x,z]] of pairs[k])for(let n=0;n<8;n++)go(start(k,mask,x,z,n*.047))
  console.log("through",k,checks,steps,swings,dead,invalid)
 }
 if(limit==="grid"){
  for(let k=0;k<3;k++){
   let c=0
   for(const mask of [[0,1],[0,1,2,3],[0,1,2,3,7]][k]){
    for(let x=-44.75;x<46;x+=7)for(let z=-198.2;z<6;z+=7){
     const g=start(k,mask,x,z,.037*(c++%10))
     if(g.d.y<0||!canStand(g,x,z,.346,g.d.y))continue
     if(g.map.gates.some(gate=>gate.z>z&&gate.key===(1<<k)&&!hasKey(g.d,gate.key)))continue
     if(k===2&&z< -136&&!hasKey(g.d,3))continue
     go(g)
    }
   }
   console.log("grid",k,checks,steps,swings,dead,invalid)
  }
 }
}
if(limit==="grid"&&(checks<1242||swings<200))throw Error("Insufficient compass coverage")
if(dead)process.exitCode=1
