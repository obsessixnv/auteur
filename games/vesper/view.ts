// Camera tracks live poses. Coordinates here describe a dolly, never a
// background image. The same geometry is present when control returns.
function pair(eye:Place,focus:Place) { return {eye,focus} }
function orbit(p:Place,yaw:number,side:number,y:number,d:number,h:number) {
  return pair(relative(p,yaw,side,y,d),above(p,h));
}
function introCamera(g:Frame) {
  const {s,hero:h}=g;
  const n=s.elapsed;
  if(s.stage===1) {
    // Match the eclipsed moon in the foundry arch to the glass of the far gate.
    if(n<78) {
      const t=n/78;
      const u=.41*t+.59*ease(t);
      return pair(vec(lerp(1.38,-.3,u),lerp(10.36,6.63,u),lerp(106.334,113.32,u)),
                  vec(0,lerp(11.255,9.33,u),95.678));
    }
    if(n<147) {
      const t=(n-78)/69;
      const u=.43*t+.57*ease(t);
      return pair(vec(lerp(-1.073,.58,u),lerp(7.914,5.48,u),lerp(31.52,40.86,u)),
                  vec(0,lerp(11.271,9.373,u),0));
    }
    // Return to the pilgrim's street on the same axis.
    const t=(n-147)/125;
    const u=.29*t+.71*ease(t);
    const start=vec(-1.865,14.028,131.388);
    const end=relative(h,h.yaw,.5,2.1,-3.84);
    const path=slide(start,end,u);
    const j=ease(n/272);
    const arm=relative(h,h.yaw,lerp(-3,.5,j),lerp(4.5,2.1,j),lerp(1,-3.84,j));
    const eye=slide(path,arm,ease((n-232)/36));
    const settle=ease((n-179)/90);
    const offset=5.811/(eye.z-96);
    return pair(eye,vec(eye.x+lerp(-eye.x*offset,-.205,settle),
                        eye.y+lerp((6.41-eye.y)*offset,-1.06,settle),eye.z-5.811));
  }
  if(s.stage===3) {
    // Drop from the Ferryman to his grille, then pull the same line back
    // across the landing until the pilgrim is in the playable frame.
    if(n<132) {
      const t=n/132;
      const u=.46*t+.54*ease(t);
      return pair(vec(lerp(-2.279,2.18,u),lerp(5.561,1.117,u),lerp(46.676,57.917,u)),
                  vec(0,lerp(7.952,4.43,u),36.28));
    }
    const t=(n-132)/140;
    const u=1-(1-t)*(1-t),v=ease(t);
    const shoulder=vec(lerp(2.351,.5,u),lerp(1.774,3.10,v),lerp(116.474,121.84,u));
    // Ease onto the normal starting arm so followEye has the same history.
    const j=ease(n/272);
    const arm=relative(h,h.yaw,lerp(-3,.5,j),lerp(4.5,2.1,j),lerp(1,-3.84,j));
    const eye=slide(shoulder,arm,ease((n-238)/30));
    return pair(eye,vec(eye.x+lerp(-.086,-.205,v),
                        eye.y+lerp(1.114,-1.06,v),eye.z-5.811));
  }
  if(s.stage===4) {
    // The broken hour hand, the eclipse, the first flight.
    if(n<81) {
      const t=n/81;
      const u=0.47*t+0.53*ease(t);
      return pair(vec(lerp(-15.74,-9.243,u),lerp(6.632,2.073,u),lerp(68.24,73.187,u)),
                  vec(lerp(-9.339,-6.3,u),lerp(8.668,4.031,u),lerp(60.653,60.889,u)));
    }
    if(n<169) {
      const t=(n-81)/88;
      const u=0.38*t+0.62*ease(t);
      return pair(vec(lerp(-26.48,-18.91,u),lerp(2.117,-.6,u),lerp(89.41,81.631,u)),
                  vec(lerp(-11.831,-6.348,u),lerp(7.777,3.126,u),lerp(60.337,60.74,u)));
    }
    // Rise behind the traveller and match the moving shoulder camera.
    const t=(n-169)/102;
    const u=.29*t+.71*ease(t);
    const j=ease(n/272);
    const arm=relative(h,h.yaw,lerp(-3,.5,j),lerp(4.5,1.98,j),lerp(1,-3.84,j));
    const a=t*t*t;
    const eye=vec(lerp(-9.24,arm.x,u),lerp(-3.59,arm.y,ease(t)),
                  lerp(111.368,arm.z,a*a*a));
    const k=ease((n-198)/70);
    const scale=5.811/(eye.z-60);
    return pair(eye,vec(eye.x+lerp((-6-eye.x)*scale,-0.205,k),
                        eye.y+lerp((2.26-eye.y)*scale,-1.055,k),eye.z-5.811));
  }
  if(s.stage>0) {
    const u=ease(n/272);
    return pair(relative(h,h.yaw,lerp(-3,.5,u),lerp(4.5,2.1,u),lerp(1,-3.84,u)),
                relative(h,h.yaw,.12,1.3,lerp(0,1.7,u)));
  }
  if(!s.started) {
    const glide=Math.sin(g.w.tick*.0035);
    return pair(vec(-1.28+glide*.74,1.6+glide*.16,53),vec(0,12.25,0));
  }
  return overtureCamera(g);
}
function filmCamera(g:Frame) {
  const {s,hero:h}=g;
  const f=g.foes[0],n=s.elapsed,t=sat(n/chapterLength(g));
  if(s.film===INTRO)return introCamera(g);
  if(s.film===RETURN) {
    const u=ease(t);
    return orbit(h,h.yaw+.37*(1-u),.48,4.2-2.13*u,-3.84,1.2);
  }
  if(s.film===BEGIN_BOSS)return codaArrival(g);
  if(s.film===REVEAL)return codaReveal(g);
  if(s.film===LAMENT) {
    if(n<243)return orbit(f,f.yaw-.4+.94*t,.2,2.33,6.37,3.42-1.7*t);
    if(n<485)return orbit(f,f.yaw+.92,.92,1.2,6.85-4*t,2.87-2.2*t);
    return pair(relative(f,f.yaw,-4+3*t,1.4+4*t,6.6),slide(above(f,1.4),above(h,1.36),ease(3*t-2)));
  }
  if(s.film===DAWN)return codaCamera(g);
  return orbit(h,h.yaw,.47,2.01,-3.88,1.39);
}
// The camera has a narrower path than the character. Small posts can
// stand on a low walk blocker, and a wall can pass within reach on a turn.
// Ease inward before a corner crosses the boom and let it back out slowly.
function walkLens(g:Frame,shoulder:Place,end:Place,pad=1) {
  const x=end.x-shoulder.x,y=end.y-shoulder.y,z=end.z-shoulder.z;
  const span=Math.max(.001,length2(x,z));
  const size=length2(span,y);
  let stop=1;
  for(const a of g.blocks) {
    // Reject far boxes before sampling the margin around a wall.
    if(barrier(a,shoulder,end,1.94)===1)continue;
    stop=Math.min(stop,barrier(a,shoulder,end,.26));
    // Keep the full safety margin when backing towards stone. The
    // character can round a column several ticks before the eye does.
    const rx=shoulder.x-sat(shoulder.x,a[0],a[2]);
    const rz=shoulder.z-sat(shoulder.z,a[1],a[3]);
    const away=(rx*x+rz*z)/(span*Math.max(.001,length2(rx,rz)));
    const taper=ease((away+.45)/.57);
    // Give a column that reaches above the head more turning room.
    const space=a[5]>shoulder.y+1.3?Math.max(pad,.61):pad;
    for(let i=1;i<12 && i/12<stop;i++){
      const t=i/12;
      const px=shoulder.x+x*t, py=shoulder.y+y*t, pz=shoulder.z+z*t;
      const dx=Math.max(a[0]-px,px-a[2],0);
      const dz=Math.max(a[1]-pz,pz-a[3],0);
      const dy=Math.max(a[4]-py,py-a[5],0);
      // Narrow the comfort margin near the pivot. A wall alongside an
      // elbow can be well clear of the lens. The solid test above still
      // applies along the entire path, including the first few centimetres.
      const d=Math.max(0,Math.sqrt(dx*dx+dy*dy+dz*dz)-.21)/(space*lerp(1,Math.min(1,1.86*t),taper));
      stop=Math.min(stop,t+(1.33*d+2.6*d*d)/size);
    }
  }
  for(const a of g.area.posts){
    const dx=a[0]-shoulder.x,dz=a[1]-shoulder.z;
    if(dx*dx+dz*dz>(span+2.9)*(span+2.9))continue;
    const t=(dx*x+dz*z)/(span*span);
    if(t<-.21)continue;
    // Measure clearance beyond the shoulder. The closest point on an
    // infinite line can be in front of the traveller as a post passes.
    const u=sat(t,.42/span,1),h=shoulder.y+y*u;
    const margin=length2(dx-u*x,dz-u*z)-a[4];
    const above=Math.max(a[2]-h,h-a[3]);
    const cone=lerp(1,sat(1.86*t,.16,1),ease((.215-t)/.164));
    const weight=ease(Math.max((margin-.31)/(1.63*cone*pad),(above-.33)/(1.75*cone*pad),(-.015-t)*5));
    const at=sat(t-(a[4]+.51)/span,.021,1);
    stop=Math.min(stop,lerp(at,1,weight));
  }
  return stop;
}
function followEye(g:Frame,shoulder:Place,end:Place) {
  const last=g.w.view(90)!.position;
  const arm=dist(last,shoulder);
  let stop=walkLens(g,shoulder,end);
  // Leave manual orbit alone unless the camera is pinned against a wall.
  const manual=g.s.camera_relax && g.hero.lock<0;
  if(g.hero.hp>0 && arm<8 && g.s.stage!==5 && (!manual || stop<.52)) {
    const radius=dist(shoulder,end);
    const heading=headingTo(end,shoulder);
    // Keep an eye on the side we are already using, even when the arm
    // has shortened. Prefer rotating around a post to flying over it.
    const prior=sat(wrap(headingTo(last,shoulder)-heading),-1.42,1.42);
    // Make room for a threat that would vanish behind the head or cloak.
    const {hero:h}=g;
    const reach=3.54;
    let gap=reach,bearing=0;
    for(let i=0;i<g.foes.length;i++) {
      const f=g.foes[i];
      if(f.hp<=0 || g.area.enemies[i].kind==="cantor" || (h.lock>=0 && h.lock!==i))continue;
      const d=dist(h,f);
      if(d<gap) {
        const a=wrap(headingTo(h,f)-heading);
        if(Math.abs(a)<1.42) {bearing=a;gap=d}
      }
    }
    const weight=manual?0:.81*ease((reach-gap)/.83);
    const penalty=(u:number)=>weight*ease(1-Math.abs(Math.sin(bearing-u))*gap/.91);
    if(stop<.92 || Math.abs(prior)>.008 || penalty(0)>0) {
      const spacing=.218, momentum=.12, clearance=.23;
      let best=stop-momentum*Math.abs(prior)-penalty(0);
      let offset=0;
      const at=(u:number)=>relative(shoulder,heading+u,0,end.y-shoulder.y,-radius);
      for(let d=spacing;d<1.55;d+=spacing) {
        for(const u of [-d,d]) {
          const cost=.197*Math.abs(u)+momentum*Math.abs(u-prior)+penalty(u);
          if(1-cost<best)continue;
          const quality=walkLens(g,shoulder,at(u),clearance)-cost;
          if(quality>best) {best=quality;offset=u}
        }
      }
      const shift=prior+sat((offset-prior)*.123,-.04,.04);
      const to=at(shift);
      const next=walkLens(g,shoulder,to,clearance);
      if(next>stop-.13 || next>.79) {end=to;stop=next}
    }
  }

  const span=Math.max(.001,dist(shoulder,end));
  if(arm<8)stop=Math.min(stop,(arm+.207)/span);
  const eye=slide(shoulder,end,sat(stop-.012,.032,1));
  if(stop<.74)eye.y+=2*(1-ease(stop/.74));
  // The previous view already includes this rise. Apply it before
  // limiting travel so it never accumulates from one frame to the next.
  if(g.hero.hp<=0)eye.y+=2*ease(g.hero.age/90);
  // Limit a large retract on a fast turn while the intermediate
  // position is still clear. Solid surfaces always take priority.
  const dx=eye.x-last.x,dy=eye.y-last.y,dz=eye.z-last.z;
  const jump=Math.sqrt(dx*dx+dy*dy+dz*dz);
  if(jump>.619 && arm<8.5) {
    // If the shortest path would cut through a corner, first shorten
    // the previous arm. This keeps the pivot in sight while the eye
    // moves past the edge. A solid surface overrides the travel limit.
    const advance=slide(last,eye,.619/jump);
    if(viewLimit(g,shoulder,advance,.17)===1)return advance;
    for(const u of [.55,.25,0]) {
      const along=slide(last,advance,u);
      const size=length2(dist(along,shoulder),along.y-shoulder.y);
      const pull=slide(along,shoulder,Math.min(.83,(1-u)*.619/size));
      if(viewLimit(g,shoulder,pull,.17)===1)return pull;
    }
    // When a dash clears a pillar, look along the tangent before pulling
    // the whole boom in. The new sightline must still clear solid stone.
    const heading=headingTo(last,eye);
    for(const radius of [.619,.824]) {
      for(let j=1;j<=12;j++) {
        const d=(j%2?1:-1)*Math.ceil(j/2)*TAU/12;
        const trial=relative(last,heading+d,0,0,radius);
        if(viewLimit(g,shoulder,trial,.17)===1)return trial;
      }
    }
  }
  return eye;
}
function gameplayCamera(g:Frame) {
  const {s,hero:h,key:k}=g;
  const x=Number(k.held("orbit_right"))-Number(k.held("orbit_left"))+.001*k.value("view_x");
  const y=Number(k.held("look_down"))-Number(k.held("look_up"))+.001*k.value("view_y");
  const mx=k.value("look_x"),my=k.value("look_y");
  const input=!!(x||y||mx||my);
  if(input) {s.camera_relax=116;s.center=0}
  const look=h.lock>=0;
  // Hold a fall in the frame until the player turns to leave. Dragging
  // the wide fighting boom around a corner can put it inside a balcony.
  const melee=g.foes.some(f=>(f.hp>0||!s.camera_relax && f.mode===FADING && f.age<78) && dist(h,f)<5);
  if(look && h.hp>0) {
    const desired=headingTo(h,g.foes[h.lock]);
    s.cam_yaw=turnHeading(s.cam_yaw,desired,sat(.16*Math.abs(wrap(desired-s.cam_yaw)),.018,.143));
  } else {
    s.cam_yaw=wrap(s.cam_yaw-.049*x-.0023*mx);
    if(s.center) {
      s.cam_yaw=turnHeading(s.cam_yaw,h.yaw,.16);
      s.tilt=lerp(s.tilt,.116,.16);
      if(Math.abs(wrap(h.yaw-s.cam_yaw))<.035)s.center=0;
    }
  }
  s.tilt=sat(s.tilt+.032*y+.0019*my,-.64,1.04);
  const xz=length2(h.vx,h.vz);
  if(!s.camera_relax && !look) {
    const ahead=relative(h,s.cam_yaw,0,0,8);
    const floor=ground(g.area,ahead.x,ahead.z);
    const grade=floor> -900?sat((floor-h.y)/8,-.4,.4):0;
    const flat=s.stage===0&&h.z>38&&Math.abs(s.cam_yaw)<.45?-.105:
      s.stage===4&&h.z>61&&Math.abs(s.cam_yaw)<.54?-.075:.087;
    let desired=sat(flat-.75*grade,-.196,.397);
    if(!s.stage && !has(s.bits,3) && Math.abs(h.x)<16) {
      // Bring the inlaid directions into view before the runner passes
      // the crossing. Leave the horizontal aiming and movement alone.
      const {north,south}=crossing(g);
      const reveal=ease((south+12-h.z)/8)*ease((h.z-north+3)/6)*ease((16-Math.abs(h.x))/6);
      desired=lerp(desired,.118,reveal);
    }
    s.tilt=lerp(s.tilt,desired,xz>.05?.017:.006);
  }
  s.cam_x=lerp(s.cam_x,h.x,.34);s.cam_y=lerp(s.cam_y,h.y,.23);s.cam_z=lerp(s.cam_z,h.z,.34);
  s.zoom=lerp(s.zoom,Number(look||melee),.087);
  const anchor=vec(s.cam_x,s.cam_y,s.cam_z);
  const boss=look&&g.area.enemies[h.lock].kind==="cantor";
  const height=boss?2.29:1.26+.26*s.zoom;
  const tilt=lerp(s.tilt,boss?.214:.329,s.zoom);
  const boom=(boss?7.46:4.29+1.04*s.zoom)+.3*sat((xz-4)*.5);
  const span=boom*Math.cos(tilt);
  const side=.55+(boss?-.32:.41)*s.zoom;
  // A target crossing the shoulder can reverse the desired heading in
  // a few ticks. Keep the view orbit continuous without delaying free look.
  let yaw=s.cam_yaw;
  if(boss) {
    const prev=g.w.view(90)!.position;
    const dx=prev.x-anchor.x,dz=prev.z-anchor.z;
    if(length2(dx,dz)>.57) {
      const was=Math.atan2(dx,dz)-Math.atan2(side,span);
      yaw=turnHeading(was,yaw,.077);
    }
  }
  const shoulder=above(anchor,1.46);
  const end=relative(anchor,yaw,side,height+.48+boom*Math.sin(tilt),-span);
  const eye=followEye(g,shoulder,end);
  eye.y=Math.max(ground(g.area,eye.x,eye.z)+.38,eye.y,h.y+.38);
  const focus=relative(anchor,yaw,side*.56,height-.22-1.82*Math.sin(tilt),1.82*Math.cos(tilt));
  if(look) {
    const f=g.foes[h.lock],a=boss?3.14:1.15;
    focus.y+=sat((a+f.y-h.y-height)*.53,-1.18,1.26)*s.zoom;
  }
  if(h.hp<=0)focus.y-=ease(h.age/63);
  return pair(eye,focus);
}
// The boom can shorten to less than a metre at a corner. Aim farther
// down as the eye lifts, keeping the traveller below the sightline.
function lowerLens(eye:Place,focus:Place,h:Place) {
  const x=focus.x-eye.x,z=focus.z-eye.z;
  const span=Math.max(.001,length2(x,z));
  // A fast reversal can turn the focus before the camera clears stone.
  // Limit the horizontal lead while the traveller is close to either edge.
  const gap=dist(eye,h);
  const a=headingTo(eye,focus);
  const side=wrap(headingTo(eye,h)-a);
  const limit=.375;
  const excessYaw=Math.abs(side)-limit, band=.145;
  const shiftYaw=excessYaw>band?excessYaw:excessYaw<=-band?0:(excessYaw+band)**2/(4*band);
  const offset=a+Math.sign(side)*shiftYaw*ease((gap-.12)/.77);
  if(offset!==a){
    focus.x=eye.x-span*Math.sin(offset);
    focus.z=eye.z-span*Math.cos(offset);
  }
  const front=((h.x-eye.x)*(focus.x-eye.x)+(h.z-eye.z)*(focus.z-eye.z))/span;
  const pitch=Math.atan2(focus.y-eye.y,span);
  const t=ease((gap-4.6)/2.3);
  const ceiling=Math.atan2(h.y+lerp(1.215,1.16,t)-eye.y,front)+lerp(.176,.235,t);
  const excess=pitch-ceiling;
  if(excess>-.07) {
    const shift=excess>=.07?excess:(excess+.07)*(excess+.07)/.28;
    focus.y=eye.y+span*Math.tan(Math.max(-1.44,pitch-shift));
  }
}
// Limit a sudden change in direction even when a pillar has forced the
// eye upward. Use the actual preceding view, including recoil and turns.
// This changes the line of sight only, never the player's steering.
function settleLook(g:Frame,from:Place,focus:Place) {
  const prior=g.w.view(90)!;
  const offset=(p:Place,q:Place)=>vec(p.x-q.x,p.y-q.y,p.z-q.z);
  const unit=(p:Place)=>{
    const d=Math.max(1e-8,Math.hypot(p.x,p.y,p.z));
    return vec(p.x/d,p.y/d,p.z/d);
  };
  const was=unit(offset(prior.target,prior.position));
  const lead=offset(focus,from);
  const aim=unit(lead);
  const angle=Math.acos(sat(was.x*aim.x+was.y*aim.y+was.z*aim.z,-1,1));
  const limit=.151;
  // With opposite views there is no preferred direction for the turn.
  if(angle<limit || angle>3.14)return;
  const eased=unit(slide(was,aim,limit/angle));
  const distance=Math.hypot(lead.x,lead.y,lead.z);
  focus.x=from.x+distance*eased.x;
  focus.y=from.y+distance*eased.y;
  focus.z=from.z+distance*eased.z;
}
function frameCamera(g:Frame) {
  const {s}=g;
  if(s.paused)return;
  const shot=s.film?filmCamera(g):gameplayCamera(g);
  const shake=Math.min(.098,s.shake*.0053);
  const {eye,focus}=shot;
  const from=vec(eye.x+shake*Math.sin(s.clock*2.7),eye.y+shake*Math.sin(s.clock*1.49),eye.z);
  if(!s.film && g.hero.hp>0) {
    lowerLens(from,focus,g.hero);
    settleLook(g,from,focus);
  }
  g.w.view(90)!.look(from,focus);
  if(s.film)g.shot=pair(from,focus);
}
