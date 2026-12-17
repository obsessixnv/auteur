// A slab covers its entire closed footprint. Across a seam, adjoining
// slabs can support different corners of one boot or one cart.
function ground(map:Port,x:number,z:number){
  for(const a of map.floors){
    if(x>=a.x0&&x<=a.x1&&z>=a.z0&&z<=a.z1)
      return a.y0+(a.y1-a.y0)*(z-a.z0)/(a.z1-a.z0)
  }
  return -200
}
function here(map:Port,p:number[]){return pt(p[0],ground(map,p[0],p[1]),p[1])}
function footing(map:Port,p:Vec3):FloorAt {
  return (x,z)=>{
    const y=ground(map,x,z)
    return Math.abs(y-p.y)<1.9?y:p.y
  }
}
function canStand(g:Deck,x:number,z:number,r:number,y:number) {
  for(const b of g.solid)
    if(x>b.x0-r&&x<b.x1+r&&z>b.z0-r&&z<b.z1+r)return false
  let whole=false
  for(const a of g.map.floors)
    if(x-r>=a.x0&&x+r<=a.x1&&z-r>=a.z0&&z+r<=a.z1){whole=true;break}
  if(!whole){
    const limit=.035+r*.68
    for(const i of [-r,0,r])for(const j of [-r,0,r]){
      if(Math.abs(y-ground(g.map,x+i,z+j))>limit)return false
    }
  }
  return true
}
// Return the entry fraction of a wall along the segment, or 1.
// Slab clipping handles axis-parallel casts and starts within a wall.
function clip(g:Deck,a:Vec3,b:Vec3,r=0) {
  let nearest=1
  for(const w of g.solid){
    const floor=ground(g.map,.5*(w.x0+w.x1),.5*(w.z0+w.z1))
    let entry=0,exit=nearest
    const cut=(s:number,e:number,lo:number,hi:number)=>{
      if(s===e)return s>=lo&&s<=hi
      const t0=(lo-s)/(e-s),t1=(hi-s)/(e-s)
      entry=Math.max(entry,Math.min(t0,t1))
      exit=Math.min(exit,Math.max(t0,t1))
      return exit>=entry
    }
    if(cut(a.x,b.x,w.x0-r,w.x1+r)&&cut(a.z,b.z,w.z0-r,w.z1+r)&&
       cut(a.y,b.y,floor-1-r,floor+w.h+r))nearest=entry
  }
  return nearest
}
function pathOpen(g:Deck,a:Vec3,b:Vec3){
  return clip(g,up(a,.84),up(b,.84),.038)===1
}
function connected(g:Deck,a:Vec3,b:Vec3){
  // A pike can cross a seam. The archer's shot can cross open water,
  // but a guard on an island must not walk out over it.
  const n=Math.ceil(planGap(a,b)/1.07)
  for(let i=1;i<n;i++){
    const p=towards(a,b,i/n)
    if(ground(g.map,p.x,p.z)<-100)return false
  }
  return true
}
function stride(g:Deck,p:Row,x:number,z:number,r:number){
  const n=Math.max(1,Math.ceil(Math.hypot(x,z)/.128))
  const dx=x/n,dz=z/n
  const tryStep=(x:number,z:number)=>{
    const y=ground(g.map,x,z)
    if(Math.abs(y-p.y)>.16||!canStand(g,x,z,r,y))return false
    p.x=x;p.z=z;p.y=y
    return true
  }
  for(let i=0;i<n;i++){
    if(tryStep(p.x+dx,p.z+dz))continue
    if(Math.abs(dx)>1e-8&&Math.abs(dz)>1e-8){
      if(Math.abs(dx)>=Math.abs(dz)){
        if(tryStep(p.x+dx,p.z)||tryStep(p.x,p.z+dz))continue
      }else if(tryStep(p.x,p.z+dz)||tryStep(p.x+dx,p.z))continue
    }
    break
  }
}
function thrust(g:Deck,p:Row,yaw:number,velocity:number,r=.346){
  stride(g,p,-Math.sin(yaw)*velocity/60,-Math.cos(yaw)*velocity/60,r)
}
function radius(role:number){return role===3?1.179:role===1?.481:.381}
function separate(g:Deck){
  // Deterministic two-pass cylinder projection. A rooted heavy enemy gets
  // a smaller share of the correction, but a wall can pin either side.
  const group=g.enemy.slice()
  if(g.d.action!==FLY&&g.d.hp>0)group.push(g.d)
  const n=g.enemy.length
  function move(p:Row,i:number,x:number,z:number) {
    stride(g,p,x,z,i===n?.346:radius(g.map.spawnlist[i][0]))
  }
  for(let pass=0;pass<2;pass++)for(let i=0;i<n;i++){
    const a=group[i]
    if(a.hp<=0)continue
    const type=g.map.spawnlist[i][0]
    for(let j=i+1;j<group.length;j++){
      const b=group[j],dx=b.x-a.x,dz=b.z-a.z
      if(b.hp<=0||Math.abs(dx)>2||Math.abs(dz)>2||Math.abs(a.y-b.y)>1.38)continue
      const target=radius(type)+(j===n?.346:radius(g.map.spawnlist[j][0]))
      const gap=Math.hypot(dx,dz)
      if(gap>=target)continue
      const x=gap>1e-7?dx/gap:1,z=gap>1e-7?dz/gap:0
      const share=type===3?.065:type===1?.35:.51
      const d=(target-gap)*share
      move(a,i,-x*d,-z*d)
      const push=Math.max(0,target-(b.x-a.x)*x-(b.z-a.z)*z)
      move(b,j,x*push,z*push)
      const short=Math.max(0,target-(b.x-a.x)*x-(b.z-a.z)*z)
      if(short>.00001)move(a,i,-x*short,-z*short)
    }
  }
}
function wish(g:Deck){
  const pad=g.pad
  let x=Number(pad.held("east"))-Number(pad.held("west"))+pad.value("strafe")*.001
  let z=Number(pad.held("north"))-Number(pad.held("south"))-pad.value("walk")*.001
  const k=Math.hypot(x,z)
  const amount=bounded((k-.104)/.875)
  const a=amount?wrapAngle(g.d.azimuth-Math.atan2(x,z)):g.d.yaw
  return {amount,a}
}
