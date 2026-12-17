// The same frame drives menus, the directional needle and the character rigs.
// Measurements used for testing are never needed by the display.
function storyCaption(g:Frame) {
  const {s}=g,t=s.elapsed;
  if(s.film===INTRO) {
    if(s.stage>0)return 4+s.stage;
    return t<286?1:t<552?2:t<872?3:t<1188?4:0;
  }
  if(s.film===BEGIN_BOSS)return t<220?0:t<453?9:t<600?10:11;
  if(s.film===REVEAL)return t<172?0:t<305?12:13;
  if(s.film===LAMENT)return t<199?0:t<485?14:15;
  if(s.film===DAWN)return (s.mercy?16:18)+(t<341?0:1);
  return 0;
}
function instruction(g:Frame) {
  const {s,hero:h}=g;
  if(s.reply>0)return 20;
  if(h.hp<63 && h.flasks>0)return 7;
  if(s.stage===5) {
    if(s.awoken===2)return 0;
    if(s.awoken===1 && s.phase_hits<6)return 16;
    return !s.awoken && s.phase_hits<3?15:0;
  }
  if(s.stage===0) {
    if(h.z>154 && h.x<1.6)return s.active<110?1:6;
    if(h.z>146 && !has(s.read,1) && dist(h,g.area.memories[0])<9)return 18;
    // At sprint speed the player can cross this street in a second.
    // Separate the approach, the opening and the return from the bridge.
    if(!has(s.bits,3) && Math.abs(h.x)<14) {
      const {south,mid,before,past}=crossing(g);
      if(past) {
        const toward=headingTo(h,vec(0,h.y,mid));
        return Math.abs(wrap(toward-s.cam_yaw))>1.91?22:9;
      }
      if(!before)return s.bits&3?23:5;
      if(h.z<south+12)return 21;
    }
    if(s.kills===0 && h.z>142)return 2;
    if(s.kills===0 && !s.parries && h.lock>=0 && h.z>108)return 19;
    if(s.kills===0)return 3;
    if(s.kills===1 && h.z>114)return 4;
    if(has(s.bits,3) && bound(g,3) && h.z>64)return 17;
  }
  if(s.stage===1 && h.z>97 && !s.bits)return 11;
  if(s.stage===2 && h.z>86 && !s.bits)return 12;
  if(s.stage===3 && h.z>89 && !s.bits)return 13;
  if(s.stage===4 && h.z>92 && !s.bits)return 14;
  if(s.echo>=75 && s.kills<4)return 8;
  if(g.area.enemies.some((home,i)=>home.kind==="singer"&&g.foes[i].mode===RITE))return 10;
  return 0;
}
function guidance(g:Frame) {
  const {s,area,hero:h}=g;
  let p=vec(area.exit[0],h.y,area.exit[1]);
  let title=7,best=1e6;
  for(let i=0;i<area.memories.length;i++) {
    const m=area.memories[i];
    if(m.kind!=="bell"||has(s.read,1<<i)||!has(s.bits,m.requires))continue;
    const d=dist(h,m);
    if(d>best)continue;
    p=m;best=d;
    title=s.stage+1;
    if(s.stage===2 && m.requires)title=12;
    else if((s.stage===0||s.stage===1||s.stage===3) && (s.bits&3))
      title=m.x>0?10:11;
    if(d<=14 && bound(g,m.watch)) {
      let nearest=1e6;
      for(let j=0;j<area.enemies.length;j++){
        const f=g.foes[j];
        if(f.hp>0 && area.enemies[j].watch===m.watch && dist(h,f)<nearest) {
          nearest=dist(h,f);p=f;
        }
      }
      title=9;
    }
  }
  if(s.stage===5)title=6;
  if(s.stage===0 && title===7 && bound(g,3)) {
    title=8;
    p=g.foes[area.enemies.findIndex(e=>e.watch===3)];
  }
  // From the gate the bells lie behind two walls. Route the needle
  // down the bridge and around the actual corner of the crossing.
  if(s.stage===0 && title!==9) {
    const side=Math.sign(p.x);
    const {mid,past,before}=crossing(g);
    if((title===1||title===10||title===11) && Math.abs(h.x)<14) {
      p=vec(side*(past||before?2:23),h.y,mid);
    }else if(Math.abs(h.x)>14 && (p.x*h.x<0 || p.z<70)) {
      p=vec(0,h.y,mid);
    }
  }
  const rel=wrap(headingTo(h,p)-s.cam_yaw);
  return [title,(32+Math.round(32*rel/TAU))%32];
}
function panel(g:Frame) {
  const {s,hero:h,w}=g;
  function show(key:string,value:number|boolean) {
    const name="ui_"+key;
    if(w.value(name)!==Number(value))w.set(name,Number(value));
  }
  const on=!s.paused&&!s.hidden,live=on&&s.started&&!s.film&&h.hp>0;
  const title=!s.started;
  const guide=live && (s.stage!==5 || s.awoken===2);
  const boss=live && !guide;
  const focus=h.lock>=0?h.lock:s.target_timer>0?s.last_target:-1;
  const enemy=boss?0:focus;
  const f=enemy>=0?g.foes[enemy]:undefined;
  const kind=f?g.area.enemies[enemy].kind:"";
  const seen=live && f && f.hp>0;
  const released=!!(live && !boss && f && f.mode===FADING && f.age<106);
  const duel=(!!seen || released) && !boss;
  const danger=!!seen && (f!.broken>0?2:s.glance?1:0);
  const opening=s.film===INTRO && !s.stage;
  const age=s.elapsed;
  const film=on && !title && !!s.film && !s.finish;
  const end=chapterLength(g);
  const dissolve=Math.min(ease(age/33),ease((end-age)/33));
  const chapter=s.message===10+s.stage;
  const card=live && chapter && s.message_age>0 && !duel;
  const toast=live && s.message_age>0 && !chapter && !boss?s.message:0;
  const gate=s.stage===0 && s.prompt===5 && h.z<14;
  const tip=live && !toast && !released?(gate?9:s.prompt?0:instruction(g)):0;
  const [objective,bearing]=guide?guidance(g):[0,0];
  const flash=.5+.5*Math.cos(s.clock*.115);
  show("start",title);
  show("lead",.86+.14*Math.sin(s.clock*.042));
  show("menu",.196);
  show("controls",s.paused);
  show("corner",.63);
  show("player",!!live);
  show("hp",sat(h.hp/maxHealth(s)));
  show("recovery",sat((h.hp+s.debt)/maxHealth(s)));
  show("breath",sat(h.energy/100));
  show("echo",sat(s.echo/75));
  show("ready",live&&s.echo>=75);
  show("meter",live&&s.echo>=75&&h.mode===STOP);
  show("glint",.54+.4*flash);
  show("flask",h.flasks);
  show("compass",!!guide);
  show("heading",guide&&!card);
  show("objective",objective);
  show("needle",bearing);
  show("enemies",duel);
  show("release",released?ease((106-f!.age)/24)*ease(f!.age/8):0);
  show("sigil",seen&&h.lock>=0?(boss?2:1):0);
  show("marks",duel&&danger?danger:0);
  show("target",duel?["votary","hound","singer","beadle"].indexOf(kind)+1:0);
  show("foe_hp",seen?sat(f!.hp/foeVital[kind]):0);
  show("stagger",seen?sat(f!.breakage/resistance(kind)):0);
  show("boss",!!boss);
  show("ward",boss?1+s.awoken:0);
  show("tooth",boss&&danger?danger:0);
  show("prompt",live?s.prompt:0);
  show("area",!!card);
  show("hazy",card?sat(Math.min(278-s.message_age,s.message_age)/42):0);
  show("risk",live?Math.max(.82*s.vignette/27,h.hp<37?.36+.16*flash:0):0);
  show("quiet",!!(toast||tip));
  show("toast",toast);
  show("tutorial",tip);
  show("textfade",toast?ease(s.message_age/36):1);
  show("fallen",on&&!s.film&&h.hp<=0&&h.age>16);
  show("strips",film);
  show("skip",film&&age>25&&s.film!==RETURN);
  show("fold",film?sat(Math.min(age,end-age)/21):0);
  show("caption",film?storyCaption(g):0);
  show("ease",film?dissolve:0);
  show("shadow",s.finish?.4:!s.started?0:s.film===RETURN?.56*(1-dissolve):
    opening&&age<49?1-ease(age/49):!s.film&&h.hp<=0?.67*ease(h.age/145):0);
  show("win",s.finish);
  show("choice",s.finish?(s.mercy?1:2):0);
}
