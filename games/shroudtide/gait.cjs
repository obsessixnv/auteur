// Test the pose of a trusted generated visual project. Requires Node 24+.
// node games/shroudtide/gait.cjs path/to/generated-project
const {readFileSync}=require("node:fs")
const {join}=require("node:path")
const {stripTypeScriptTypes}=require("node:module")
if(!process.argv[2])throw Error("Pass the generated Shroudtide project directory.")
const source=readFileSync(join(process.argv[2],"rules/main.ts"),"utf8")
new Function("rule","check",stripTypeScriptTypes(source)+"\n;("+gait.toString()+")()")(
  ()=>{},require("node:assert/strict"))

function gait(){
  check.ok(typeof cutPose==="function","Use a visual export with Cutter.")
  // Sample both halves of each boot. While a sole rolls forward, at least
  // one of the same near-deck material points should stay on its mark.
  const pads=[[-.031,-.103,-.039],[.031,-.103,-.039],[-.031,-.103,.025],[.031,-.103,.025],[0,-.098,.069],
    [-.031,-.103,-.169],[.031,-.103,-.169],[-.031,-.103,-.105],[.031,-.103,-.105],[0,-.098,-.195],[0,-.098,-.207]]
  function scene(grade,face){
    // Publish the pose and its animation clocks together after each tick.
    const values={},body={}
    let frame=0,step=0,last,write,next,x=0,z=0
    const world={value:k=>values[k]||0,set:(k,n)=>next[k]=n,body:id=>({...body[id],
      place:(x,y,z)=>{write[id]??={};write[id].p=pt(x,y,z)},
      turn:(x,y,z,w)=>{write[id]??={};write[id].rotation={x,y,z,w}}})}
    const floor=(x,z)=>grade*z
    function shoe(id){
      return pads.map(([x,y,z],i)=>{
        const b=body[id+(i<5?0:1)]
        const p=local(b.position,b.rotation,x,y,z)
        return {...p,h:p.y-floor(p.x,p.z)}
      })
    }
    function advance(speed,age=-1,yaw=face,course=yaw){
      write={};next={};frame++;step+=speed/60
      const vx=-speed*Math.sin(course),vz=-speed*Math.cos(course)
      x+=vx/60;z+=vz/60
      const p=pt(x,floor(x,z),z)
      const act=age>=0?"dodge":speed>.32?"move":"idle"
      cutPose(world,{p,yaw,clock:frame,step,vx,vz,act,age:age<0?frame:age,span:29,impact:-1,aim:p},floor)
      Object.assign(values,next)
      for(const [id,b] of Object.entries(write))body[id]={position:b.p,rotation:b.rotation}
      const shoes=[shoe(132),shoe(142)]
      const slip=[]
      for(let j=0;j<2&&last;j++){
        let best=Infinity
        for(let i=0;i<pads.length;i++){
          const a=last[j][i],b=shoes[j][i]
          if(a.h<.012&&b.h<.012)best=Math.min(best,planGap(a,b))
        }
        if(Number.isFinite(best))slip.push(best)
      }
      last=shoes
      const clearance=Math.min(...shoes.flat().map(p=>p.h))
      const a=body[132].position,b=body[142].position
      const spread=(b.x-a.x)*Math.cos(yaw)-(b.z-a.z)*Math.sin(yaw)
      return {slip,clearance,spread}
    }
    for(let i=0;i<20;i++)advance(0)
    return advance
  }
  const boundSpeed=age=>14.18*Math.sin(pi*bounded((age+1)/25))**1.21
  let runs=0,holds=0,worst=0,landingSlip=0
  for(const [grade,yaw] of [[0,0],[-.2,0],[.2,0],[-.2,.64],[.2,1.57]]){
    for(const speed of [4.39,7.46]){
      const label=[grade,yaw,speed].join(" ")
      const move=scene(grade,yaw),drift=[]
      let hang=0,longest=0,lowest=1
      for(let t=0;t<270;t++){
        const s=move(Math.min((t+1)*.967,speed))
        if(t<30)continue
        drift.push(...s.slip)
        lowest=Math.min(lowest,s.clearance)
        hang=s.clearance>.012?hang+1:0
        longest=Math.max(longest,hang)
      }
      for(let v=speed;v>0;v-=.967)move(v)
      let still=0
      for(let i=0;i<35;i++){
        const s=move(0)
        if(i>=20){
          check.equal(s.slip.length,2,"both boots settled "+label)
          still=Math.max(still,...s.slip)
        }
      }
      drift.sort((a,b)=>a-b)
      check.ok(drift.length>=85&&longest<=9,"stance duration "+label)
      check.ok(lowest>-.004,"sole below deck "+label)
      check.ok(still<.001,"boots sliding at rest "+label)
      const mean=drift.reduce((a,b)=>a+b,0)/drift.length,p95=drift[Math.floor(drift.length*.95)]
      check.ok(mean<.002&&p95<.012,"stride drift "+label+" mean "+mean+" p95 "+p95)
      runs++;holds+=drift.length;worst=Math.max(worst,mean)
    }
    const dodge=scene(grade,yaw),landing=[]
    for(let age=0;age<29;age++){
      const s=dodge(boundSpeed(age),age)
      if(age>=20)landing.push(...s.slip)
    }
    check.ok(landing.length>=6&&Math.max(...landing)<.012,"dodge landing "+grade+" "+yaw)
    landingSlip=Math.max(landingSlip,...landing)
  }
  // Break sharply away from a landing. The body turns more slowly than
  // the travel direction, so the planted boot must release in time.
  for(const angle of [-2.7,-1.57,1.57,2.7]){
    const move=scene(0,0)
    for(let age=0;age<29;age++)move(boundSpeed(age),age)
    const samples=[]
    for(let i=0;i<24;i++){
      const facing=Math.sign(angle)*Math.min(Math.abs(angle),.184*(i+1))
      const s=move(Math.min(4.39,i*.967),-1,facing,angle)
      check.ok(s.spread>.125,"feet crossed during turn "+angle)
      samples.push(...s.slip)
    }
    check.ok(samples.length>=12&&Math.max(...samples)<.11,"turn contact "+angle)
    check.ok(samples.reduce((a,b)=>a+b,0)/samples.length<.02,"turn drift "+angle)
  }
  console.log(runs,"runs, 4 turns,",holds,"stance samples, worst mean slide",(1000*worst).toFixed(2),
              "mm, worst landing slide",(1000*landingSlip).toFixed(2),"mm")
}
