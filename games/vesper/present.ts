// The gameplay controller follows the ramp. The shoes settle on the
// individual horizontal stones, centred half a riser either side of it.
function pilFloor(area:District,x:number,z:number){
  for(const a of area.ground) {
    if(x<a[0]||z<a[1]||x>a[2]||z>a[3])continue;
    const t=(z-a[1])/(a[3]-a[1]), count=a[6];
    const u=count?(Math.min(count-1,Math.floor(t*count))+.5)/count:t;
    return lerp(a[4],a[5],u);
  }
  return -1000;
}
function playerPose(g:Frame) {
  const {s,w,hero:h}=g;
  if(s.reply===answerTime && w.value("reply")===answerTime)return pilHeld(w);
  let speed=length2(h.vx,h.vz);
  let pose=h.mode===STOP?(speed>.17?"run":"idle"):duties[h.mode];
  let t=sat(h.age/Math.max(1,durations[h.mode]));
  if(s.film===INTRO && s.stage===0 && s.elapsed<1164){
    pose=s.elapsed<875?"kneel":"rise";
    t=sat((s.elapsed-875)/289);
  } else if(s.film===RETURN) {
    pose="rise";
    t=sat(s.elapsed/chapterLength(g));
  } else if(s.film===DAWN) {
    pose="channel"; t=sat(s.elapsed/145);
  }
  const sin=Math.sin(h.yaw),cos=Math.cos(h.yaw),d=Math.max(speed,.01);
  return pilgrim(w,h,h.yaw,s.clock/60,h.phase,speed,(cos*h.vx-sin*h.vz)/d,
    (-sin*h.vx-cos*h.vz)/d,pose,t,h.combo%2===0?-1:1,h.hp/maxHealth(s),
    (x,z)=>pilFloor(g.area,x,z));
}
// Measure along the camera axis using the eyes just posed for this frame.
// The point the operator looks at can sit well behind the glazed face.
function focusCantor(g:Frame,eyes:Place) {
  const {w,s,shot}=g,n=s.elapsed;
  let aperture=0,depth=4;
  if(shot) {
    let subject=eyes;
    if(s.film===BEGIN_BOSS) {
      if(n>=220&&n<453)aperture=25+8*ease((n-220)/140);
      if(n>=453&&n<600) {
        subject=shot.focus;
        aperture=13;
      }
    } else if(s.film===REVEAL) {
      // Bring the hands out of focus as the question is asked. Open
      // the depth of field before the two halves fly apart.
      aperture=35*ease(n/126)*(1-ease((n-194)/51));
      aperture+=23*ease((n-399)/55)*(1-ease((n-456)/25));
    }
    if(aperture>0) {
      const axis=canUnit(canAdd(shot.focus,shot.eye,-1));
      // The Cantor's sockets are measured at the centres of the glass.
      // The reverse shot already aims at the outer surface of the mask.
      const glass=subject===eyes ? .034 : 0;
      depth=Math.max(.2,canDot(canAdd(subject,shot.eye,-1),axis)-glass);
    }
  }
  if(w.value("rack")!==depth)w.set("rack",depth);
  if(w.value("iris")!==aperture)w.set("iris",aperture);
}
function enemyPose(g:Frame,i:number,left:PilHand) {
  const {s,w}=g,f=g.foes[i],kind=g.area.enemies[i].kind;
  const speed=length2(f.vx,f.vz);
  const card=moves[f.move];
  let pose=f.mode===FADING?"die":f.mode===STUN?"hurt":f.mode===RITE?card.name:
    speed>.13?"move":"idle";
  let t=sat(f.age/(f.mode===RITE?card.length:f.mode===STUN?Math.max(f.delay,17):90));
  // Hold the attacking hand at the instant of contact. The stagger
  // takes over when the shared combat clock starts moving again.
  if(s.reply===answerTime && f.mode===STUN && g.hero.aimed===i){
    if(w.value("reply")===answerTime)return;
    pose=card.name;t=card.impact/card.length;
  }
  if(kind==="cantor") {
    if(s.film===BEGIN_BOSS||s.film===REVEAL||s.film===LAMENT) {
      pose=s.film===BEGIN_BOSS?"awaken":s.film===REVEAL?"change":"die";
      t=sat(s.elapsed/chapterLength(g));
    }
    const eyes=cantor(w,f,f.yaw,s.clock/60,f.phase,speed,pose,t,Math.min(s.awoken,1),f.hp/foeVital[kind]);
    focusCantor(g,eyes);
  } else {
    // Let the last ember ebb, catch once, then go dark as the figure falls.
    // The porcelain and metal underneath keep reflecting their surroundings.
    const key="e"+i+"_light";
    const ember=f.mode===FADING?1-ease((f.age-5)/10)+
      .43*ease((f.age-14)/4)*(1-ease((f.age-18)/11)):1;
    if(w.value(key)!==ember)w.set(key,ember);
    const h=g.hero;
    let guard:Vec3|undefined;
    if(kind==="votary" && pose==="sweep" && h.mode===PARRY){
      const ahead=card.impact-Math.round(t*card.length);
      if((s.reply===answerTime && h.aimed===i) ||
         (!s.reply && ahead>0 && ahead<=7 && parryWindow(h.age+ahead) &&
          follows(h,f,h.yaw,1.14) && dist(h,f)<card.reach+.28 && clear(g,h,f))){
        guard=canRot(canEuler(0,-f.yaw),canAdd(pilCatch(left),f,-1));
      }
    }
    host(w,i,kind,f,f.yaw,s.clock/60,f.phase,speed,
      pose==="die"?"fade":pose==="move"?"run":pose,t,sat(f.flash/10),guard);
  }
}
// A runner can pass the plinth while it is still within reach. The strip
// lifts into the lane, waits for an outstretched hand, then joins the cloak.
function carryScarf(g:Frame,home:Memory,i:number,done:boolean) {
  const {s,hero:h,w}=g;
  const cloth=w.body(6000+i)!, ember=w.body(6100+i)!;
  if(done && (s.message!==60+i || h.mode!==TOUCH || h.age>=34)) {
    cloth.place(home.x,home.y-15,home.z);
    ember.place(home.x,home.y-19,home.z);
    return;
  }
  const t=s.clock/60, d=dist(h,home);
  const lift=ease((6.28-d)/2.03);
  const take=done?ease((h.age-3)/26):0;
  const rest=above(home,1.407+.068*Math.sin(t*2.35));
  const reach=slide(above(h,1.26),rest,Math.min(1,1.19/Math.max(.01,d)));
  const loose=slide(rest,reach,lift);
  loose.y+=.21*Math.sin(Math.PI*lift)+.082*lift*Math.sin(t*3.86);
  const point=slide(loose,relative(h,h.yaw,0,1.23,.093),take);
  point.y+=.103*Math.sin(take*Math.PI);
  const turn=.24*Math.sin(t*2.32)+.49*take;
  cloth.place(point.x,point.y,point.z);
  cloth.turn(0,Math.sin(turn),0,Math.cos(turn));
  const arc=2.18*t;
  ember.place(point.x,point.y+.596-.422*take,point.z);
  ember.turn(0,Math.sin(arc),0,Math.cos(arc));
}
function landmarks(g:Frame) {
  const {s,w,area}=g;
  if(s.stage===0) {
    // Two halves of a single nightingale. Its call goes quiet, and the
    // pools of light between its quills cool as each bell is freed.
    for(let i=0;i<2;i++) {
      const key=i?"east_wing":"west_wing";
      const lit=has(s.bits,1<<i)?0:.74+.24*Math.cos(s.clock*.043-i*2.7);
      if(w.value(key)!==lit)w.set(key,lit);
    }
  }
  if(s.stage===4) {
    const p=area.props;
    for(let i=0;i<p.trains;i++) {
      const rate=p["spin"+i],phase=p["zero"+i];
      const yaw=p["yaw"+i]*.5;
      const turn=(rate===0?.361*Math.sin(.792*s.clock/60+phase):rate*s.clock/60+phase)*.5;
      const u=Math.sin(yaw),v=Math.cos(yaw),a=Math.sin(turn),b=Math.cos(turn);
      w.body(p["train"+i])!.turn(u*a,u*b,v*a,v*b);
    }
  }
  for(let i=0;i<area.doors.length;i++){
    const door=area.doors[i],p=s["open"+i];
    if(p>0)w.body(6200+i)!.place(door.x,door.y-ease(p)*(door.width<6?8.21:4.83),door.z);
  }
  for(let i=0;i<(s.stage===5?1:area.memories.length);i++){
    const memory=area.memories[i];
    const o=s.stage===5?vec(area.exit[0],0,area.exit[1]):memory;
    const bell=s.stage===5||memory.kind==="bell";
    const done=s.stage===5?s.film===DAWN:has(s.read,1<<i);
    if(!s.stage && memory.name==="remnant") {carryScarf(g,memory,i,done);continue}
    const active=s.stage===5?s.awoken===2:!done;
    const prop=w.body(6000+i)!,fire=w.body(6100+i)!;
    const now=s.clock*.041+i*1.73;
    const bounce=.084*Math.sin(now);
    const arc=done?.067*Math.sin(now*1.44):.023*Math.cos(now);
    if(bell){
      prop.turn(Math.sin(arc),0,0,Math.cos(arc));
    }else{
      prop.place(o.x,o.y+(done?-15:1.393+bounce),o.z);
      prop.turn(0,Math.sin(.26*now),0,Math.cos(.26*now));
    }
    fire.place(o.x,o.y+(active?(bell?.759:1.865)+bounce:-19),o.z);
    fire.turn(0,Math.sin(now),0,Math.cos(now));
  }
}
function present(g:Frame) {
  panel(g);
  if(g.s.paused){soundscape(g);return}
  landmarks(g);
  const hands=playerPose(g);
  if(g.s.parries>g.w.value("parries")){
    const at=pilCatch(hands[0]);
    flare(g,"parry",at,g.hero.yaw);
    ding(g,"parry",at);
  }
  soundscape(g);
  if(!g.s.stage)overturePose(g);
  for(let i=0;i<g.foes.length;i++)enemyPose(g,i,hands[0]);
  if(g.s.stage===5)codaCast(g);
  rites(g,hands);
}
