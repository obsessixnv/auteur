// A winding stroke and a pump stop share a walk in, a planted hold and
// the same walk in reverse. The rest of the action clock is the grip.
const crankTicks=41
function crankAngle(age:number){return -2*pi*curve(age/crankTicks)}
function workFoot(map:Port,f:Fixture){
  const base=pt(f.x,ground(map,f.x,f.z),f.z)
  // Stand just right of centre to put the left shoulder opposite the
  // spindle and keep the boots clear of diagonal, square housings.
  return f.style==="pump"?offset(base,f.yaw,.104,0,-1.002):offset(base,f.yaw,.244,0,-.985)
}
function workStation(g:Deck,style:string,slot:number){
  const {d,map}=g
  const i=map.fixtures.findIndex(f=>f.style===style&&f.slot===slot)
  if(i<0)return -1
  const end=workFoot(map,map.fixtures[i])
  // Test the whole approach, including the swept width at a corner.
  if(clip(g,up(d,.84),up(end,.84),.346)<1)return -1
  const steps=Math.max(1,Math.ceil(planGap(d,end)/.12))
  let floor=d.y
  for(let n=1;n<=steps;n++){
    const p=towards(d,end,n/steps),y=ground(map,p.x,p.z)
    if(Math.abs(y-floor)>.16||!canStand(g,p.x,p.z,.346,y))return -1
    floor=y
  }
  return i
}
function beginWork(g:Deck,i:number){
  const {map,d}=g,f=map.fixtures[i]
  const pump=f.style==="pump"
  const dist=planGap(d,workFoot(map,f))
  // Cubic easing peaks at 1.5 times the mean speed. Allow the time to
  // walk at up to 7.46 m/s and to turn, slowing the sweep of the free hand
  // when both happen at once. Plant the boots for four ticks.
  const turn=Math.abs(wrapAngle(f.yaw-d.yaw))
  const approach=Math.max(pump?19:22,Math.ceil(Math.max(dist*12.1,turn*7.4,
                          dist*8.5+turn*5.5))+4)
  perform(d,pump?KNEEL:SEARCH,2*approach+(pump?9:crankTicks),approach)
  d.station=i;d.work_x=d.x;d.work_z=d.z;d.work_yaw=d.yaw
  d.vx=d.vz=d.prompt=0;d.lock=-1
}
function workStep(g:Deck){
  const {d,map}=g,f=map.fixtures[d.station]
  const end=workFoot(map,f)
  const left=Math.min(d.age,d.span-1-d.age)
  const u=curve(left/(d.impact-4))
  const x=d.work_x+(end.x-d.work_x)*u,z=d.work_z+(end.z-d.work_z)*u
  const scale=Math.max(1,Math.hypot(x-d.x,z-d.z)/.125)
  stride(g,d,(x-d.x)/scale,(z-d.z)/scale,.346)
  d.yaw=wrapAngle(d.work_yaw+wrapAngle(f.yaw-d.work_yaw)*u)
}
function workGrip(g:Deck){
  const {d,map}=g,f=map.fixtures[d.station]
  if(d.age<d.impact||d.age>d.span-d.impact)return
  // Check again after enemy movement and separation. Lose the grip
  // if another body forced the diver away from the work position.
  if(planGap(d,workFoot(map,f))>.005){perform(d,FREE);return}
  if(d.age!==d.impact)return
  if(f.style==="pump"){
    note(g,"save",d)
    return
  }
  // An enemy interrupting the approach leaves the lock engaged.
  const [,,kind,key]=map.tools[f.slot]
  d.flags|=key
  note(g,"gate",d,d.yaw)
  notify(d,kind==="shortcut"?17:kind==="chain"?18:19,174)
}
