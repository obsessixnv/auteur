// The west carillon and the nightingale. All motion is a pure function of
// the existing film clock. The camera has no dependency on the draw rigs,
// so the simulation-only rehearsal sees the same sequence of views.
const overtureTower={x:-16.8,y:11.4,z:47.5};
function overtureMove(p:Place,x:number,y:number,z:number){
  return vec(p.x+x,p.y+y,p.z+z);
}
function overturePath(a:Place,b:Place,c:Place,d:Place,t:number){
  const mid=slide(b,c,t);
  return slide(slide(slide(a,b,t),mid,t),slide(mid,slide(c,d,t),t),t);
}
function overtureSwing(n:number){
  const beat=n-431;
  return .473*Math.cos(beat*.037)*Math.exp(-Math.max(beat,0)*.0145);
}
function overtureInside(p:Place,n:number){
  const a=overtureSwing(n), c=Math.cos(a), s=Math.sin(a);
  return overtureMove(overtureTower,p.x,c*p.y-s*p.z,s*p.y+c*p.z);
}
function overtureRise(n:number){
  return ease((n-892)/240);
}
function overtureFlight(h:Place,n:number){
  const t=(n-552)/60;
  if(n<872){
    const breath=ease((n-661)/45)*(1-ease((n-709)/52));
    const u=ease((n-819)/77);
    const lift=ease((n-778)/42);
    return overtureInside(vec(.714*u,-2.027+.006*breath+.001*Math.sin(t*5)+.043*lift-.686*u,
                          .658-.134*lift+.268*u*u),n);
  }
  const u=ease((n-872)/309), r=overtureRise(n);
  const a=overturePath(vec(.842,.856,-.814),vec(.63,1.34,-.176),
                      vec(.698,1.682,-.398),vec(.236,1.771,-.342),u);
  const b=overturePath(vec(.236,1.771,-.342),vec(.93,2.68,-1.046),
                      vec(-3.17,2.531,-5.431),vec(-.02,14.95,-21.45),ease((n-1163)/218));
  const p=slide(a,b,ease((n-1177)/31));
  const arc=Math.sin(Math.PI*sat((n-962)/230));
  return overtureMove(h,p.x+.031*Math.cos(t*7.9)-.117*arc,p.y+.029*Math.sin(t*15.3)-.14*r*(1-u),p.z);
}
function overtureCamera(g:Frame) {
  const {s,hero:h}=g,n=s.elapsed;
  if(n<286){
    // Through the fleeing flock, over the west tower, down to the rose.
    const u=n/286;
    return pair(overturePath(vec(-8.998,13.19,54),vec(-6.144,14.971,47.26),
                    vec(-.748,17.716,42.01),vec(.263,20.911,37.5),u),
                slide(vec(-1.983,23.14,0),vec(1.622,28.537,-2.161),u));
  }
  if(n<552){
    // Dolly up the loose grip, then give the ringing bell room to swing.
    const u=(n-286)/266, tilt=ease((n-324)/213);
    const eye=overturePath(vec(.298,-4.074,2.212),vec(.44,-3.782,2.421),
                            vec(.931,-2.286,3.966),vec(-.784,-1.187,4.416),u);
    const focus=slide(vec(1.301,-3.547,.971),vec(.198,-1.106,0),tilt);
    focus.y-=.36*overtureSwing(n)*(1-tilt);
    return pair(overtureMove(overtureTower,eye.x,eye.y,eye.z),
                overtureMove(overtureTower,focus.x,focus.y,focus.z));
  }
  const song=overtureFlight(h,n);
  if(n<872){
    // Pass through the open mouth before crossing above the lip. Both
    // eye and perch travel with the decaying motion of the bell.
    const u=ease((n-548)/192), pull=ease((n-757)/114);
    const push=overturePath(vec(-.529,-3.09,1.324),vec(-.311,-2.836,.708),
                            vec(-.287,-2.144,.728),vec(-.296,-2.001,.727),u);
    const eye=overturePath(push,vec(-.306,-2.172,.718),
                           vec(-.427,-2.58,.922),vec(-.677,-2.819,1.423),pull);
    return pair(overtureInside(eye,n),overtureMove(song,.028,.012,.017));
  }
  if(n<1188){
    const u=(n-872)/316, r=overtureRise(n);
    const eye=overturePath(vec(.986,.836,-1.293),vec(1.31,1.142,-.769),
                            vec(.144,1.803,-1.033),vec(-.277,1.747,-.71),u);
    const face=overtureMove(h,.002,1.191+.466*r,.012-.127*r);
    return pair(overtureMove(h,eye.x,eye.y,eye.z),slide(face,song,.476-.309*ease(u)));
  }
  // Release the song towards the Keep and settle on the playable camera.
  // Match the resting boom, shoulder offset and tilt on the handoff tick.
  const u=ease((n-1188)/282);
  const tilt=.065+(-.105-.065)*.006;
  const end=vec(.55*.988,1.46+.988*(.28+4.29*Math.sin(tilt)),.988*4.29*Math.cos(tilt));
  const look=vec(.308,1.04-1.82*Math.sin(tilt),-1.82*Math.cos(tilt));
  const eye=overturePath(vec(-.659,1.611,.987),vec(-.827,1.791,1.721),
                          vec(.451,2.531,3.706),end,u);
  const target=overturePath(vec(.161,2.034,-1.063),vec(-.503,3.174,-3.978),
                            vec(-.084,2.049,-2.323),look,u);
  return pair(overtureMove(h,eye.x,eye.y,eye.z),overtureMove(h,target.x,target.y,target.z));
}

