// The nozzle, shield ring, chest, blade and musket tip come from the pose
// evaluated on this tick. World body queries alone lag by one tick.
function hoistPoint(w:World,prefix:string,i:number,p:Vec3){
  const k=prefix+i+"_"
  w.set(k+"x",p.x);w.set(k+"y",p.y);w.set(k+"z",p.z)
}
function hoistRead(w:World,prefix:string,i:number){
  const k=prefix+i+"_"
  return pt(w.value(k+"x"),w.value(k+"y"),w.value(k+"z"))
}
function hoistVisible(w:World,prefix:string,show:boolean){
  const k=prefix+"_show"
  if(w.value(k)!==Number(show))w.set(k,Number(show))
}
function hoistStage(g:Deck){
  const {world:w,d,map}=g
  let destination:Place|undefined
  for(let i=0;i<map.gates.length;i++){
    const a=map.gates[i],v=d["lift"+i]
    if(v>0&&v<1||v===1&&w.value("lift"+i)<1){
      const offset=5.81*curve(v)+.012*Math.sin(v*196)
      w.body(6100+i)!.place(a.x,ground(map,a.x,a.z)+offset,a.z)
    }
  }
  for(let i=0;i<map.fixtures.length;i++){
    const f=map.fixtures[i]
    if(f.style==="jib"){
      const link=map.links[f.slot>>1]
      const end=here(map,f.slot%2?link.b:link.a),other=moor(g,f.slot)
      const near=planGap(d,end)
      // Swing the departure jib out to sea before the moving lens can
      // pass through its pulley. Hold the arrival eye until touchdown.
      const flight=d.action===CAST||d.action===FLY
      const open=flight&&d.link>=0?f.slot===d.link:near<planGap(d,other)
      const k="jib"+i,previous=w.value(k)
      const target=open?curve((23-near)/10):0
      const u=previous+bounded(target-previous,-.077,.036)
      const y=ground(map,f.x,f.z),origin=pt(f.x,y,f.z)
      const yaw=f.yaw-2.27*curve(u)
      const eye=offset(origin,yaw,-planGap(origin,end),2.8,0)
      if(u!==previous){
        w.set(k,u)
        const q=ori(yaw)
        w.body(6110+3*i)!.turn(q.x,q.y,q.z,q.w)
        w.body(6111+3*i)!.place(eye.x,eye.y,eye.z)
      }
      if(d.link>=0&&(d.link^1)===f.slot)destination=eye
      continue
    }
    if(f.style!=="winch"&&f.style!=="relic")continue
    const tool=map.tools[f.slot],used=hasKey(d,tool[3]),id=6111+3*i
    if(f.style==="winch"){
      if(!used)continue
      const k="wheel"+i,age=w.value(k)
      if(age>=84)continue
      const angle=-13.36*curve((age+1)/84)
      const q=ori(f.yaw,0,angle)
      w.body(id)!.turn(q.x,q.y,q.z,q.w)
      w.set(k,age+1)
    }else if(used){
      if((w.value("flags")&tool[3])===0)w.body(id)!.place(0,-55,0)
    }else{
      const y=ground(map,f.x,f.z)+.934+Math.sin(d.clock*.059)*.051
      setPart(w,id,pt(f.x,y,f.z),ori(f.yaw+.023*d.clock))
    }
  }
  return destination
}
// The link between two valid points can cut across a corner. Find the
// separating plane that needs the least correction, allowing the two
// wall axes and the segment normal. Neither anchor can be moved.
function hoistEdges(g:Deck,p:Place[]){
  const r=.034,n=p.length-1
  for(let j=1;j<n;j++)p[j].y=Math.max(p[j].y,ground(g.map,p[j].x,p[j].z)+.047)
  for(let i=0;i<n;i++){
    const u=p[i],v=p[i+1]
    const x0=Math.min(u.x,v.x),x1=Math.max(u.x,v.x),z0=Math.min(u.z,v.z),z1=Math.max(u.z,v.z)
    for(const a of g.solid){
      if(x0>=a.x1+r||x1<=a.x0-r||z0>=a.z1+r||z1<=a.z0-r)continue
      const cx=(a.x1+a.x0)*.5,cz=(a.z1+a.z0)*.5
      if(Math.min(u.y,v.y)>ground(g.map,cx,cz)+a.h+.05)continue
      // A face on the far side must never drag a pinned end through a wall.
      let best=Infinity,nx=0,nz=0,a0=0,a1=0
      const test=(x:number,z:number)=>{
        const extent=(.5*(a.x1-a.x0)+r)*Math.abs(x)+(.5*(a.z1-a.z0)+r)*Math.abs(z)
        const e0=extent-(u.x-cx)*x-(u.z-cz)*z
        const e1=extent-(v.x-cx)*x-(v.z-cz)*z
        if((!i&&e0>0)||(i+1===n&&e1>0))return
        const e=Math.max(e0,e1)
        if(e<best){best=e;nx=x;nz=z;a0=Math.max(0,e0);a1=Math.max(0,e1)}
      }
      test(1,0);test(-1,0);test(0,1);test(0,-1)
      const dx=v.x-u.x,dz=v.z-u.z,l=Math.hypot(dx,dz)
      if(l>1e-6){test(dz/l,-dx/l);test(-dz/l,dx/l)}
      if(best<=.00001||best===Infinity)continue
      if(i){u.x+=nx*a0;u.z+=nz*a0}
      if(i+1<n){v.x+=nx*a1;v.z+=nz*a1}
    }
  }
}
// Four oval iron links per section. The reel pays out sections from the
// wrist. Advect previous positions and velocities with the endpoints so
// the moving anchors do not inject the speed of a flying bolt as slack.
function hoistLine(g:Deck,tail:Place,wrist:Place,pull:number){
  const {world:w,d}=g
  const old=w.value("pay_count")
  const gap=length3(difference(wrist,tail))
  const slack=Math.min(.35,.061*gap)*(1-pull)+.002*gap
  const total=gap+slack
  // Draw an even number of sections on the fixed stay so the exact link
  // struck by the blade is a material point throughout the last cut.
  const stay=d.film===6||d.film===5||d.decision===1
  const n=stay?2*bounded(Math.round(total/1.04),1,20):bounded(Math.round(total/.52),1,40)
  const l=total/n
  const p:Place[]=[],m:Place[]=[]
  const a=old?hoistRead(w,"pay",0):tail,b=old?hoistRead(w,"pay",old):wrist
  for(let i=0;i<=n;i++){
    const t=i/n
    let at=towards(tail,wrist,t),v=pt(0,0,0)
    if(i>0&&i<n){
      if(old>1){
        const j=bounded(Math.round(old*t),1,old-1)
        const key="pay"+j+"_"
        const prev=hoistRead(w,"pay",j)
        const bend=difference(prev,towards(a,b,j/old))
        const damp=Math.min(1,n/old)*Math.min(1,.54/Math.max(.001,length3(bend)))
        at=sum3(at,bend,damp*(1-.089*pull))
        v=pt(w.value(key+"u"),w.value(key+"v"),w.value(key+"w"))
      }
      m.push(at)
      const wind=.000116*Math.cos(d.clock*.237+t*4)+.00031
      at=sum3(at,v,.941-.052*pull)
      at.y-=9.81/3600
      at.x+=wind
    }else m.push(at)
    p.push(at)
  }
  // Alternate constraint direction to share error between the ends.
  for(let sweep=0;sweep<12;sweep++){
    for(let j=0;j<n;j++){
      const i=sweep%2?n-j-1:j
      const v=difference(p[i+1],p[i])
      const r=length3(v)
      if(r<.00001)continue
      const correction=(r-l)/r*(i>0&&i+1<n?.5:1)
      if(i)p[i]=sum3(p[i],v,correction)
      if(i+1<n)p[i+1]=sum3(p[i+1],v,-correction)
    }
    if(sweep%3===2)hoistEdges(g,p)
  }
  // When several sections leave the reel in one tick a few constraints
  // can carry most of the stretch. Distribute them along the solved arc.
  const lengths=[0]
  for(let i=1;i<=n;i++)lengths.push(lengths[i-1]+length3(difference(p[i],p[i-1])))
  const prior=p.slice()
  for(let i=1,j=1;i<n;i++){
    const distance=i*lengths[n]/n
    while(j<n&&lengths[j]<distance)j++
    const u=(distance-lengths[j-1])/Math.max(.0000001,lengths[j]-lengths[j-1])
    p[i]=towards(prior[j-1],prior[j],u)
  }
  hoistEdges(g,p)
  if(d.film===6){
    const tension=curve(d.elapsed/10)
    for(let i=1;i<n;i++)p[i]=towards(p[i],towards(tail,wrist,i/n),tension)
    p[n/2]=towards(p[n/2],cutStayMark(g),tension)
  }
  d.chain_length=0
  for(let i=0;i<=n;i++){
    if(i)d.chain_length+=length3(difference(p[i],p[i-1]))
    hoistPoint(w,"pay",i,p[i])
    if(i>0&&i<n){
      const k="pay"+i+"_",v=difference(p[i],m[i])
      const limit=Math.min(1,.082/Math.max(.00001,length3(v)))
      w.set(k+"u",limit*v.x);w.set(k+"v",limit*v.y);w.set(k+"w",limit*v.z)
    }
  }
  // Each collapsed span is hidden by the renderer. Keep unused points
  // at the reel when its anchor moves, including a one-section return.
  for(let i=n+1;i<=40;i++)hoistPoint(w,"pay",i,wrist)
  w.set("pay_count",n)
  d.tension=gap/Math.max(.0001,d.chain_length)
}
function hoistDart(g:Deck,ring?:Place){
  const {d,world:w}=g
  const live=d.hooked>0
  const bind=(d.film===7&&d.elapsed>=11)||(d.win&&d.choice===2)
  const release=d.film===6&&d.elapsed>25
  const heart=g.widow?.core
  const end=d.decision||d.film===5&&d.elapsed>=137||d.film===6&&!release||d.film===7||bind
  const going=live||end
  const was=w.value("pay_count")
  if(!going&&!was)return
  const away=g.hero?.nozzle||offset(d,d.yaw,-.31,1.34,.65)
  const limb=d.bait>=0?g.crew?.[d.bait]?.ring:undefined
  const socket=end&&heart?heart:live&&d.bait>=0?limb||heart:ring
  const age=d.age-d.impact
  const flight=d.action===CAST&&d.hooked===1
  const contact=pt(d.dart_x,d.dart_y,d.dart_z)
  let hit=socket||contact
  let origin=away
  let useBolt=live||bind
  let pull=flight?.37:curve((d.age+1)/6)
  if(end){
    if(!bind){
      // A broken stay between the vent of the suit and the iron ribs.
      origin=cutStay(g)
      pull=d.film===6?.49+.51*curve(d.elapsed/10):.49
    }else{
      const take=d.win?1:curve((d.elapsed-11)/13)
      hit=towards(away,hit,take)
      pull=take
    }
  }else if(flight){
    const t=bounded(age/Math.max(1,d.chain_age))
    const target=socket||pt(d.aim_x,d.aim_y,d.aim_z)
    const forward=normal3(difference(target,away))
    const nose=sum3(away,forward,.156)
    hit=up(towards(nose,target,t),.083*Math.sin(t*pi))
  }
  if(!going){
    const rest=w.value("pay_return")
    const returning=!d.film&&!release&&rest<4&&(d.action===HAUL||d.action===CAST)
    if(!returning){
      hoistVisible(w,"pay",false)
      d.chain_length=d.tension=0
      w.set("pay_count",0)
      w.body(6198)!.place(0,-55,0)
      return
    }
    const p=hoistRead(w,"pay",0)
    hit=towards(p,away,1/(5-rest))
    useBolt=true;pull=.12
    w.set("pay_return",rest+1)
  }else if(w.value("pay_return"))w.set("pay_return",0)
  const length=length3(difference(hit,origin))
  const tail=useBolt?towards(hit,origin,Math.min(.91,.325/Math.max(.001,length))):hit
  hoistVisible(w,"pay",length>(useBolt?.337:.08))
  if(useBolt)setPart(w,6198,hit,aimLine(origin,hit))
  else w.body(6198)!.place(0,-55,0)
  hoistLine(g,tail,origin,pull)
}
function hoistFrame(g:Deck){
  const eye=hoistStage(g)
  hoistDart(g,eye)
  spindrift(g)
}
