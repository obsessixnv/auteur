// The last votive bell. The two choices keep their original nine hundred
// ticks, with the second line entering at 341. Positions are in metres.
function codaBell(g:Frame) {
  return vec(g.area.exit[0],g.hero.y,g.area.exit[1]);
}
function codaGrip(g:Frame,n:number){
  const returnSong=!!g.s.mercy;
  const raise=ease(n/105), accept=ease((n-117)/136);
  const reach=returnSong?ease((n-188)/103):0;
  const cradle=returnSong?0:ease((n-139)/167);
  const lower=returnSong?ease((n-413)/174):ease((n-398)/191);
  const breath=returnSong?0:ease((n-385)/52)*(1-ease((n-442)/59));
  const height=1.048+.173*raise+.058*accept+.106*reach+.046*cradle+.022*breath;
  const depth=.297+.132*raise+.083*reach-.061*cradle-.011*breath;
  const spread=returnSong?ease((n-214)/123):0;
  const room=.872-.117*ease((.991-Math.abs(Math.sin(g.hero.yaw)))/.311);
  return {x:.018+.066*reach,y:height+.009*Math.sin(n*.044)-lower*(returnSong?.296:.096),
          depth:Math.min(depth-lower*(returnSong?.224:.029),dist(g.hero,codaBell(g))-room),
          spread,cradle,lower};
}
function codaSong(g:Frame,n:number){
  const h=g.hero,a=h.yaw;
  const b=codaBell(g);
  const grip=codaGrip(g,n);
  const open=!!g.s.mercy;
  const seat=relative(h,a,grip.x,grip.y+.101,grip.depth);
  const wing=1-ease((n-58)/61);
  if(n<112){
    // Leave the light underneath the clapper before settling on his palms.
    const u=ease(n/112);
    // The arch is open front and back. Fly clear before banking toward
    // the pilgrim, who can be standing on any side of the final bell.
    const delta=wrap(a);
    const side=Math.sign(delta);
    const choose=Math.abs(Math.cos(a))<.362?side*(open?-1:1):Math.sign(Math.cos(a));
    const offset=side*choose*Math.max(0,.964+choose*(Math.abs(delta)-Math.PI/2));
    const turn=ease((u-.357)/.643);
    const radius=lerp(.213,.881,ease(u/.466))+(dist(b,seat)-.881)*turn;
    const orbit=a-offset*(1-turn);
    const y=.705+.229*ease(u/.426)+(seat.y-b.y-.934)*turn+
            .245*Math.sin(Math.PI*turn)+.023*wing*Math.sin(n*.315);
    return relative(b,orbit,.018*turn,y,-radius);
  }
  if(!open||n<263)return seat;
  const aboveBell=relative(b,a,.393,1.604,-.88);
  if(n<341){
    const u=ease((n-263)/78);
    const depth=Math.min(.695,dist(b,h)-.872);
    return overturePath(seat,relative(h,a,.178,1.942,depth),
                         relative(b,a,.438,1.991,-.907),aboveBell,u);
  }
  if(n<490){
    const u=ease((n-341)/149);
    const orbit=a-1.42*u;
    const radial=relative(b,orbit,.393*(1-u),1.604+2.223*u,-(.88+.375*u));
    return above(radial,.067*Math.sin(n*.114)*Math.sin(Math.PI*u));
  }
  const u=Math.max(0,(n-490)/308), rise=u*u*(2-u);
  return relative(b,a-1.42-3.432*rise,0,3.827+9.717*rise,-1.255-6.426*rise);
}
function codaCamera(g:Frame) {
  const {s,hero:h}=g,n=s.elapsed,a=h.yaw;
  const b=codaBell(g),p=codaSong(g,n);
  const mercy=!!s.mercy, side=mercy?1:-1;
  if(n<341){
    const u=ease(n/341), draw=ease(n/114);
    const face=relative(h,a,.019,1.562,.137);
    const distant=slide(above(h,1.387),above(b,1.403),.526);
    const leap=mercy?ease((n-262)/79):0;
    const near=slide(face,p,mercy?.581+.101*leap:.452);
    const eye=overturePath(relative(h,a,2.482*side,mercy?.918:1.946,.22),
           relative(h,a,1.531*side,1.321,.647),relative(h,a,.964*side,1.698,.773),
           relative(h,a,(mercy?.968+.755*leap:.778)*side,mercy?1.168:1.528,.873-.341*leap),u);
    const focus=slide(distant,near,draw);
    const intimate=(mercy?.189:.141)*ease((n-66)/101)*(1-ease((n-213)/78));
    return pair(slide(eye,focus,intimate),focus);
  }
  if(!mercy){
    if(n<519){
      // A private reverse angle. In this ending the little light stays.
      const u=ease((n-341)/178);
      const eye=relative(h,a,.822-.073*u,1.414+.101*u,.692-.014*u);
      const focus=slide(p,relative(h,a,-.018,1.586,.139),.378+.069*u);
      return pair(eye,focus);
    }
    const u=ease((n-519)/381);
    const eye=overturePath(relative(b,a,-3.116,5.872,-2.324),
             relative(b,a,-4.631,3.584,-.277),
             relative(b,a,-6.483,2.66,-3.681),
             relative(b,a,-5.681,.723,-6.916),u);
    return pair(eye,slide(above(b,1.742),above(h,1.246),.473-.188*u));
  }
  if(n<524){
    // Rise alongside the wing instead of cutting through the instrument.
    const u=ease((n-341)/183);
    const close=1-ease((dist(h,b)-1.134)/.521);
    const eye=overturePath(relative(b,a,-2.583,1.103+.357*close,-2.421+1.645*close),
                 relative(b,a,-3.057,.833,-2.091+1.137*close),
                 relative(b,a,-1.708,.718,-2.824),
                 relative(b,a,-1.639,1.315,-4.384),u);
    const near=slide(above(b,1.591),p,.39+.173*u);
    return pair(eye,slide(near,above(h,1.584),(.196-.077*close)*(1-u)));
  }
  const u=ease((n-524)/376);
  // An arc around the bell keeps the boom clear even with a full turn
  // between the release and the last wide view over the city.
  const start=a+Math.atan2(-1.639,4.384);
  const orbit=start+wrap(Math.atan2(-7.944,16.452)-start)*u;
  const radius=lerp(Math.hypot(1.639,4.384),Math.hypot(7.944,16.452),u*(.42+.58*u));
  const eye=relative(b,orbit,0,1.315+3.015*u,-radius);
  const focus=overturePath(slide(above(b,1.591),codaSong(g,524),.563),
                above(b,5.556),above(b,6.142),above(b,5.871),u);
  return pair(eye,focus);
}

