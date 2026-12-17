// The last bell. All dialogue, chapter transitions and the camera units
// run on this clock. Skipping a scene takes the same exit as watching it.
const sceneLengths=[0,1470,720,540,720,900,201,298];
function chapterLength(g:Frame) {
  return g.s.film===INTRO && g.s.stage>0?272:sceneLengths[g.s.film];
}
function markRest(g:Frame) {
  g.newCheckpoint=true;
  g.s.stamp=1;
}
function cameraHome(g:Frame) {
  const {s,hero:h}=g;
  s.cam_yaw=h.yaw;
  s.tilt=s.stage===5?.092:.065;
  s.zoom=0;s.cam_x=h.x;s.cam_z=h.z;s.cam_y=h.y;
}
function restore(g:Frame) {
  const {s,hero:h,area}=g;
  const lamp=s.lamp>0?area.shrines[s.lamp-1]:area.spawn;
  h.x=lamp[0];h.y=lamp[1];h.z=lamp[2];h.yaw=area.spawn[3];
  if(s.lamp>0) {
    h.z+=1.54;
    h.y=ground(area,h.x,h.z);
  }
  h.hp=maxHealth(s);h.flasks=4+s.bottles;h.guard=94;
  h.energy=100;h.lock=-1;h.flash=0;h.wait=0;h.vx=0;h.vz=0;
  h.combo=0;h.phase=0;h.pant=0;h.beat=0;
  mode(h,STOP);
  s.echo=0;s.debt=0;s.reclaim=0;s.awoken=0;
  s.phase_hits=0;s.glance=0;
  s.obituary=0;s.vignette=0;s.buffer_time=0;s.target_timer=0;
  s.hush=0;s.shake=0;s.message_age=0;
  s.reply=0;
  g.foes.forEach((f,i)=>{
    const home=area.enemies[i];
    for(const name of ledger.actor)f[name]=0;
    f.x=home.x;f.y=home.y;f.z=home.z;f.yaw=home.yaw;
    if(home.watch && area.memories.some(o=>o.watch===home.watch && o.seal && has(s.bits,o.seal))) {
      f.mode=FADING;f.age=130;
    } else {
      f.hp=foeVital[home.kind];
      f.wait=50;
    }
  });
  cameraHome(g);
  blink(g,RETURN);
}
function ready(g:Frame) {
  const {s,hero:h}=g;
  s.film=0;s.elapsed=0;
  h.hp=Math.min(h.hp,maxHealth(s));h.guard=Math.max(26,h.guard);
  cameraHome(g);
}
function playFilm(g:Frame) {
  const {key:k,s,hero:h}=g;
  if(!s.started) {
    if(k.pressed("accept")||k.pressed("use")||k.pressed("light")||k.pressed("pointer_click")||k.held("forward")){
      s.started=1;
    }
    return;
  }
  const boss=g.foes[0];
  const end=chapterLength(g);
  const t=++s.elapsed;
  if(s.film===BEGIN_BOSS && t===421) {
    rumble(s,22);ding(g,"brass",boss);
  }
  if(s.film===REVEAL && t===239) {
    rumble(s,32);ding(g,"crumble",boss);
    flare(g,"burst",above(boss,4),boss.yaw,2);
  }
  if(s.film===LAMENT && t===74)ding(g,"toll",boss);
  const skip=t>12 && (k.pressed("accept")||k.pressed("evade"));
  if(!skip && t<end)return;
  switch(s.film) {
    case INTRO:
      h.hp=maxHealth(s);h.flasks=4+s.bottles;
      ready(g);say(s,10+s.stage,278);break;
    case BEGIN_BOSS:
      ready(g);boss.wait=37;h.lock=0;s.lock_grace=96;mode(boss,SEEK);break;
    case REVEAL:
      s.awoken=1;
      s.phase_hits=0;
      mode(boss,SEEK);boss.wait=41;boss.sequence=0;
      ready(g);h.lock=0;s.lock_grace=96;h.energy=100;
      s.cam_yaw=headingTo(h,boss);
      h.mode=STOP;h.age=0;h.wait=0;h.beat=0;
      break;
    case LAMENT:
      ready(g);s.awoken=2;h.lock=-1;boss.age=900;
      say(s,53,420);
      break;
    case DAWN:
      s.elapsed=end;
      s.finish=1;
      g.w.report("won",Math.max(1,14000+s.kills*35+s.graces*135-s.deaths*250-Math.floor(s.active/60)));
      break;
    case RETURN:
      ready(g);h.guard=90;
      if(s.stage===5){ h.lock=0;s.lock_grace=96 }
      break;
    case OPEN:
      ready(g);break;
  }
}

