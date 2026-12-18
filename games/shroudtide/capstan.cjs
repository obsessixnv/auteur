// Test a trusted visual export. Node 24 or newer. No game files are changed.
// node games/shroudtide/capstan.cjs path/to/generated-project
const {readFileSync}=require("node:fs")
const {join}=require("node:path")
const {stripTypeScriptTypes}=require("node:module")
if(!process.argv[2])throw Error("Pass the generated Shroudtide project directory.")
const read=file=>readFileSync(join(process.argv[2],file),"utf8")
const script=stripTypeScriptTypes(read("rules/main.ts"))
new Function("rule","check","read",script+"\n;("+contacts.toString()+")()")(
  ()=>{},require("node:assert/strict"),read)

function contacts(){
  check.ok(typeof cutterFrame==="function"&&typeof hoistStage==="function",
    "Use a visual export with Cutter and the hoists.")
  const gap=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z)
  let pumps=0,wheels=0,runs=0,samples=0,worst=0
  for(const map of maps){
    const values={},poses={}
    for(const line of read(map.world).split("\n")){
      const [name,...parts]=line.split(" "),[id,k]=name.split(".")
      if(id==="value")values[k]=Number(parts[0])
      if(k!=="position"&&k!=="rotation")continue
      const [x,y,z,w]=parts.map(Number)
      poses[id]??={rotation:ori(0)}
      poses[id][k]={x,y,z,w}
    }
    for(const [i,f] of map.fixtures.entries()){
      const pump=f.style==="pump"
      if(!pump&&f.style!=="winch")continue
      if(pump)pumps++
      else wheels++
      const diagonal=Math.abs(Math.sin(2*f.yaw))>.5
      trial(.22,1.31,0)
      trial(-.65,1.95,-1.47)
      trial(.67,1.52,1.55)
      trial(0,diagonal?1.31:1.005,pi)
      // A clear start can still put the corner of the shortcut housing
      // between the diver and the left shoulder's working position.
      if(diagonal)trial(-.65,1.62,-1.47,"blocked")
      trial(0,-1.26,0,"blocked")
      if(!pump)trial(.22,1.31,0,"hit")
      if(map.level==="close"&&!pump&&map.tools[f.slot][2]==="wheel")trial(-1.62,1.14,-1.57)

      function trial(side,front,angle,mode="work"){
        const label=[map.level,f.style,f.slot,side,front,angle,mode].join(" ")
        const base=pt(f.x,ground(map,f.x,f.z),f.z)
        const start=offset(base,f.yaw,side,0,-front),yaw=wrapAngle(f.yaw+angle)
        const v={...values,...start,yaw,azimuth:f.yaw,clock:30,started:1,film:0}
        for(const [j] of map.spawnlist.entries()){
          v["foe"+j+"_hp"]=0
          v["foe"+j+"_mode"]=DEAD
        }
        // Both property and body writes become visible together next tick.
        const bodies={...poses},view={position:pt(0,0,0),target:pt(0,0,-1),look(){}}
        const pad={held:k=>k===press,pressed:k=>k===press,value:()=>0}
        let press="",next={},moved={}
        function put(id,k,p){moved[id]??={...bodies[id]};moved[id][k]=p}
        const w={tick:0,view:()=>view,player:()=>pad,
          value:k=>v[k],set:(k,n)=>next[k]=n,
          body:id=>({...bodies[id],place:(x,y,z)=>put(id,"position",pt(x,y,z)),
            turn:(x,y,z,w)=>put(id,"rotation",{x,y,z,w})})}
        function step(key=""){
          press=key;next={};moved={}
          const g=readDeck(w)
          tickVoyage(g)
          if(!g.d.paused&&!v.freeze){cutterFrame(g);hoistStage(g)}
          saveDeck(g)
          Object.assign(v,next);Object.assign(bodies,moved);w.tick++
          return g
        }
        // These are material points on the trigger mitt, dial rim and
        // crank cap, measured independently of the animation targets.
        const point=(id,...xyz)=>local(bodies[id].position,bodies[id].rotation,...xyz)
        const finger=()=>point(112,.02,-.156,-.011)
        const mark=()=>pump?point(6110+3*i,-.134,.966,.288):point(6111+3*i,0,.398,.17)
        let g=step()
        check.ok(canStand(g,start.x,start.z,.346,start.y),label)
        let old=g.d,hand=finger(),last,travelled=0,hits=0
        g=step("use")
        if(mode==="blocked"){
          check.ok(v.action===FREE&&!v.flags&&!v.checkpoint,label)
          return
        }
        check.equal(v.checkpoint,Number(pump),label)
        const {span,impact}=v
        check.ok(span<=145&&impact>0,label+" missing or unbounded action")
        if(angle===0)check.equal(span,pump?47:85,label)
        for(let age=0;age<span;age++){
          if(age)g=step(v.paused?"pause":"")
          const d=g.d,touch=finger()
          check.ok(d.station===i&&d.age===age&&d.action===(pump?KNEEL:SEARCH),label)
          check.ok(canStand(g,d.x,d.z,.346,d.y)&&Math.abs(ground(map,d.x,d.z)-d.y)<1e-5,label)
          check.equal(clip(g,up(old,.84),up(d,.84),.345999),1,label)
          check.ok(planGap(old,d)<=.125&&Math.abs(wrapAngle(old.yaw-d.yaw))<.21,label)
          check.ok(gap(touch,hand)<.28,label)
          if(age)check.equal(d.checkpoint,0,label+" repeated save")
          check.equal(d.flags,!pump&&age>=impact?map.tools[f.slot][3]:0,label)
          if(mode==="hit"&&age===impact-1){
            wound(g,0,1)
            check.ok(d.action===REEL&&d.station<0&&!d.flags&&!v["wheel"+i],label)
            return
          }
          if(age>=impact&&age<=span-impact){
            const error=gap(touch,mark())
            check.ok(error<.002&&Math.abs(wrapAngle(f.yaw-d.yaw))<.001,label+" gap "+error)
            check.ok(Math.abs(gap(bodies[110].position,bodies[111].position)-.321)<1e-5,label)
            check.ok(Math.abs(gap(bodies[111].position,bodies[112].position)-.281)<1e-5,label)
            if(pump)check.ok(planGap(point(133,0,-.076,-.217),base)>.377,label+" boot in pump")
            if(last){
              const arc=gap(last,touch)
              check.ok(arc<.1,label+" sudden grip motion")
              travelled+=arc
            }
            last=touch;worst=Math.max(worst,error);hits++
            if(age===impact){
              const machine=mark()
              step("pause");step()
              check.ok(v.paused&&v.age===age&&gap(finger(),touch)===0&&gap(machine,mark())===0,label)
            }
          }
          old=d;hand=touch
        }
        check.equal(hits,pump?10:42,label)
        check.ok(pump?travelled<.001:travelled>2.48&&travelled<2.51,label+" stroke "+travelled)
        step()
        check.ok(v.action===FREE&&v.station<0&&gap(v,start)<.001&&Math.abs(wrapAngle(v.yaw-yaw))<.001,label)
        samples+=hits;runs++
      }
    }
  }
  check.equal(pumps,7);check.equal(wheels,6)
  console.log(pumps,"pumps,",wheels,"winches,",runs,"approaches,",samples,
    "contacts. Worst marker gap",worst.toExponential(3),"m.")
}