// A short rigid transform hierarchy for each wing, tail and beak.
interface OvertureLink { p:Place; q:Quat }
function overturePivot(p:Place,x=0,y=0,z=0):OvertureLink{
  const c=Math.cos,d=Math.sin;
  const sx=d(x*.5),sy=d(y*.5),sz=d(z*.5),cx=c(x*.5),cy=c(y*.5),cz=c(z*.5);
  return {p,q:{x:cy*sx*cz+sy*cx*sz,y:sy*cx*cz+cy*sx*sz,
               z:cy*cx*sz-sy*sx*cz,w:cy*cx*cz-sy*sx*sz}};
}
function overtureChild(parent:OvertureLink,p:Place,rx=0,ry=0,rz=0):OvertureLink {
  const {q}=parent;
  const x=2*(q.y*p.z-q.z*p.y), y=2*(q.z*p.x-q.x*p.z), z=2*(q.x*p.y-q.y*p.x);
  const moved=overtureMove(parent.p,p.x+q.w*x+q.y*z-q.z*y,
            p.y+q.w*y+q.z*x-q.x*z,p.z+q.w*z+q.x*y-q.y*x);
  const r=overturePivot(p,rx,ry,rz).q;
  return {p:moved,q:{x:q.w*r.x+q.x*r.w+q.y*r.z-q.z*r.y,
                     y:q.w*r.y+q.y*r.w+q.z*r.x-q.x*r.z,
                     z:q.w*r.z+q.z*r.w+q.x*r.y-q.y*r.x,
                     w:q.w*r.w-q.x*r.x-q.y*r.y-q.z*r.z}};
}
function overturePlace(w:World,id:number,link:OvertureLink){
  const p=w.body(14000+id)!,{x,y,z}=link.p,q=link.q;
  p.place(x,y,z);
  p.turn(q.x,q.y,q.z,q.w);
}
function overtureFlock(w:World,n:number){
  for(let i=0;i<17;i++){
    const u=(n-42)/60, phase=7.319*i;
    const spread=6*Math.sin(i*3.721);
    const x=-27.61+spread+11.546*u+.786*Math.sin(1.86*u+i);
    const y=15.893+2.67*Math.cos(phase)+2.474*u+1.7*Math.sin(1.301*u+phase*.28);
    const z=35.34+5.852*Math.sin(.631*i)+2.511*Math.sin(1.175*u+i)-1.42*u;
    const flap=Math.sin(21.3*u+phase)*(.412+.346*Math.cos(2.94*u+phase));
    const climb=.366+.111*Math.cos(1.301*u+phase*.28);
    const body=overturePivot(vec(x,y+.051*flap,z),climb,-1.426-.285*Math.cos(1.175*u+i),
                              -.289*Math.cos(u*2.176+phase));
    const id=23+i*3;
    overturePlace(w,id,body);
    for(const s of [-1,1]){
      const arm=overtureChild(body,vec(s*.042,.02,-.033),-.029,-s*.014,s*(.153+flap));
      overturePlace(w,id+(s<0?1:2),arm);
    }
  }
}

