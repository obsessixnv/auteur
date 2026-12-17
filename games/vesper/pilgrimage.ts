// Movement, deliberate costs, buffered transitions and the three-beat rite.
function nearest(g:Frame,heading:number,max:number,arc:number,angleBias:number) {
  let index=-1,best=1e6;
  g.foes.forEach((f,i)=>{
    const d=dist(f,g.hero);
    if(f.hp<=0||d>max)return;
    const angle=Math.abs(wrap(headingTo(g.hero,f)-heading));
    if(angle>arc || !clear(g,g.hero,f))return;
    const score=d+angle*angleBias;
    if(score<best){best=score;index=i}
  });
  return index;
}
function focusTarget(g:Frame) {
  const {s,hero:h}=g;
  const facing=nearest(g,s.cam_yaw,23,2.38,4);
  // When the player runs past a swing, a foe at their shoulder can leave
  // the view. Keep the player's aim if there is already a close target.
  if(facing>=0 && dist(h,g.foes[facing])<=5)return facing;
  let threat=-1,best=1e6;
  for(let i=0;i<g.foes.length;i++) {
    const f=g.foes[i],d=dist(h,f);
    if(f.hp<=0||d>4.7||f.alert<=0||!clear(g,h,f))continue;
    const score=d+Math.abs(wrap(headingTo(h,f)-s.cam_yaw));
    if(score<best){best=score;threat=i}
  }
  return threat>=0?threat:facing;
}
function target(g:Frame) {
  const {s,hero:h,key}=g;
  if(h.lock>=0) {
    const f=g.foes[h.lock];
    if(f.hp<=0||dist(h,f)>25)h.lock=-1;
    else if(clear(g,h,f))s.lock_grace=85;
    else if(!s.lock_grace)h.lock=-1;
  }
  if(key.pressed("lock")) {
    if(h.lock<0) {
      h.lock=focusTarget(g);
      if(h.lock<0)s.center=1;
      else { ding(g,"lock",h,.75);s.lock_grace=85 }
    } else h.lock=-1;
  }
  if(key.pressed("reset_view")){s.center=1;h.lock=-1}
  if(h.lock>=0 && key.pressed("cycle")) {
    const close=dist(h,g.foes[h.lock])<=5;
    for(let i=1;i<g.foes.length;i++) {
      const j=(h.lock+i)%g.foes.length,f=g.foes[j];
      const d=dist(h,f);
      if(close && f.alert<=0 && d>12)continue;
      if(f.hp>0 && d<21 && clear(g,h,f)){h.lock=j;break}
    }
  }
}

function injure(g:Frame,damage:number,source:number,force:number) {
  const {hero:h,s}=g;
  if(h.hp<=0||s.film||h.guard>0)return false;
  if(h.mode===DASH && h.age>=2 && h.age<=19) {
    if(!s.perfect) {
      s.perfect=66;
      s.echo=sat(s.echo+40,0,100);
      h.energy=sat(h.energy+19,0,100);
      flare(g,"dodge",above(h,.82),h.yaw);
      ding(g,"evade",h);
    }
    return false;
  }
  const boss=g.area.enemies[source].kind==="cantor";
  s.reply=0;
  const amount=Math.max(2,damage-s.aegis);
  h.hp=Math.max(0,h.hp-amount);
  s.debt=Math.min(s.debt+Math.ceil(amount*.46),maxHealth(s)-h.hp);
  s.reclaim=102;h.flash=19;h.guard=33;
  s.source=source;
  s.vignette=27;
  if(!(h.mode===CHIME && h.age>19 && h.age<=39) || !h.hp) {
    mode(h,h.hp>0?STUNG:LOST);
    const angle=headingTo(g.foes[source],h);
    h.impulse=angle;h.throw=force;
  }
  if(!h.hp){
    h.lock=-1;s.deaths++;s.obituary=148;s.buffer_time=0;
    ding(g,"death",h);
  } else ding(g,"pain",h);
  flare(g,"hurt",above(h,1.1),headingTo(h,g.foes[source]));
  rumble(s,boss?15:9);
  return true;
}