// The lock camera on its first tick after cameraHome, with the boom clear.
function codaLock(g:Frame){
  const h=g.hero,f=g.foes[0];
  const a=headingTo(h,f), zoom=.087, tilt=lerp(.092,.214,zoom);
  const side=.55-.32*zoom;
  const height=2.29;
  const eye=relative(h,a,.988*side,1.46+.988*(height+.48+7.46*Math.sin(tilt)-1.46),
                    -.988*7.46*Math.cos(tilt));
  const target=relative(h,a,.56*side,height-.22-1.82*Math.sin(tilt)
                +sat((3.14+f.y-h.y-height)*.53,-1.18,1.26)*zoom,1.82*Math.cos(tilt));
  return pair(eye,target);
}
function codaArrival(g:Frame){
  const {hero:h,s}=g,f=g.foes[0],n=s.elapsed;
  if(n<220){
    const u=n/220;
    const eye=overturePath(relative(h,h.yaw,-1.028,.718,-2.91),
              relative(h,h.yaw,-1.587,.397,.68),vec(-2.282,.364,8.773),
              vec(-.964,.751,3.221),u);
    return pair(eye,above(f,2.33+.568*u));
  }
  if(n<453){
    const u=(n-220)/233, wake=ease((n/720-.14)/.6);
    return orbit(f,f.yaw+.751-.802*u,.023,2.188+2.01*u,5.784-3.117*u,
                 3.259+.941*wake+.166*u);
  }
  if(n<600){
    const u=(n-453)/147;
    return pair(relative(h,h.yaw,-.634+.658*u,1.478+.166*u,1.175-.33*u),
                relative(h,h.yaw,-.034,1.522+.096*u,.13));
  }
  const u=ease((n-600)/120);
  const rest=codaLock(g);
  return pair(slide(relative(h,h.yaw,.597,1.398,-1.258),rest.eye,u),
              slide(above(f,3.974),rest.focus,u));
}
// The fight can move to the foot of the bell. Lift the orbit when the
// sight line crosses its spires, then match the normal view at handoff.
function codaReveal(g:Frame){
  const shot=codaUnmask(g);
  const a=shot.eye,b=shot.focus,base=codaBell(g);
  const x=b.x-a.x,z=b.z-a.z;
  const u=sat(((base.x-a.x)*x+(base.z-a.z)*z)/Math.max(x*x+z*z,.001));
  const clear=ease((dist(base,slide(a,b,u))-.94)/1.794);
  const home=ease((g.s.elapsed-512)/28);
  a.y+=Math.max(0,base.y+4.083-a.y)*(1-clear)*(1-home);
  return shot;
}
function codaUnmask(g:Frame){
  const {s}=g,f=g.foes[0],n=s.elapsed,a=f.yaw;
  if(n<172){
    const u=ease(n/172);
    return orbit(f,a+.474-.604*u,.07,2.44+1.073*u,4.893-2.112*u,3.91-.269*u);
  }
  if(n<305){
    // Hold on the eyes through the question, then chase the two halves.
    const recoil=ease((n-204)/101);
    return orbit(f,a-.13-.413*recoil,.07,3.513-.124*recoil,
                 2.781+4.855*recoil,3.641+.833*ease((n-181)/51));
  }
  if(n<482){
    // The porcelain face is still looking out of the Cantor's back.
    const u=ease((n-305)/171);
    return orbit(f,a-.543-2.841*u,.07+.111*u,3.389+.969*Math.sin(Math.PI*u)-.099*u,
                 7.636-3.477*u,4.474-.904*u);
  }
  const lock=codaLock(g),u=ease((n-482)/58);
  const start=relative(g.hero,headingTo(g.hero,f),.76,1.625,-3.93);
  return pair(slide(start,lock.eye,u),slide(above(f,3.106),lock.focus,u));
}
