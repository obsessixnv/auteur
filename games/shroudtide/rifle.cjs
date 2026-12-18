// Compile a trusted local project, then exercise the actual combat functions.
// Usage: node games/shroudtide/rifle.cjs path/to/generated-project
const {execFileSync}=require("node:child_process")
const {readFileSync,mkdtempSync,rmSync}=require("node:fs")
const {join,resolve}=require("node:path")
const scratch=mkdtempSync(join(require("node:os").tmpdir(),"auteur-range-"))
try {
  const compiler=process.env.ENG_TSC||resolve(__dirname,"../../node_modules/.bin/tsc")
  execFileSync(compiler,["--target","es2022","--noCheck","--module","commonjs",
    "--outDir",scratch,resolve(process.argv[2],"rules/main.ts")])
  const script=readFileSync(join(scratch,"main.js"),"utf8")
  const test=new Function("check","rule",script+"\n("+range.toString()+")();\n("+haul.toString()+")()")
  test(require("node:assert/strict"),()=>{})
} finally {
  rmSync(scratch,{recursive:true})
}

function range(){
  const floor={x0:-25,x1:25,z0:-25,z1:25,y0:0,y1:0}
  const wall=(z,h=3)=>({x0:-1,x1:1,z0:z-.12,z1:z+.12,h})
  function scene(x=0,z=-10,solid=[]){
    const d={x,z,y:0,hp:120,action:FREE,wounds:0,escapes:0,heat:60,breath:40}
    const f={x:0,y:0,z:0,yaw:0,mode:ATTACK,stroke:2,age:blows[2].impact,
             tx:0,ty:0,tz:-10,hit:0}
    return {map:{floors:[floor],spawnlist:[[2]]},d,enemy:[f],solid,cues:[]}
  }
  function fire(g){
    const f=g.enemy[0]
    const path=powderPath(g,f)
    swing(g,0,2)
    const impact=g.cues.filter(c=>c.name==="shot")
    check.equal(impact.length,1)
    check.deepEqual(impact[0].at,path.end)
    return path
  }
  const motion=7.46*25/60
  for(const z of [-10+motion,-10,-10-motion]){
    const g=scene(0,z),p=fire(g)
    check.equal(g.d.hp,100,"an on-axis target must not outrun the ball")
    check.equal(g.d.wounds,1)
    check.ok(Math.abs(Math.hypot(p.end.x,p.end.z-z)-.38)<1e-8)
  }
  for(const g of [scene(1),scene(-1),scene(0,-17),scene(0,.1),scene(0,-.8),
                  scene(0,-10,[wall(-4)]),scene(0,-10,[wall(-1)])]){
    check.equal(fire(g).hit,false)
    check.equal(g.d.wounds,0)
  }
  const slope=scene()
  slope.map.floors.unshift({x0:-1,x1:1,z0:-7,z1:-3,y0:3,y1:0})
  const stop=fire(slope)
  check.equal(slope.d.hp,120)
  check.ok(stop.end.z< -3&&stop.end.z> -7)
  const before=scene(0,-7,[wall(-9)])
  check.ok(fire(before).hit)
  check.equal(before.d.hp,100)
  for(const age of [1,2,17,18]){
    const g=scene()
    Object.assign(g.d,{action:EVADE,age})
    check.ok(fire(g).hit)
    check.equal(g.d.escapes,age===2||age===17?1:0)
    check.equal(g.d.wounds,1-g.d.escapes)
  }
  const cancelled=scene()
  Object.assign(cancelled.enemy[0],{mode:STAGGER,age:64,stagger:12,hp:60})
  watch(cancelled,0)
  check.equal(cancelled.cues.length,0)
  check.equal(cancelled.d.wounds,0)
  let trials=0
  for(const yaw of [0,.83,-1.62,pi])for(const height of [-2,0,1.82])for(const gap of [4,10,14]){
    const g=scene(),f=g.enemy[0],goal=offset(f,yaw,0,height,gap)
    Object.assign(f,{yaw,tx:goal.x,ty:goal.y,tz:goal.z})
    const aim=powderAim(f),mark=up(goal,.947)
    const t=planGap(aim.muzzle,mark)/planGap(aim.muzzle,aim.far)
    const ball=towards(aim.muzzle,aim.far,t)
    check.ok(planGap(ball,mark)<1e-9&&Math.abs(ball.y-mark.y)<1e-9)
    if(typeof local==="function"){
      const tip=local(aim.hand,ori(aim.yaw,aim.pitch),0,.077,-1.197)
      check.ok(length3(difference(tip,aim.muzzle))<1e-8)
    }
    trials++
  }
  console.log(trials,"aims. Running, spacing, cover, floor, interrupted charge and dodge boundaries passed.")
}

// In the second ending's recording the dart catches a gunner from the side
// of a crate. Reproduce the measured dart and reel positions on both sides
// of the contact frame, then perturb the approach by a few centimetres.
function haul(){
  const samples=[
    [38.99306,19.30369,-54.27294,39.00704,19.30384,-54.27165],
    [37.89514,19.29821,-54.372,39.01066,19.2737,-54.26918],
    [36.61613,19.29383,-54.48804,39.01774,19.23514,-54.26589],
    [35.33041,19.30898,-54.6073,39.0159,19.24383,-54.26666],
    [34.04474,19.30391,-54.72663,39.01222,19.26431,-54.26834],
    [32.76036,19.27262,-54.84543,39.00885,19.28291,-54.27012],
    [31.44945,19.21676,-54.97336,39.00633,19.30345,-54.2726],
    [31.45353,19.20472,-54.97961,39.03022,19.2872,-54.26302],
    [31.52987,19.16932,-54.97876,39.10511,19.24138,-54.23593]
  ]
  const map=maps[1],solid=map.walls.concat(map.fixtures)
  check.ok(solid.some(s=>s.x1===37&&s.z0===-54.5),"missing crate")
  let worst=0,trials=0
  for(let dx=-5;dx<=5;dx++)for(let dz=-5;dz<=5;dz++){
    const values={}
    const world={value:k=>values[k]||0,set:(k,v)=>values[k]=v}
    const at=i=>hoistRead(world,"pay",i)
    for(const [i,row] of samples.entries()){
      const point=j=>pt(row[j]+dx*.01,row[j+1],row[j+2]+dz*.01)
      const g={world,map,solid,d:{clock:5267+i+(i>6?3:0)}}
      hoistLine(g,point(0),point(3),i<6?.37:curve((i-5)/6))
      if(i<6)continue
      const n=world.value("pay_count")
      check.ok(n>=14&&n<=16)
      check.ok(length3(difference(at(0),point(0)))<1e-8)
      check.ok(length3(difference(at(n),point(3)))<1e-8)
      for(let j=1;j<=n;j++){
        check.equal(clip(g,at(j-1),at(j),.032),1,"a section crossed the crate")
        const error=Math.abs(length3(difference(at(j),at(j-1)))-g.d.chain_length/n)
        worst=Math.max(worst,error)
        check.ok(error<.025,"the hauled chain stretched")
      }
    }
    trials++
  }
  console.log(trials,"crate passes. Worst section error",worst.toFixed(5),"m.")
}