function overtureChime(w:World,n:number){
  const angle=n<0?0:overtureSwing(n), t=n-431;
  const pivot=overturePivot(overtureTower,angle);
  for(let i=0;i<3;i++)overturePlace(w,i,pivot);
  const slap=n<0?0:-.3904*Math.cos(.045*t)*Math.exp(-Math.max(t,0)*.016);
  overturePlace(w,3,overtureChild(pivot,vec(0,-.551,0),slap));
  const line=overturePivot(overtureMove(overtureTower,1.352,-2.861-.934*angle,.938));
  overturePlace(w,4,line);
  const motion=n<0?0:Math.exp(-Math.max(0,t)*.009);
  overturePlace(w,5,overtureChild(line,vec(0,0,0),motion*.39*Math.sin(.053*t+.28),
                              motion*.7*Math.cos(.032*t),motion*.187*Math.cos(.044*t)));
  if(n<0)return;
  const candle=.041*Math.sin(.239*n)+.031*Math.sin(.103*n);
  overturePlace(w,6,overturePivot(overtureMove(overtureTower,-1.321,-3.327+candle,1.138)));
  overturePlace(w,7,overturePivot(overtureMove(overtureTower,1.675,-3.536-candle,1.663)));
}

function nightingale(w:World,body:OvertureLink,t:number,takeWing:number,sing:number,
                     flap:number,look:number,tuck:number,support?:Place){
  overturePlace(w,8,body);
  const head=overtureChild(body,vec(0,.034,-.039),-.022+.397*sing+.067*Math.sin(t*5.11),
                 .062+.141*Math.sin(t*3.73)+look,
                 -.113+.126*Math.sin(t*3.19));
  overturePlace(w,9,head);
  const jaw=-.091-sing*(.312+.104*Math.sin(t*21.628));
  overturePlace(w,10,overtureChild(head,vec(0,-.001,-.024),jaw));
  overturePlace(w,11,overtureChild(body,vec(0,0,.043),.253+.087*Math.sin(4.819*t),.091*Math.cos(t*8.39)));
  const feet=overtureChild(body,vec(0,-.029,0),-tuck*1.13);
  if(support)feet.p=slide(support,feet.p,tuck);
  overturePlace(w,12,feet);
  for(const s of [-1,1]){
    const id=s<0?13:15;
    const lift=lerp(-.482,.196+.823*Math.sin(flap),takeWing);
    const arm=overtureChild(body,vec(s*.027,.01,-.01),.044,-s*(.624*(1-takeWing)+.141),s*lift);
    const tip=overtureChild(arm,vec(s*.068,.001,-.004),-.112,
                  -s*(.731*(1-takeWing)+.12),s*(.497*Math.sin(flap-.861)-.167)*takeWing);
    overturePlace(w,id,arm);
    overturePlace(w,id+1,tip);
  }
  // The scarlet silk is cut from Elian's scarf. The hinge positions
  // follow the tip of the previous link, even when the wind changes.
  let knot=overtureChild(body,vec(.003,.031,-.015)).p;
  for(let j=0;j<4;j++){
    const wave=5.8*t-j*.976;
    const hanging=.21+.116*j-.53*takeWing;
    const drift=.182*Math.sin(wave)+.066*Math.cos(t*9.17-j*.44);
    const bend=overtureChild(body,vec(0,0,0),hanging-.193*Math.cos(wave),
                              .202+drift,.32*Math.sin(wave*.84));
    bend.p=knot;
    overturePlace(w,75+j,bend);
    knot=overtureChild(bend,vec(0,0,.046)).p;
  }
  const bulb=overtureChild(body,vec(-.073,-.044,-.117+.043*sing));
  overturePlace(w,17,bulb);
  return head;
}

