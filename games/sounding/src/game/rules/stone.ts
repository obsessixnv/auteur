/**
 * The same occupied space is used by locomotion, targeting, weapons and
 * the view. A floor is a continuous patch, optionally sloping from either
 * edge. The elevation disambiguates the choir, yard and east underpass.
 */
function heightAt(f:number[],x:number,z:number) {
  const u=unit((x-f[0])/(f[2]-f[0]))
  const v=unit((z-f[1])/(f[3]-f[1]))
  return blend(blend(f[6],f[7],u),blend(f[4],f[5],u),v)
}

function deckAt(x:number,y:number,z:number,tolerance:number) {
  let index=-1
  for(let i=0;i<FLOORS.length;i++) {
    const f=FLOORS[i]
    if(x<f[0]-.00001 || x>f[2]+.00001 || z<f[1]-.00001 || z>f[3]+.00001) continue
    const h=Math.abs(heightAt(f,x,z)-y)
    if(h<tolerance) { tolerance=h; index=i }
  }
  return index
}

function groundAt(a:Vec3,x:number,z:number) {
  const i=deckAt(x,a.y,z,1.3)
  return i>=0?heightAt(FLOORS[i],x,z):a.y
}
function sectorName(a:Vec3) {
  const i=deckAt(a.x,a.y,a.z,1.65)
  return i>=0?SECTORS[i]:"leap"
}

function obstruction(a:Vec3,b:Vec3,k:number[],r:number) {
  // Liang–Barsky line clipping in the three slab intervals.
  const x=b.x-a.x,y=b.y-a.y,z=b.z-a.z
  const west=k[0]-r-a.x,east=k[2]+r-a.x
  const north=k[1]-r-a.z,south=k[3]+r-a.z
  const low=k[4]-r-a.y,high=k[5]+r-a.y
  let enter=0,out=1
  if(Math.abs(x)<.000001) {
    if(west>0||east<0) return 1
  } else {
    enter=Math.max(enter,(x>0?west:east)/x)
    out=Math.min(out,(x>0?east:west)/x)
    if(enter>out) return 1
  }
  if(Math.abs(z)<.000001) {
    if(north>0||south<0) return 1
  } else {
    enter=Math.max(enter,(z>0?north:south)/z)
    out=Math.min(out,(z>0?south:north)/z)
    if(enter>out) return 1
  }
  if(Math.abs(y)<.000001) {
    if(low>0||high<0) return 1
  } else {
    enter=Math.max(enter,(y>0?low:high)/y)
    out=Math.min(out,(y>0?high:low)/y)
  }
  return enter<=out?enter:1
}

function blocked(g:Tide,a:Vec3,b:Vec3,r:number=.025) {
  let length=1
  const xmin=Math.min(a.x,b.x)-r,xmax=Math.max(a.x,b.x)+r
  const zmin=Math.min(a.z,b.z)-r,zmax=Math.max(a.z,b.z)+r
  const ymin=Math.min(a.y,b.y)-r,ymax=Math.max(a.y,b.y)+r
  for(const k of WALLS) {
    if(k[0]>xmax||k[2]<xmin||k[1]>zmax||k[3]<zmin||k[4]>ymax||k[5]<ymin) continue
    length=Math.min(length,obstruction(a,b,k,r))
  }
  if(g.s.gate<.89) length=Math.min(length,obstruction(a,b,GATES.ward,r))
  if(g.s.draw<.89) length=Math.min(length,obstruction(a,b,GATES.shortcut,r))
  if(g.s.entrance<.89) length=Math.min(length,obstruction(a,b,GATES.arena,r))
  return length
}

function visible(g:Tide,a:Fighter,b:Fighter) {
  return blocked(g,chest(a),chest(b),.028)>=1
}

function solidAt(x:number,y:number,z:number,r:number,h:number,k:number[]) {
  if(k[4]>y+h || k[5]<y+.20 || x+r<k[0] || x-r>k[2] || z+r<k[1] || z-r>k[3]) return false
  const u=x-limit(x,k[0],k[2]),v=z-limit(z,k[1],k[3])
  return u*u+v*v<r*r
}

function walkable(g:Tide,f:Fighter,x:number,z:number) {
  const i=deckAt(x,f.y,z,.32)
  if(i<0) return false
  const r=f.info.radius,h=f.info.height
  const y=heightAt(FLOORS[i],x,z)
  for(const k of WALLS) if(solidAt(x,y,z,r,h,k)) return false
  if(g.s.gate<.89 && solidAt(x,y,z,r,h,GATES.ward)) return false
  if(g.s.draw<.89 && solidAt(x,y,z,r,h,GATES.shortcut)) return false
  if(g.s.entrance<.89 && solidAt(x,y,z,r,h,GATES.arena)) return false
  // A clear lip at the breach takes a harpoon. Walking to it never falls in.
  if(y>9.75 && y<10.25 && z>=-11 && z<=-5 && x>4-r && x<11+r) return false
  f.x=x; f.y=y; f.z=z
  return true
}

function moveBy(g:Tide,f:Fighter,x:number,z:number) {
  const n=Math.max(1,Math.ceil(Math.max(Math.abs(x),Math.abs(z))/.16))
  const dx=x/n,dz=z/n
  for(let i=0;i<n;i++) {
    if(walkable(g,f,f.x+dx,f.z+dz)) continue
    // Keep tangent travel when running along a wall.
    if(Math.abs(dx)>.00001) walkable(g,f,f.x+dx,f.z)
    if(Math.abs(dz)>.00001) walkable(g,f,f.x,f.z+dz)
  }
}