function bound(g:Frame,group:number) {
  return group>0 && g.area.enemies.some((e,i)=>e.watch===group && g.foes[i].hp>0);
}
// A pursuer can follow the traveller to a distant bell. Only the watch
// sworn to this bell can prevent it from ringing.
function bellKeeper(g:Frame,m:Memory) {
  let keeper=-1,best=1e6;
  if(m.kind!=="bell"||!m.watch)return keeper;
  for(let i=0;i<g.foes.length;i++) {
    const f=g.foes[i];
    if(f.hp<=0 || g.area.enemies[i].watch!==m.watch)continue;
    const distance=dist(g.hero,f);
    if(distance<best){best=distance;keeper=i}
  }
  return keeper;
}
function takeMemory(g:Frame,index:number) {
  const {s,hero:h,area}=g;
  const o=area.memories[index];
  if(bound(g,o.watch)) {say(s,4);return}
  if(!has(s.bits,o.requires)) {say(s,5);return}
  s.read|=1<<index;
  s.bits|=o.seal;
  if(o.kind==="bell") {
    s.bells++;s.echo=Math.max(s.echo,70);
    h.hp=Math.min(maxHealth(s),h.hp+30);
    ding(g,"begin",o);flare(g,"burst",above(o,1.3),0);
    rumble(s,11);
    for(let i=0;i<area.doors.length;i++){
      if(has(s.bits,area.doors[i].need))s.chord=264;
    }
  } else {
    if(o.kind==="boon"){++s.blaze;++s.aegis}
    if(o.kind==="flask"){s.bottles=Math.min(3,s.bottles+1);h.flasks=4+s.bottles}
    if(o.kind==="fragment"){++s.graces;h.hp=Math.min(maxHealth(s),h.hp+12)}
    ding(g,"heal",o);
  }
  say(s,60+s.stage*8+index,302);
  h.yaw=headingTo(h,o);mode(h,TOUCH);
  h.guard=48;
  markRest(g);
}
function interact(g:Frame) {
  const {s,hero:h,area,key:k}=g;
  s.prompt=0;
  if(h.hp<=0)return;
  // Both opening shrines call across the centre of the road. Keep their
  // stone plinths clear of the route from the blue flame to the first foe.
  const approach=s.stage===0 && h.z>145;
  let near=approach?4.25:2.85,focus=-1,lamp=-1;
  for(let i=0;i<area.memories.length;i++) {
    if(has(s.read,1<<i))continue;
    const o=area.memories[i],d=dist(h,o);
    if(d<near && clear(g,h,o)){focus=i;near=d}
  }
  for(let i=0;i<area.shrines.length;i++) {
    const p=xyz(area.shrines[i]),d=dist(h,p);
    if(d<near && clear(g,h,p)){lamp=i;near=d}
  }
  const exit=vec(area.exit[0],h.y,area.exit[1]);
  const final=s.stage===5;
  const next=area.doors.at(-1);
  const sealed=next && !has(s.bits,next.need);
  const threatened=nearest(g,h.yaw,7,Math.PI,0)>=0;
  if(final) {
    if(s.awoken===2 && dist(h,exit)<3) {
      s.prompt=9;
      if(k.pressed("use")||k.pressed("heal")){
        s.mercy=Number(k.pressed("use"));
        mode(h,STOP);
        h.yaw=headingTo(h,exit);h.vx=0;h.vz=0;
        blink(g,DAWN);ding(g,"begin",h);
      }
    }
    return;
  }
  if(lamp>=0) {
    s.prompt=threatened?2:1;
    if(h.mode===STOP && k.pressed("use")) {
      if(threatened) {say(s,2);return}
      if(s.rest_delay>0)return;
      s.lamp=lamp+1;s.rest_delay=75;
      h.hp=maxHealth(s);h.flasks=4+s.bottles;s.debt=0;
      h.yaw=headingTo(h,xyz(area.shrines[lamp]));mode(h,TOUCH);
      h.guard=60;
      markRest(g);say(s,1);ding(g,"heal",h);
      flare(g,"heal",above(h,1),h.yaw);
    }
  } else if(focus>=0) {
    const m=area.memories[focus];
    const keeper=bellKeeper(g,m);
    const turn=keeper>=0 && h.lock!==keeper && dist(h,g.foes[keeper])<=23 && clear(g,h,g.foes[keeper]);
    s.prompt=turn?10:bound(g,m.watch)?4:!has(s.bits,m.requires)?5:m.kind==="bell"?3:6;
    if(h.mode===STOP && k.pressed("use")) {
      if(turn) {
        h.lock=keeper;s.lock_grace=85;s.prompt=4;
        ding(g,"lock",h,.75);
      }else takeMemory(g,focus);
    }
  } else if(s.stage===0 && next && sealed && dist(h,next)<14) {
    // The trigger is beyond the grille. Show the lock while approaching
    // its face, including when a player stops several steps short.
    s.prompt=5;
  } else if(dist(h,exit)<6) {
    if(sealed)s.prompt=5;
    else if(s.stage===0 && bound(g,3))s.prompt=4;
    else {
      s.prompt=7;
      if((k.pressed("use") || h.z<exit.z+.35) && !g.newCheckpoint && h.mode===STOP) {
        s.next=1;s.transfer=1;
        ding(g,"begin",h,.64);
      }
    }
  }
}