function overtureBird(g:Frame,n:number){
  const {w,hero:h}=g;
  const p=overtureFlight(h,n);
  const t=(n-552)/60;
  const takeWing=ease((n-769)/65);
  const sing=ease((n-666)/43)*(1-ease((n-748)/45));
  const flap=t*26.7+.61*Math.sin(t*8.331);
  const bank=n<872?.071:Math.cos(t*4.29)*.181;
  const yaw=n<872?-3.467+1.673*ease((n-795)/70):
             1.204+.814*ease((n-872)/138)-2.031*ease((n-1094)/106);
  const pitch=.009+.079*sing+takeWing*(.187+.079*Math.sin(flap)-.514*(n<872?1:0));
  const body=overturePivot(p,pitch,yaw,bank);
  // The brass feet hold the wire until the first upstroke.
  const tuck=ease((n-777)/28);
  const look=-.472*ease((n-905)/99)*(1-ease((n-1094)/57));
  const head=nightingale(w,body,t,takeWing,sing,flap,look,tuck,
                         tuck<1?overtureInside(vec(0,-2.054,.655),n):undefined);
  // Three threads gather at the beak as the little bellows fills.
  for(let j=0;j<3;j++){
    const phase=t*3.12+j*TAU/3;
    const draw=ease((n-633-j*5)/67)*(1-ease((n-739-j*6)/51));
    const offset=.192*(1-draw);
    const roll=phase+.571*draw;
    const source=vec(.342*offset*Math.sin(phase),.085*offset-.003,-.048-offset);
    const filament=overtureChild(head,source,.518+.69*Math.cos(phase),
                                   Math.PI-.858*Math.sin(phase),roll);
    if(!draw)filament.p=vec(0,-96,0);
    overturePlace(w,79+j,filament);
  }
  const gleam=n<872?overtureMove(p,-.244,.228,-.157):
               overtureMove(h,.519,1.34+.538*overtureRise(n)+2.4*ease((n-1219)/137),-.575);
  overturePlace(w,74,overturePivot(gleam));
  if(n>=872&&n<1357){
    const r=overtureRise(n);
    const look=1-ease((n-1272)/85);
    const depth=-p.z+h.z+.027-.059*r;
    const spin=-Math.atan2(p.x-h.x,depth);
    const tilt=Math.atan2(p.y-h.y-1.229-.421*r,Math.hypot(p.x-h.x,depth));
    const clock=g.s.clock/60;
    const q=overturePivot(h,lerp(-.043+.015*Math.sin(clock*2.2),sat(tilt*.617-.063,-.355,.31),look),
                          lerp(.091*Math.sin(.93*clock),spin*.671,look),
                          lerp(-.02*Math.sin(.69*clock),-.067,look)).q;
    w.body(102)!.turn(q.x,q.y,q.z,q.w);
  }
  for(let j=0;j<5;j++){
    const trail=overtureFlight(h,Math.max(n>=872?872:552,n-6*j));
    const drift=.08+.054*j;
    const x=drift*Math.cos(j+t*2.473), z=drift*Math.sin(t*2.473+j);
    const q=overtureMove(trail,x,.014*j+.027*Math.sin(j+t*7.12),z);
    overturePlace(w,18+j,overturePivot(q,t*1.38,t*2+j,-t*1.189));
  }
}
function overturePose(g:Frame){
  const {w,s}=g;
  const n=s.started&&s.film===INTRO?s.elapsed:-1;
  const old=w.value("overture_live");
  const mode=n<0?0:n<286?1:n<552?2:n<872?3:n<1386?4:0;
  if(mode!==old){
    w.set("overture_live",mode);
    if(old===1)for(let j=23;j<74;j++)w.body(14000+j)!.place(0,-96,0);
    if(old===2||old===3){
      if(mode!==3){
        overtureChime(w,-1);
        for(let j=6;j<8;j++)w.body(14000+j)!.place(0,-96,0);
      }
    }
    if(!mode&&old>=3){
      for(let j=8;j<23;j++)w.body(14000+j)!.place(0,-96,0);
      for(let j=74;j<82;j++)w.body(14000+j)!.place(0,-96,0);
    }
  }
  if(mode===1)overtureFlock(w,n);
  if(mode===2||mode===3)overtureChime(w,n);
  if(mode>=3)overtureBird(g,n);
}