function strike(g:Frame,heavy:boolean,reply=false) {
  const {hero:h,s}=g;
  const full=heavy && s.echo>=75;
  const finisher=!heavy && h.combo===3;
  const distance=full?4.65:heavy?3.2:finisher?2.54:2.17;
  const cone=full?Math.PI:heavy?1.69:finisher?1.82:1.26;
  const hit=reply?62:full?96:heavy?55:finisher?39:h.combo===2?27:23;
  if(full)s.echo-=75;
  const strength=full?2:heavy?1.52:finisher?1.18:1;
  ding(g,full?"chorus":heavy?"toll":"cast",h,.87);
  flare(g,full?"burst":heavy?"arc_high":"arc",relative(h,h.yaw,0,1.13,.53),h.yaw,strength);
  let affected=0,opened=0;
  g.foes.forEach((f,i)=>{
    if(f.hp<=0||f.mode===MOLT||(reply&&i!==h.aimed))return;
    const home=g.area.enemies[i],boss=home.kind==="cantor";
    const d=dist(h,f);
    if(d>distance+foeSize[home.kind] || Math.abs(h.y-f.y)>1.8)return;
    if(!follows(h,f,h.yaw,cone)||!clear(g,h,f))return;
    affected++;
    const open=f.broken>0;
    // The porcelain breastplate catches blows from the front until
    // the weight of an attack has gone past. Slipping behind it,
    // a perfect dodge or releasing a full echo also finds a seam.
    const warded=home.kind==="beadle"||boss;
    const cover=warded && !open && !full && !s.perfect &&
      follows(f,h,f.yaw,1.94) && (f.mode===SEEK || f.mode===PATROL ||
                                  (f.mode===RITE && resistanceTime(f)>=0));
    if(cover) {
      s.glance=48;
      if(!(s.lesson&1)){say(s,22,260);s.lesson|=1}
      ding(g,"guard",f,.79);
    }else{
      opened++;s.glance=0;
    }
    if(boss)s.phase_hits++;
    const scale=cover?(heavy?.57:.18):open?1.35:s.perfect?1.18:1;
    const power=hit*(1+s.blaze*.06)*scale;
    const dmg=Math.ceil(power);
    f.hp=Math.max(0,f.hp-dmg);
    if(boss && !s.awoken)f.hp=Math.max(f.hp,foeVital.cantor*.5);
    f.flash=10;f.alert=390;
    s.last_target=i;s.target_timer=195;
    s.damage=dmg;
    f.breakage+=full?51:heavy?38:cover?3:finisher?17:8;
    f.calm=136;
    const broken=f.breakage>=resistance(home.kind);
    const light=home.kind==="hound"||home.kind==="votary"||home.kind==="singer";
    const interruptible=light && f.mode!==STUN && (f.mode!==RITE || f.age<18);
    if(f.hp<=0) {
      mode(f,FADING);
      if(!boss) {
        // The last sweep carries the keeper off the pilgrim's line. Reuse
        // the finished attack's aim, so later camera turns cannot steer it.
        const away=headingTo(h,f)+(h.combo===1?.69:-.69);
        f.mark_x=-Math.sin(away);f.mark_z=-Math.cos(away);
      }
      s.kills++;s.echo=sat(s.echo+13,0,100);
      if(home.seal)s.bits|=home.seal;
      if(s.kills%8===0)h.flasks=Math.min(h.flasks+1,4+s.bottles);
      ding(g,boss?"crumble":"release",f);
      flare(g,"release",above(f,1.2),f.yaw,boss?2:1);
      if(boss)blink(g,LAMENT);
    } else if(boss && !s.awoken && f.hp<=foeVital.cantor*.5) {
      mode(f,MOLT);f.breakage=0;f.broken=0;blink(g,REVEAL);
    } else if(broken || (!warded && (heavy||interruptible) && f.break_resist===0)) {
      mode(f,STUN);
      f.delay=broken?(boss?99:70):heavy?27:12;
      f.break_resist=broken?111:56;
      f.wait=f.delay+9;
      if(broken) {
        f.broken=f.delay;f.breakage=0;
        ding(g,"crack",f);
      }
    }
    if(!boss)drive(g,f,headingTo(h,f),heavy?25:9,foeSize[home.kind]);
    flare(g,"strike",above(f,boss?1.94:home.kind==="hound"?.73:1.18),h.yaw,strength);
  });
  if(affected) {
    if(reply){
      s.ripostes++;
      ding(g,"riposte",g.foes[h.aimed]);
    }
    ding(g,heavy?"stone":"hit",h,.91);
    s.echo=sat(s.echo+(!opened?2:heavy?9:finisher?16:8),0,100);
    rumble(s,heavy?11:6);
    s.hush=heavy?4:2;
    const reclaim=Math.min(s.debt,opened?(heavy?11:6):0);
    h.hp=Math.min(maxHealth(s),h.hp+reclaim);
    s.debt-=reclaim;
  }
}
function resistance(kind:string) {
  return kind==="cantor"?181:kind==="beadle"?96:kind==="hound"?48:62;
}

