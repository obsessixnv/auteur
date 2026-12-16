// Camera tracks live poses. Coordinates here describe a dolly, never a
// background image. The same geometry is present when control returns.
function pair(eye:Place,focus:Place) { return {eye,focus} }
function orbit(p:Place,yaw:number,side:number,y:number,d:number,h:number) {
  return pair(relative(p,yaw,side,y,d),above(p,h));
}
function introCamera(g:Frame) {
  const {s,hero:h}=g;
  const n=s.elapsed;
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
function gameplayCamera(g:Frame) {
  const {s,hero:h,key:k}=g;
  const x=Number(k.held("orbit_right"))-Number(k.held("orbit_left"))+.001*k.value("view_x");
  const y=Number(k.held("look_down"))-Number(k.held("look_up"))+.001*k.value("view_y");
  const mx=k.value("look_x"),my=k.value("look_y");
  const input=!!(x||y||mx||my);
  if(input) {s.camera_relax=116;s.center=0}
  const look=h.lock>=0;
  const melee=g.foes.some(f=>f.hp>0 && dist(h,f)<5);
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
    const desired=sat(flat-.75*grade,-.196,.397);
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
  const shoulder=above(anchor,1.46);
  const end=relative(anchor,s.cam_yaw,side,height+.48+boom*Math.sin(tilt),-span);
  const reach=viewLimit(g,shoulder,end,.26);
  const eye=slide(shoulder,end,sat(reach-.012,.048,1));
  if(reach<.6)eye.y+=1.02*(1-ease(reach/.6));
  eye.y=Math.max(ground(g.area,eye.x,eye.z)+.38,eye.y,h.y+.38);
  const focus=relative(anchor,s.cam_yaw,side*.56,height-.22-1.82*Math.sin(tilt),1.82*Math.cos(tilt));
  if(look) {
    const f=g.foes[h.lock],a=boss?3.14:1.15;
    focus.y+=sat((a+f.y-h.y-height)*.53,-1.18,1.26)*s.zoom;
  }
  if(h.hp<=0) {
    eye.y+=2*ease(h.age/90);focus.y-=ease(h.age/63);
  }
  return pair(eye,focus);
}
function frameCamera(g:Frame) {
  const {s}=g;
  if(s.paused)return;
  const shot=s.film?filmCamera(g):gameplayCamera(g);
  const shake=Math.min(.098,s.shake*.0053);
  const {eye,focus}=shot;
  g.w.view(90)!.look(vec(eye.x+shake*Math.sin(s.clock*2.7),eye.y+shake*Math.sin(s.clock*1.49),eye.z),focus);
}
