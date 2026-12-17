// The same slabs used to build the glTF supply the support height. The
// solver walks the union of their footprints, not a series of fenced rooms.
function ground(area:District,x:number,z:number) {
  for(const a of area.ground) {
    if(x>=a[0]&&z>=a[1]&&x<=a[2]&&z<=a[3])
      return lerp(a[4],a[5],(z-a[1])/(a[3]-a[1]));
  }
  return -1000;
}
function free(g:Frame,x:number,z:number,y:number,r:number) {
  if(y<-900 || (g.s.stage===5 && x*x+z*z>(19-r)*(19-r)))return false;
  const h=g.area;
  if(r>0 && (ground(h,x-r,z)<-900 || ground(h,x+r,z)<-900 ||
             ground(h,x,z-r)<-900 || ground(h,x,z+r)<-900))return false;
  for(const a of g.blocks) {
    if(x<a[0]-r || z<a[1]-r || x>a[2]+r || z>a[3]+r || y>a[5] || y+1.6<a[4])continue;
    const dx=x-sat(x,a[0],a[2]), dz=z-sat(z,a[1],a[3]);
    if(dx*dx+dz*dz<=r*r)return false;
  }
  return true;
}
function placeHere(g:Frame,p:Place,dx:number,dz:number,r:number) {
  const x=p.x+dx,z=p.z+dz,y=ground(g.area,x,z);
  if(Math.abs(y-p.y)>.28 || !free(g,x,z,y,r))return false;
  p.x=x;p.y=y;p.z=z;
  return true;
}
function walkBy(g:Frame,p:Place,dx:number,dz:number,r:number) {
  if(dx===0&&dz===0)return;
  // Sweep in short steps even for bursts or a heavy hit.
  const n=Math.max(1,Math.ceil(length2(dx,dz)/.16));
  dx/=n;dz/=n;
  for(let i=0;i<n;i++) {
    if(placeHere(g,p,dx,dz,r))continue;
    const side=Math.abs(dx)>Math.abs(dz);
    if(side && dx && placeHere(g,p,dx,0,r))continue;
    if(dz && placeHere(g,p,0,dz,r))continue;
    if(!side && dx && placeHere(g,p,dx,0,r))continue;
    break;
  }
}
function drive(g:Frame,p:Place,heading:number,speed:number,radius:number) {
  walkBy(g,p,-Math.sin(heading)*speed/60,-Math.cos(heading)*speed/60,radius);
}

// Use the width of the actual cross street. A traveller beside the
// second row of trees has already passed the opening in the parapet.
function crossing(g:Frame) {
  const street=g.area.ground[g.area.props.crossing];
  const north=street[1],south=street[3],mid=(north+south)/2;
  const z=g.hero.z;
  return {north,south,mid,past:z<north+.65,before:z>south-.65};
}

// Segment vs a padded architectural box. The interval is in fractions of
// the query. A zero direction on an axis is a parallel slab test.
function barrier(box:number[],from:Place,to:Place,pad:number) {
  let lo=0,hi=1;
  for(let i=0;i<3;i++) {
    const start=i===0?from.x:i===1?from.z:from.y;
    const end=i===0?to.x:i===1?to.z:to.y;
    const near=box[i===2?4:i]-pad,far=box[i===2?5:i+2]+pad;
    if(Math.abs(start-end)<.00001) {
      if(start<near||start>far)return 1;
    } else {
      const t0=(near-start)/(end-start),t1=(far-start)/(end-start);
      lo=Math.max(lo,Math.min(t0,t1));hi=Math.min(hi,Math.max(t0,t1));
      if(lo>hi)return 1;
    }
  }
  return lo;
}
function viewLimit(g:Frame,from:Place,to:Place,pad:number) {
  let limit=1;
  for(const box of g.blocks)limit=Math.min(limit,barrier(box,from,to,pad));
  return limit;
}
function clear(g:Frame,a:Place,b:Place) {
  return viewLimit(g,above(a,1),above(b,1),.05)===1;
}
function routeClear(g:Frame,a:Place,b:Place,r:number) {
  if(viewLimit(g,above(a,.65),above(b,.65),r)<1)return false;
  const n=Math.ceil(dist(a,b)/.8);
  let y=a.y;
  for(let i=1;i<n;i++) {
    const x=lerp(a.x,b.x,i/n),z=lerp(a.z,b.z,i/n);
    const h=ground(g.area,x,z);
    if(Math.abs(h-y)>.4||!free(g,x,z,h,r))return false;
    y=h;
  }
  return Math.abs(y-b.y)<.45;
}

// Try the short sides of obstructing stonework. If there is a gap in
// the road, do not charge through open air to meet the player.
function pursue(g:Frame,f:Agent,dest:Place,r:number,speed:number) {
  const heading=headingTo(f,dest);
  let steer=heading;
  const from=above(f,.7),to=above(dest,.7);
  let near=1,wall:number[]|undefined;
  for(const a of g.blocks) {
    const t=barrier(a,from,to,r+.02);
    if(t<near){ near=t;wall=a }
  }
  if(wall && dist(dest,f)>1.1) {
    let best=1e5;
    for(const x of [wall[0]-r-.14,wall[2]+r+.14]) {
      for(const z of [wall[1]-r-.14,wall[3]+r+.14]) {
        const via=vec(x,ground(g.area,x,z),z);
        if(dist(f,via)<.08 || !routeClear(g,f,via,r*.95))continue;
        const cost=dist(f,via)+dist(via,dest)+(clear(g,via,dest)?0:6);
        if(cost<best){ best=cost;steer=headingTo(f,via) }
      }
    }
  }
  drive(g,f,steer,speed,r);
}
function separate(g:Frame,a:Agent,b:Agent,ra:number,rb:number,weight:number) {
  const d=dist(a,b), overlap=ra+rb-d;
  if(overlap<=0||Math.abs(a.y-b.y)>1.6)return;
  const dx=d>.0001?(a.x-b.x)*overlap/d:overlap,dz=d>.0001?(a.z-b.z)*overlap/d:0;
  walkBy(g,a,dx*weight,dz*weight,ra);
  walkBy(g,b,-dx*(1-weight),-dz*(1-weight),rb);
}
function settle(g:Frame) {
  for(let i=0;i<g.foes.length;i++) {
    const a=g.foes[i];
    const kind=g.area.enemies[i].kind,r=foeSize[kind];
    if(a.hp<=0) {
      // The falling figure gives way. It cannot stop or push the player.
      if(a.mode===FADING && a.age>=2 && a.age<53 && kind!=="cantor")
        separate(g,g.hero,a,.38,r,0);
      continue;
    }
    const moving=g.hero.mode===DASH;
    if(!moving)separate(g,g.hero,a,.38,r,kind==="cantor"?1:.51);
    for(let j=0;j<i;j++) {
      const b=g.foes[j];
      if(b.hp>0)separate(g,a,b,r,foeSize[g.area.enemies[j].kind],.5);
    }
  }
}
function travel(a:Agent,prev:Place,step:number) {
  const dx=a.x-prev.x,dz=a.z-prev.z;
  a.vx=60*dx;a.vz=60*dz;
  const distance=length2(dx,dz);
  a.phase=(a.phase+TAU*distance/(step||Math.min(3.35,1.37+19.2*distance)))%TAU;
}
