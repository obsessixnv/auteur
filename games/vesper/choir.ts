// The animation and the danger zone share one clock. All commitments
// have a visible anticipation, a bounded impact and a recovery window.
const moves=[
  {name:"sweep",length:77,impact:41,power:21,reach:2.16,angle:1.16,cool:37}, // votary
  {name:"leap",length:61,impact:35,power:17,reach:1.54,angle:1.32,cool:48},
  {name:"rain",length:126,impact:85,power:25,reach:1.84,angle:0,cool:51},
  {name:"slam",length:116,impact:74,power:38,reach:2.92,angle:1.02,cool:34}, // beadle
  {name:"sweep",length:92,impact:52,power:26,reach:3.26,angle:1.88,cool:47},
  {name:"sweep",length:109,impact:62,power:31,reach:5.54,angle:2.20,cool:35}, // cantor
  {name:"slam",length:136,impact:87,power:44,reach:4.7,angle:1.21,cool:47},
  {name:"rain",length:201,impact:101,power:27,reach:2.36,angle:0,cool:56},
  {name:"sweep",length:91,impact:52,power:32,reach:6.25,angle:2.41,cool:25},
  {name:"slam",length:110,impact:70,power:42,reach:5.25,angle:1.31,cool:36},
  {name:"rain",length:181,impact:91,power:25,reach:2.64,angle:0,cool:32}
];
function rainLock(boss:boolean) { return boss?69:52 }
function threatAt(f:Agent) { return vec(f.mark_x,f.mark_y,f.mark_z) }
function mark(f:Agent,p:Place) { f.mark_x=p.x;f.mark_y=p.y;f.mark_z=p.z }
function strikePoint(f:Agent,card:number) {
  if(card===0)return threatAt(f);
  return relative(threatAt(f),f.yaw+(card-1)*TAU/5,0,0,5.36);
}
function resistanceTime(f:Agent) {
  const skill=moves[f.move];
  return skill.impact-f.age;
}
function announce(g:Frame,i:number,choice:number) {
  const f=g.foes[i],boss=choice>=5;
  f.move=choice;
  f.sequence++;
  mode(f,RITE);
  f.yaw=headingTo(f,g.hero);
  mark(f,g.hero);
  f.confirm=0;
  const rain=moves[choice].name==="rain";
  ding(g,rain?"curse":boss?"brass":choice===1?"snarl":choice>=3?"cry":"breath",f);
  if(boss)rumble(g.s,6);
}
function rainCheck(g:Frame,i:number) {
  const f=g.foes[i],skill=moves[f.move];
  const boss=f.move>=5;
  if(f.age<skill.impact-rainLock(boss))mark(f,g.hero);
  const hits=boss?6:1;
  for(let j=0;j<hits;j++) {
    const trigger=skill.impact+(j===0?0:34+Math.floor((j-1)/2)*10);
    if(f.age!==trigger)continue;
    const here=strikePoint(f,j);
    here.y=ground(g.area,here.x,here.z);
    if(!free(g,here.x,here.z,here.y,0))continue;
    flare(g,"pillar",above(here,.13),f.yaw,boss?1.55:1);
    ding(g,"fall",here,boss?.83:.68);
    if(dist(g.hero,here)<skill.reach && Math.abs(here.y-g.hero.y)<1.5)
      injure(g,skill.power,i,3);
  }
  if(boss && f.age===skill.impact)rumble(g.s,11);
}

function activeRite(g:Frame,i:number) {
  const f=g.foes[i],skill=moves[f.move],target=g.hero;
  const left=skill.impact-f.age;
  const boss=f.move>=5,kind=g.area.enemies[i].kind,r=foeSize[kind];
  if(left>(boss?31:20))f.yaw=turnHeading(f.yaw,headingTo(f,target),.063);
  if(skill.name==="rain")rainCheck(g,i);
  else {
    if(left===tellBefore && canTurn(skill.name))ding(g,"warning",f,.53);
    if(skill.name==="leap" && left>=-3 && left<20)drive(g,f,f.yaw,8.35,r);
    if(skill.name==="sweep" && left>=0 && left<16)drive(g,f,f.yaw,boss?3.5:2.3,r);
    if(skill.name==="slam" && left>0 && left<17)drive(g,f,f.yaw,boss?5.4:3.42,r);
    if(left===3)ding(g,skill.name==="slam"?"descend":"rush",f);
    if(left===0) {
      f.confirm=1;
      const slam=skill.name==="slam";
      const p=relative(f,f.yaw,0,slam?.08:.96,skill.reach*.67);
      const touch=dist(f,target)<=skill.reach && follows(f,target,f.yaw,skill.angle);
      const shock=slam&&dist(p,target)<(boss?2.45:1.4);
      const contact=(touch||shock) && Math.abs(f.y-target.y)<1.8 && clear(g,f,target);
      // The blow ended on the fork. Never leave a second impact at
      // the far end of the interrupted swing.
      if(contact&&touch&&turnBlow(g,i))return;
      flare(g,slam?"smash":"thorn",p,f.yaw,boss?2:kind==="beadle"?1.5:1);
      ding(g,slam?"crash":"sweep",p,boss?1:.73);
      if(slam||boss)rumble(g.s,boss?15:7);
      if(contact)injure(g,skill.power,i,boss?8:slam?6:3);
    }
    // A second gilded ring rolls out of the molten floor. Dodge
    // through it or stay inside the circle once the hand lands.
    if(f.move===9 && left<=-9 && left>=-39) {
      const ring=1.2+(-left-9)*.26;
      if(left===-9) {
        flare(g,"wave",above(f,.04),f.yaw,2);
        ding(g,"crack",f);
      }
      if(Math.abs(dist(f,target)-ring)<.39 && clear(g,f,target))
        injure(g,21,i,5);
    }
  }
  if(f.age>=skill.length) {
    mode(f,RECOVER);
    f.delay=skill.cool;
    f.wait=skill.cool;
  }
}

