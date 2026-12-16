// Lay a line between two sockets. The outside pieces use native spans so they
// meet the actual sockets after physics. Estimate only the intermediate guides.
function layLine(w:World, a:Vec3, b:Vec3, paid:number) {
  const c=setup(), line=c.line, n=line.sections
  const dx=b.x-a.x, dz=b.z-a.z
  const spare=paid-norm(along(b,a,-1))
  const height=line.radius*Math.sqrt(1+c.grade*c.grade)
  const floor=(z:number)=>c.deck-Math.max(0,-z-c.slip)*c.grade+height
  // A chord spanning the change of grade can clip the lip even when its
  // ends clear the concrete. Lift both ends by the shortfall at the lip.
  function bridge(z:number,next:number) {
    const u=z+c.slip, v=next+c.slip
    return u*v<0 ? -c.grade*u*v/Math.abs(z-next) : 0
  }
  // Under load, the winch model supplies the elastic extension. In this
  // common case there is no slack to distribute or water to sample.
  if(spare<=0) {
    for(let i=1;i<n;i++) {
      const p=mix(a,b,i/n)
      const road=floor(p.z)+Math.max(bridge(p.z,p.z-dz/n),bridge(p.z,p.z+dz/n))
      w.body(line.first+i-1)!.place(p.x,Math.max(road,p.y),p.z)
    }
    return 0
  }

  // The foam collars also displace water. Interpolate the actual two
  // triangles of each sea mesh cell and cache their shared vertices.
  const grid=96/c.seaGrid, heights:{[id:number]:number}={}
  function vertex(i:number,j:number) {
    const id=i+c.seaGrid*j // The line reaches at most 24 m of this 96 m patch.
    if(heights[id]===undefined) heights[id]=swell(i*grid,j*grid+160,c)
    return heights[id]
  }
  function support(x:number,z:number,road:number) {
    if(road>c.sea+.6) return road
    const u=x/grid, v=(z-160)/grid
    const i=Math.floor(u), j=Math.floor(v), s=u-i, t=v-j
    const wave=vertex(i+1,j)*Math.min(s,1-t)+vertex(i,j+1)*Math.min(1-s,t)+
             (s+t<=1 ? vertex(i,j)*(1-s-t) : vertex(i+1,j+1)*(s+t-1))
    return Math.max(road,wave+.021)
  }
  const ha=a.y-support(a.x,a.z,floor(a.z)), hb=b.y-support(b.x,b.z,floor(b.z))
  // At high payout let each turn curl back on itself. This gradually
  // disappears as the operator winds the line in.
  const roll=ramp(spare,1.6,8)
  const reach=Math.min(.25,(1.25-.4*roll)/Math.max(1,Math.sqrt(dx*dx+dz*dz)))
  const guides:{p:Vec3,drop:number,road:number,lift:number,rest:number,wave:number}[]=[]
  let full=0, across=0, last=0
  for(let i=1;i<n;i++) {
    const u=i/n
    const head=Math.max(0,1-u/reach), tail=Math.max(0,1-(1-u)/reach)
    // Let both ends drape down onto the deck. Only the supported middle
    // can fold sideways. The amplitude vanishes at both touchdown points.
    const v=Math.max(0,Math.min(1,(u-reach)/(1-2*reach)))
    // Space four bends unevenly. Linger around the extremes so each
    // turn gets several guides, and ease their size along the line.
    const t=2*Math.PI*v, angle=2*t+.09*Math.sin(t)+.21*(Math.cos(t)-1)
    const phase=angle+.15*Math.sin(2*angle)
    const fade=ramp(v,0,.13)*ramp(1-v,0,.13)
    const curl=-.042*Math.sin(2*phase)*fade
    const wave=Math.sin(phase)*(.87+.25*Math.sin(t-.54))*fade
    const p={x:a.x+dx*u,y:a.y+(b.y-a.y)*u,z:a.z+dz*(u+(1-2*reach)*curl*roll)}
    const lift=ha*head*head+hb*tail*tail
    guides.push({p,drop:4*u*(1-u),road:floor(p.z),lift,rest:0,wave})
    across+=Math.abs(wave-last)
    last=wave
  }
  for(let i=0;i<guides.length;i++) {
    const guide=guides[i], p=guide.p
    const before=i ? guides[i-1].p.z : a.z
    const after=i+1<guides.length ? guides[i+1].p.z : b.z
    guide.road+=Math.max(bridge(p.z,before),bridge(p.z,after))
    guide.rest=support(p.x,p.z,guide.road)+guide.lift
    full=Math.max(full,(p.y-guide.rest)/guide.drop)
  }
  let deepest=0
  function measure(sag:number,width:number,place=false) {
    let length=0, px=a.x, py=a.y, pz=a.z
    for(let i=0;i<guides.length;i++) {
      const {p,drop,road,lift,rest,wave}=guides[i]
      const x=p.x+width*wave, z=p.z
      // An immersed end may pull the first float below the surface.
      const hanging=rest>p.y ? p.y+sag*(rest-p.y) : Math.max(rest,p.y-full*sag*drop)
      const y=Math.max(road,width && wave ? support(x,z,road)+lift : hanging)
      const dx=x-px, dy=y-py, dz=z-pz
      length+=Math.sqrt(dx*dx+dy*dy+dz*dz)
      px=x
      py=y
      pz=z
      if(place) {
        w.body(line.first+i)!.place(x,y,z)
        deepest=Math.max(deepest,p.y-y)
      }
    }
    return length+norm(along(b,{x:px,y:py,z:pz},-1))
  }
  // Match the sum of the actual chords. Solve for hanging length first,
  // then lay the excess back and forth along the supported part.
  let length=measure(1,0)
  const settled=paid>length
  // The accumulated lateral travel alone brackets the paid length.
  let lo=0, hi=settled ? (paid+Math.abs(dx))/(across+Math.abs(last)) : 1
  let lastStep=settled ? 0 : 1, step=hi/2
  for(let i=0;i<24;i++) {
    const current=settled ? measure(1,step) : measure(step,0)
    if(Math.abs(current-paid)<.0001) break
    if(current<paid) lo=step
    else hi=step
    // Use the last two measurements to converge quickly. Bisect if an
    // estimate leaves the bracket or a sharp change of slope stalls it.
    const next=current===length ? lo : step+(paid-current)*(step-lastStep)/(current-length)
    lastStep=step
    length=current
    step=i<6 && next>lo && next<hi ? next : (lo+hi)/2
  }
  measure(settled ? 1 : step,settled ? step : 0,true)
  return deepest
}