function motor(g:Tide,f:Fighter,yaw:number,speed:number,acceleration:number) {
  const u=f.vx,v=f.vz
  const a=Math.sin(yaw)*speed-u,b=-Math.cos(yaw)*speed-v
  const k=Math.min(1,acceleration/(60*Math.max(.0001,Math.sqrt(a*a+b*b))))
  f.vx=u+a*k
  f.vz=v+b*k
  f.lean=blend(f.lean,limit(((f.vx-u)*Math.cos(f.yaw)+(f.vz-v)*Math.sin(f.yaw))*2.2,-1,1),.18)
  const x=f.x,z=f.z
  const side=Math.sin(f.slide_yaw)*f.slide,front=-Math.cos(f.slide_yaw)*f.slide
  if(Math.abs(f.vx)+Math.abs(f.vz)+f.slide>.0001) moveBy(g,f,(f.vx+side)/60,(f.vz+front)/60)
  f.slide=toward(f.slide,0,27/60)
  const dx=f.x-x,dz=f.z-z
  if(Math.abs(dx)<.00001) f.vx=0
  if(Math.abs(dz)<.00001) f.vz=0
  const dist=Math.sqrt(dx*dx+dz*dz)
  const stride=1.16*[1,.96,1.12,1.095,1.465][f.info.role]
  const step=dist/castStrideScale(f.info.kind,Math.sqrt(f.vx*f.vx+f.vz*f.vz),lateralMotion(f))
  f.step=Number(Math.floor((f.gait+step)/stride)!==Math.floor(f.gait/stride))
  f.gait+=step
}

function separate(g:Tide) {
  if(crossing(g)) return
  for(let i=0;i<g.actors.length;i++) {
    const a=g.actors[i]
    if(!a.hp || (i>0 && !a.alert)) continue
    for(let j=i+1;j<g.actors.length;j++) {
      const b=g.actors[j]
      if(!near(a,b,1.6)) continue
      // The torso is still upright for the first half of a fall.
      // Let the diver pass as the body settles, without a posthumous push.
      if(!b.hp && (b.act!==Act.dead || fraction(b)>=.72)) continue
      const d=dist2(a,b)
      const room=b.hp?1:1-spanTime(fraction(b),.49,.72)
      const reach=(a.info.radius+b.info.radius+.065)*room
      if(d>=reach) continue
      const n=(reach-d)/Math.max(.0001,d)
      const x=d<.0001?reach:(a.x-b.x)*n,z=(a.z-b.z)*n
      const share=!b.hp?0:boss(b)?.84:i===0?.34:.5
      if(share) moveBy(g,a,x*share,z*share)
      moveBy(g,b,-x*(1-share),-z*(1-share))
    }
  }
}

function lift(g:Tide,name:string,t:number,depth:number=0) {
  for(const part of PARTS[name]) {
    const body=g.w.body(part[0])!
    const x=part[4]+part[1]*t,y=part[5]+part[2]*t,z=part[6]+part[3]*t+depth
    // A skip steps straight to the end stop. The last visible frame must
    // put every mechanism at the very same coordinates after a full cut.
    if(g.s.mode===Mode.end ||
       Math.abs(body.position.x-x)+Math.abs(body.position.y-y)+Math.abs(body.position.z-z)>.00001)
      body.place(x,y,z)
  }
}
function machinery(g:Tide) {
  const s=g.s
  s.gate=toward(s.gate,Number(s.bells===3),1/94)
  s.draw=toward(s.draw,s.shortcut,1/72)
  lift(g,'ward',glide(s.gate))
  lift(g,'fire_seal',glide(s.gate),(s.bells&1)?.263:0)
  lift(g,'rain_seal',glide(s.gate),(s.bells&2)?.263:0)
  lift(g,'shortcut',glide(s.draw))
  lift(g,'arena',glide(s.entrance))
  lift(g,'forge',Number((s.bells&1)>0))
  lift(g,'cloister',Number((s.bells&2)>0))
  lift(g,'relic',s.relic)
  lift(g,'flood',glide(s.flood))
  lift(g,'break',glide(s.sluice))
  if(PARTS.quench) lift(g,'quench',Number(s.choice===1)*(1-s.flood))
  if(s.choice) {
    const handle=PARTS[s.choice===1?'blue_handle':'gold_handle'][0][0]
    const angle=.5*castSluiceAngle(sluiceTime(s))
    g.w.body(handle)!.turn(Math.sin(angle),0,0,Math.cos(angle))
    // The sea reaches each row of windows at a different height. The
    // steeple is the last light to go. A skip commits the final waterline.
    const u=s.choice===1?0:s.mode===Mode.end?1:unit((s.age-1-SHORE-20)/138)
    lift(g,'surge',u)
    const rows=[.263,.345,.446,.534,.646,.819]
    for(let i=0;i<rows.length;i++) {
      const name='hearth_'+i
      const glow=1-spanTime(u,rows[i],rows[i]+.024)
      if(g.w.value(name)!==glow) g.w.set(name,glow)
    }
  }
}