function wantRite(g:Frame,i:number,d:number) {
  const f=g.foes[i],kind=g.area.enemies[i].kind;
  if(kind==="cantor") {
    const set=g.s.awoken?[2,0,1,0,1,2,1,0]:[0,1,0,2,1,2];
    let choice=set[f.sequence%set.length];
    if(d>11 && f.age>111)choice=2;
    const offset=g.s.awoken?8:5;
    return (choice===2||d<moves[offset+choice].reach+.71)?offset+choice:-1;
  }
  if(kind==="singer")return d<13.8?2:-1;
  if(kind==="hound")return d<4.2?1:-1;
  if(kind==="beadle")return d<3.65?(3+(f.sequence%2)):-1;
  return d<2.54?0:-1;
}
function enemyStep(g:Frame,i:number) {
  const {s,area,hero:h}=g,f=g.foes[i],home=area.enemies[i];
  const {kind}=home,boss=kind==="cantor",r=foeSize[kind];
  ++f.age;
  reduce(f,aTimers);
  for(const key of ["alert","calm","broken","break_resist"])if(f[key]>0)--f[key];
  if(f.mode===FADING && !boss && f.age>=2 && f.age<=25) {
    const pace=(kind==="beadle"?.062:kind==="hound"?.128:.113)*(1-ease((f.age-2)/23));
    walkBy(g,f,f.mark_x*pace,f.mark_z*pace,r);
  }
  if(f.hp<=0||f.mode===MOLT||h.hp<=0)return;
  if(!f.calm)f.breakage=Math.max(0,f.breakage-.23);
  const d=dist(f,h);
  if(f.mode===RITE) { activeRite(g,i);return }
  if(f.mode===STUN||f.mode===RECOVER) {
    if(f.age<f.delay)return;
    mode(f,SEEK);
  }
  const visible=d<home.range+5 && Math.abs(f.y-h.y)<5.5 && clear(g,f,h);
  if(f.mode===PATROL) {
    if(!boss && !f.alert && !(visible && d<home.range &&
        (d<6.2||home.kind==="hound"||follows(f,h,f.yaw,2.38)))) {
      if(home.roam && d<42) {
        const to=vec(home.x+home.roam*Math.sin(.014*s.clock+i),home.y,home.z);
        if(dist(f,to)>.21) {
          f.yaw=turnHeading(f.yaw,headingTo(f,to),.05);
          drive(g,f,f.yaw,.92,r);
        }
      }
      return;
    }
    f.alert=360;
    mode(f,SEEK);
    f.wait=kind==="hound"?7:25;
    if(!boss)ding(g,kind==="hound"?"snarl":"rouse",f,.79);
  }
  if(visible||boss)f.alert=390;
  if(!boss && (!f.alert || (dist(home,f)>27 && d>8))) {
    if(dist(home,f)>.35) {
      f.yaw=turnHeading(f.yaw,headingTo(f,home),.09);
      pursue(g,f,home,r,1.97);
    } else {
      mode(f,PATROL);
      f.yaw=home.yaw;
    }
    return;
  }
  f.yaw=turnHeading(f.yaw,headingTo(f,h),boss?.045:.116);
  const card=wantRite(g,i,d);
  if(card>=0 && !f.wait && visible && follows(f,h,f.yaw,.52)) {
    // Let the player read individual attacks in a crowd.
    const committed=g.foes.filter(o=>o.mode===RITE);
    if(committed.length<2 && !committed.some(o=>Math.abs(resistanceTime(o)-moves[card].impact)<21)){
      announce(g,i,card);
      return;
    }
  }
  if(kind==="singer" && d<4.25)drive(g,f,f.yaw,-1.05,r);
  else if(d>(kind==="singer"?10:boss?3.9:r+1.04))pursue(g,f,h,r,foePace[kind]*(boss&&s.awoken?1.35:1));
  else if(!boss && card>=0)drive(g,f,f.yaw+(i%2?.5:-.5)*Math.PI,.55,r);
}