function requestAction(g:Frame,input:Vec3,intent:number,parry:boolean) {
  const {hero:h,s,key:k}=g;
  let next=k.pressed("evade")?DASH:parry?PARRY:k.pressed("heal")?TONIC:
    k.pressed("heavy")?CHIME:k.pressed("light")||k.pressed("pointer_click")?QUICK:0;
  if(next) {
    s.buffer=next;
    s.buffer_time=next===PARRY?4:12;
  }
  if(s.buffer_time>0)next=s.buffer;
  else if(k.held("light")||k.held("pointer_down"))next=QUICK;
  else if(k.held("heavy"))next=CHIME;
  if(!next)return;
  if(next===QUICK && s.reply && h.aimed>=0 && g.foes[h.aimed].broken>0)next=RIPOSTE;
  const dodging=next===DASH;
  const link=(h.mode===QUICK||h.mode===RIPOSTE) && h.age>=(dodging?18:24);
  const cancel=h.mode===CHIME && dodging && h.age>=43;
  const answer=h.mode===PARRY && s.reply>0 && s.reply<=answerTime-5 &&
    (next===RIPOSTE||next===CHIME||dodging);
  if(h.mode!==STOP && !link && !cancel && !answer)return;
  const cost=next===PARRY?18:next===DASH?19:next===QUICK?15:next===CHIME?34:0;
  if(h.energy<cost) {
    if(s.buffer_time===12||parry)s.exhaust=20;
    return;
  }
  if(next===TONIC) {
    if(h.flasks<1 || h.hp>=maxHealth(s))return;
    ding(g,"bottle",h);
  } else if(next===PARRY){
    if(h.lock>=0)h.yaw=headingTo(h,g.foes[h.lock]);
    else if(intent>0)h.yaw=direction(input.x,input.z);
    h.beat=0;
    ding(g,"brace",h,.56);
  } else if(next===RIPOSTE){
    h.combo=1;h.beat=50;
    ding(g,"whisper",h,.8);
  } else if(dodging) {
    h.dash_yaw=intent>0?direction(input.x,input.z):wrap(h.yaw+Math.PI);
    if(h.lock<0 && intent>0)h.yaw=h.dash_yaw;
    ding(g,"rush",h,.78);
  } else {
    h.combo=next===QUICK && h.beat>0?h.combo%3+1:1;
    h.beat=next===QUICK?50:0;
    const facing=intent>0?direction(input.x,input.z):h.yaw;
    const n=h.lock>=0?h.lock:nearest(g,facing,4.7,1.82,1.2);
    h.aimed=n;
    h.yaw=n<0?facing:headingTo(h,g.foes[n]);
    ding(g,next===CHIME?"inhale":"whisper",h,.57);
  }
  mode(h,next);
  s.reply=0;
  if(cost) {
    h.energy-=cost;
    h.wait=26;
  }
  s.buffer_time=0;
}
function playerStep(g:Frame,parry:boolean) {
  const {hero:h,s,key:k}=g;
  ++h.age;
  reduce(h,aTimers);
  if(h.beat>0)--h.beat;
  if(h.mode===LOST)return;
  if(h.mode!==STOP && h.age>=durations[h.mode])mode(h,STOP);
  target(g);
  let x=Number(k.held("right"))-Number(k.held("left"))+k.value("move_x")*.001;
  let z=Number(k.held("back"))-Number(k.held("forward"))+k.value("move_z")*.001;
  const power=length2(x,z);
  const intent=sat((power-.14)/.86);
  if(power>0){x*=intent/power;z*=intent/power}
  const move=relative(vec(0,0,0),s.cam_yaw,x,0,-z);
  requestAction(g,move,intent,parry);
  let recover=!h.wait;
  if(h.mode===STOP) {
    const rush=k.held("sprint") && h.energy>1 && intent>0 && !h.pant;
    const max=rush?6.1:h.lock>=0?3.54:3.75;
    // The approach is camera-relative. With a target fixed, backpedal
    // and sidestep without rotating the hands away from that target.
    if(h.lock>=0)h.yaw=turnHeading(h.yaw,headingTo(h,g.foes[h.lock]),.32);
    else if(intent>0)h.yaw=turnHeading(h.yaw,direction(move.x,move.z),.27);
    const a=lerp(h.vx,move.x*max,.39),b=lerp(h.vz,move.z*max,.39);
    walkBy(g,h,a/60,b/60,.38);
    if(rush&&nearest(g,h.yaw,13,Math.PI,0)>=0) {
      h.energy-=.18;h.wait=18;recover=false;
    }
  } else if(h.mode===DASH) {
    if(h.age<22) {
      // The landing disk must also fit the first step of the next action.
      drive(g,h,h.dash_yaw,12.6*(1-ease((h.age-10)/12)),.38);
      if(h.age%4===0)flare(g,"evade",above(h,.31),h.dash_yaw);
    }
  } else if(h.mode===PARRY) {
    recover=false;
  } else if(h.mode===RIPOSTE){
    returnStep(g);
    recover=false;
  } else if(h.mode===QUICK||h.mode===CHIME) {
    const heavy=h.mode===CHIME,impact=heavy?35:13;
    if(h.aimed>=0 && h.age<impact && g.foes[h.aimed].hp>0)
      h.yaw=turnHeading(h.yaw,headingTo(h,g.foes[h.aimed]),.23);
    if(h.age>impact-11 && h.age<=impact+3)
      drive(g,h,h.yaw,heavy?4.35:3.34,.38);
    if(h.age===impact)strike(g,heavy);
    recover=false;
  } else if(h.mode===TONIC && h.age===64) {
    h.flasks--;
    h.hp=Math.min(maxHealth(s),h.hp+61);
    s.debt=0;
    flare(g,"heal",above(h,1.1),h.yaw);ding(g,"heal",h);
  } else if(h.mode===STUNG && h.age<10) {
    drive(g,h,h.impulse,h.throw*(1-h.age/10),.38);
  }
  h.energy=sat(h.energy+(recover?.69:0),0,100);
  if(h.energy<1)h.pant=1;
  if(h.energy>=24)h.pant=0;
}
