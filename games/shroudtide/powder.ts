// The last sighting fixes a line. The barrel, ball, dust and wound all
// use it, including when a diver runs toward or away from the gun.
function powderAim(f:Row){
  const hand=offset(f,f.yaw,.209,1.399,.461)
  const target=pt(f.tx,f.ty+.947,f.tz)
  const yaw=bearing(hand,target),gap=planGap(hand,target),dy=target.y-hand.y
  const lift=.077,len=Math.hypot(gap,dy)
  const pitch=Math.atan2(dy,gap)-Math.asin(lift/Math.max(len,lift))
  // The bore sits above the grip. Rotate that offset with the rifle.
  const stock=offset(hand,yaw,0,lift*Math.cos(pitch),-lift*Math.sin(pitch))
  const along=(length:number)=>offset(stock,yaw,0,length*Math.sin(pitch),length*Math.cos(pitch))
  return {hand,yaw,pitch,stock,muzzle:along(1.197),far:along(blows[2].reach-.461)}
}

// The castle has stepped landings and tilted decks, with gaps between.
// Intersect the actual slope only inside the rectangle that supports it.
function powderFloor(map:Port,a:Place,b:Place){
  let limit=1
  for(const s of map.floors){
    const slope=(s.y1-s.y0)/(s.z1-s.z0)
    const start=a.y-s.y0-(a.z-s.z0)*slope
    const end=b.y-s.y0-(b.z-s.z0)*slope
    if(start<0||end>0||start<=end)continue
    const t=start/(start-end)
    if(t>=limit)continue
    const p=towards(a,b,t)
    if(p.x>=s.x0&&p.x<=s.x1&&p.z>=s.z0&&p.z<=s.z1)limit=t
  }
  return limit
}

// First entry into the diver's upright body, parameterised from the muzzle.
// The wall and deck limit is exclusive. A shot cannot pass through cover.
function powderEntry(a:Place,b:Place,d:Place,limit:number){
  const dx=b.x-a.x,dy=b.y-a.y,dz=b.z-a.z
  const x=a.x-d.x,z=a.z-d.z,r=.346+.034
  const width=dx*dx+dz*dz,near=x*dx+z*dz,c=x*x+z*z-r*r
  let enter=0,exit=limit
  if(width<1e-12){
    if(c>0)return -1
  }else{
    const det=near*near-width*c
    if(det<0)return -1
    const root=Math.sqrt(det)
    enter=Math.max(enter,(-near-root)/width)
    exit=Math.min(exit,(-near+root)/width)
  }
  const low=d.y+.06-a.y,high=d.y+1.79-a.y
  if(Math.abs(dy)<1e-9){
    if(low>0||high<0)return -1
  }else{
    enter=Math.max(enter,Math.min(low/dy,high/dy))
    exit=Math.min(exit,Math.max(low/dy,high/dy))
  }
  return enter<=exit&&enter<limit?enter:-1
}

function powderPath(g:Deck,f:Row){
  const {stock,muzzle,far}=powderAim(f)
  const blocked=clip(g,stock,muzzle,.034)
  if(blocked<1)return {end:towards(stock,muzzle,blocked),hit:false}
  const limit=Math.min(clip(g,muzzle,far,.034),powderFloor(g.map,muzzle,far))
  const t=powderEntry(muzzle,far,g.d,limit)
  return {end:towards(muzzle,far,t<0?limit:t),hit:t>=0}
}