function tellStory(g:Frame) {
  const {s,hero:h}=g;
  const parry=parryEdge(g);
  s.prompt=0;
  if(s.finish)return;
  if(g.key.pressed("hide"))s.hidden=1-s.hidden;
  if(s.started&&g.key.pressed("pause"))s.paused=1-s.paused;
  if(s.paused)return;
  if(g.key.pressed("retry") && !s.film && !s.awoken && !s.obituary) {
    if(!s.closing){s.closing=128;say(s,20,128);return}
    ++s.deaths;restore(g);return;
  }
  ++s.clock;
  if(s.film){if(s.shake>0)--s.shake;playFilm(g);return}
  s.active++;
  if(s.hush>0){
    // A quick tap during the ringing contact belongs to the reply.
    if(s.reply && (g.key.pressed("light")||g.key.pressed("pointer_click"))){
      s.buffer=QUICK;s.buffer_time=12;
    }
    --s.hush;
    return;
  }
  reduce(s,sTimers);
  if(s.vignette>0)s.vignette--;
  if(s.exhaust>0)s.exhaust--;
  if(s.reclaim<=0)s.debt=Math.max(0,s.debt-1);
  if(s.charge_mark<=0&&s.echo>0)s.echo=Math.max(0,s.echo-.009);
  for(let i=0;i<g.area.doors.length;i++) {
    const door=g.area.doors[i];
    if(has(s.bits,door.need) && !(s.stage===0&&bound(g,3))) {
      if(!s["open"+i])ding(g,"gate",door);
      s["open"+i]=Math.min(1,s["open"+i]+1/126);
    }
  }
  const last=copyPoint(h);
  playerStep(g,parry);
  if(h.hp<=0) {
    if(h.age>146 || (h.age>53 && g.key.pressed("accept"))){s.retries++;restore(g)}
    return;
  }
  const before=g.foes.map(copyPoint);
  if(!s.film) {
    for(let i=0;i<g.foes.length;i++){
      enemyStep(g,i);
      if(h.hp<=0)break;
    }
    settle(g);
    interact(g);
  }
  g.foes.forEach((f,i)=>travel(f,before[i],foeStride[g.area.enemies[i].kind]));
  travel(h,last,0);
}
