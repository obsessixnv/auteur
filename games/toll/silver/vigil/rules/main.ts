// The last bell. All persistent fields live in the scene, including the animation clocks.
// Stage 0 road · 1 reveal · 2 duel · 3 vanquished · 4 rope · 5 ring · 6 sever · 7 death
function change(s:S,stage:number){s.stage=stage;s.age=0;s.queue=0;s.channel=0}
function shake(s:S,force:number){s.shake=Math.max(s.shake,force)}
function expire(s:S){
  for(const name of ["hurt","evade","perfect","counter","blink","blocked","broken","stun","impact","windflash","queue","restored","dodgequeue","flashcue","herald"])
    if(s[name]>0)s[name]--
  s.shake*=.879
}
function startDuel(w:World,s:S,retry:boolean){
  change(s,retry?2:1)
  hangAgain(s)
  s.health=5;s.life=42;s.bx=0;s.bz=-2.4;s.x=0;s.z=7.92;s.dir=0;s.bdir=PI;s.kind=0;s.beat=0;s.ba=0
  s.focus=1;s.yaw=0;s.pitch=-.13;s.queue=0;s.dodge=0;s.evade=0;s.walk=0;s.bwalk=0;s.attack=0;s.combo=0;s.stride=0
  s.blink=0;s.hurt=0;s.wt=0;s.lanes=0;s.volley=0;s.enraged=0;s.perfect=0;s.counter=0;s.stun=0
  s.healthbar=1;s.healthghost=1;s.lifebar=1;s.lifeghost=1;s.camd=3.35;s.camb=1.87
  s.links=0;s.guard=0;s.herald=0;s.restored=0;s.dodgequeue=0;s.flashcue=0;s.deadlane=0
  s.impact=0;s.blocked=0;s.sealhits=2;s.parries=0;s.step=0;s.bstep=0
  if(!retry){
    s.saved=1;s.savedtime=s.elapsed
    cue(w,"lock")
  }else{
    s.elapsed=s.savedtime
    cue(w,"breathe")
  }
}
function degrade(s:S){
  if(s.acted&&s.stage!==1&&s.stage<3)s.elapsed++
  s.sunset=ease(0,7560,s.elapsed)
  s.lightleft=clamp(1-s.elapsed/7560)
}
function danger(w:World,s:S,bx:number,bz:number,kind:number){
  if(s.stage!==0&&s.stage!==2)return
  if(s.dodge>0&&s.dodge<=25){
    s.perfect=45;s.counter=128;s.escapes++
    s.freeze=3
    cue(w,"parry")
    w.effect("sparks",up(player(s),.52),V(0,1,0))
    return
  }
  if(s.hurt>0)return
  s.health--;s.hurt=80;s.impact=23;s.stun=15;s.freeze=5;s.attack=0;s.queue=0
  if(kind===1)s.hits++;else s.wavehits++
  shake(s,1.3)
  const d=heading(s.x-bx,s.z-bz)
  s.face=d
  w.effect("sparks",up(player(s),1.1),front(d))
  w.effect("dust",up(player(s),.5))
  cue(w,"hurt")
  if(s.health<=0){
    s.fault=s.links?3:kind
    change(s,7)
    s.deaths++;s.focus=0;s.dodge=0;s.freeze=0;s.walk=0;s.bwalk=0
    cue(w,"death")
  }
}
function release(w:World,s:S,p:P,a:number){
  s.wx=p.x;s.wz=p.z;s.castx=p.x;s.castz=p.z;s.wa=a;s.wt=1;s.lanes=511;s.sheets++
  s.deflected=0;s.deadlane=0
  if(s.stage===2&&s.kind===2){
    for(let i=0;i<9;i++){
      const n=wavePoint(s,i)
      const near=from(n,s.wa,0,0,-1.621)
      if(behindStone(near,n,.116))s.lanes-=1<<i
    }
  }
  w.effect("dust",p)
  w.effect("sparks",p)
  cue(w,"wave",p)
  shake(s,.68)
}
function wavePoint(s:S,i:number):P{return from(V(s.wx,0,s.wz),s.wa,(i-4)*.88,0,0)}
function driveWave(w:World,s:S){
  if(!s.wt)return
  if(s.stage!==0&&s.stage!==2){s.wt=0;s.lanes=0;return}
  const sp=s.stage===0?.141:(s.lightleft<=0?.216:s.enraged?.181:.158)
  s.wx+=sp*Math.sin(s.wa);s.wz-=sp*Math.cos(s.wa);s.wt++
  const center=V(s.wx,0,s.wz)
  const relative=diff(player(s),center)
  const l=side(s.wa),f=front(s.wa)
  const crossDistance=relative.x*l.x+relative.z*l.z
  const forwardDistance=relative.x*f.x+relative.z*f.z
  const lineStart=from(V(s.castx,0,s.castz),s.wa,crossDistance,0,0)
  const screened=Math.abs(crossDistance)<4.03&&behindStone(lineStart,player(s),.08)
  if(screened&&Math.abs(forwardDistance)<.37&&!s.deflected){
    s.deflected=1;s.sheltevents++;s.deadlane=68
  }
  for(let i=0;i<9;i++){
    const bit=1<<i
    if(!(bit&s.lanes))continue
    const p=wavePoint(s,i)
    let stop=s.stage===0?p.z>48.5:Math.abs(p.x)>9.7||Math.abs(p.z)>9.82
    for(const c of pillars)if(hyp(c[0]-p.x,c[1]-p.z)<c[2]+.16){stop=true;break}
    if(stop){
      if((s.wt+i)%4===0)w.effect("dust",p)
      if(s.stage===2&&i===4)cue(w,"scrape",p,.3)
      s.lanes-=bit
      continue
    }
    if(!screened&&!s.volley&&hyp(s.x-p.x,s.z-p.z)<.707){
      s.volley=1
      danger(w,s,p.x,p.z,2)
    }
  }
  if(s.wt>174||s.lanes===0){s.wt=0;s.lanes=0}
}
function road(w:World,s:S){
  if(s.seals>0&&s.z>10.23){
    s.pulse++
    if(s.pulse===27&&!(s.seals===1&&s.z<24.75&&s.attack)){cue(w,"warning");s.windflash=65}
    if(s.pulse===89){
      const x=clamp(s.x,-1,1)
      s.volley=0
      release(w,s,V(x,0,s.seals===1?22.5:9.85),PI)
    }
    if(s.pulse>=303)s.pulse=0
  }
  if(s.seals===2&&s.z<8.76)startDuel(w,s,false)
}
function landStrike(w:World,s:S){
  if(s.stage===0&&s.seals<2){
    const p=seal(s.seals)
    if(hyp(p.x-s.x,p.z-s.z)<2.57){
      s.seals++;s.sealhits++;s.herald=122;s.broken=58;s.pulse=0;s.freeze=5;s.wt=0;s.lanes=0
      w.effect("sparks",p);w.effect("sparks",p,V(.3,.4,.7));w.effect("dust",p)
      shake(s,.73)
      cue(w,"seal",p)
      return
    }
  }
  if(s.stage!==2)return
  if(cutPrayer(w,s)||cutBond(w,s))return
  const to=heading(s.bx-s.x,s.bz-s.z)
  const d=separation(s)
  if(d>2.65||Math.abs(angles(s.dir,to))>1.3||behindStone(player(s),keeper(s),-.1)){
    s.misses++
    return
  }
  const pos=from(keeper(s),to,0,1.32,-.53)
  const shield=(s.kind===2&&s.ba<81)||(s.kind===1&&s.ba<64)||s.kind===4
  w.effect("sparks",pos,front(to+PI))
  if(shield&&(s.counter===0||s.kind===4)){
    cue(w,"clang",pos)
    s.blocked=16;s.freeze=3
    shake(s,.41)
    s.blocks++
    return
  }
  const dmg=s.counter?2:1
  if(s.counter){s.parries++;s.counter=0
    if(s.parries%3===0&&s.health<5){s.health++;s.restored=82}
    w.effect("sparks",pos,V(0,1,0))}
  cue(w,dmg===2?"critical":"strike",pos)
  s.blade++;s.life=Math.max(0,s.life-dmg);s.freeze=dmg===2?6:3;s.blink=16
  shake(s,dmg===2?.94:.58)
  if(s.life<=0){
    change(s,3)
    s.kind=5;s.ba=0;s.bwalk=0;s.lanes=0;s.wt=0;s.walk=0
    s.focus=0;s.hurt=0;s.freeze=6;s.dodge=0
    cue(w,"break")
  }else if(!s.enraged&&s.life<=21){
    beginChant(w,s)
  }
}
function adventurer(w:World,s:S,p:Player){
  const u=p.value("right")-p.value("left"),v=p.value("forward")-p.value("back")
  const mag=hyp(u,v),desired=mag?s.yaw+Math.atan2(u,v):s.dir
  const aim=inReach(s)?votivePoint():timedTarget(s)
  const to=heading(aim.x-s.x,aim.z-s.z)
  const targetRange=hyp(aim.x-s.x,aim.z-s.z)
  if(p.pressed("strike"))s.queue=12
  if(p.pressed("dodge"))s.dodgequeue=8
  if(s.dodge>0&&++s.dodge>32)s.dodge=0
  if(s.dodgequeue&&!s.evade&&!s.stun){
    s.dodge=1;s.evade=47;s.dodgequeue=0;s.dash=mag?desired:s.stage===2?to+PI:desired;s.queue=0;s.attack=0
    cue(w,"dash")
    w.effect("dust",player(s))
  }
  if(s.attack>0&&++s.attack>39)s.attack=0
  if(!s.attack)s.singlecut=0
  else if(s.attack<10&&inReach(s))s.singlecut=1
  if((s.queue||p.held("strike"))&&!s.stun&&!s.attack&&(!s.dodge||s.dodge>24)){
    s.singlecut=Number(inReach(s))
    s.combo=s.combo>0?-1:1;s.attack=1;s.dodge=0;s.queue=0
    if(s.stage===2&&(targetRange<4.8||s.focus))s.dir=to
    else if(s.stage===0&&s.seals<2&&hyp(seal(s.seals).x-s.x,seal(s.seals).z-s.z)<3.15)
      s.dir=heading(seal(s.seals).x-s.x,seal(s.seals).z-s.z)
    else s.dir=mag?desired:s.yaw
  }
  if(s.attack===7)cue(w,"swish",up(player(s),1))
  let speed=mag?(s.stage===2?.064:.055)*(p.held("sprint")?1.38:1):0
  let dir=desired
  if(s.stun){
    speed=.075*ramp(0,14,s.stun);dir=s.face
  }else if(s.dodge){
    speed=.132*Math.sin(PI*s.dodge/33)+.008
    dir=s.dash
    s.dir=arc(s.dir,s.dash,.43)
  }else if(s.attack){
    speed*=.44
    if(s.attack<15&&s.attack>6){
      speed=.055
      dir=s.dir
    }
    if(s.stage===2&&s.attack<10&&targetRange<3.5)s.dir=arc(s.dir,to,.24)
  }else if(mag||s.focus){
    s.dir=arc(s.dir,s.focus?to:desired,.24)
  }
  let x=s.x+speed*Math.sin(dir),z=s.z-speed*Math.cos(dir)
  if(s.stage===2){
    for(let j=0;j<2;j++){
      if(s.links&(1<<j)){
        const p=resonator(j)
        const d=hyp(x-p.x,z-p.z)
        if(d>0&&d<1.09){
          x=p.x+(x-p.x)*1.09/d;z=p.z+(z-p.z)*1.09/d
        }
      }
    }
    if(!s.votive){
      const bell=votivePoint()
      const d=hyp(x-bell.x,z-bell.z)
      if(d<.93&&d>0){
        x=bell.x+.93*(x-bell.x)/d
        z=bell.z+.93*(z-bell.z)/d
      }
    }
    const d=hyp(x-s.bx,z-s.bz)
    if(d<1.85&&d>0){
      x=s.bx+1.85*(x-s.bx)/d
      z=s.bz+1.85*(z-s.bz)/d
    }
  }
  if(s.stage===4){
    const d=hyp(x,z+6.8)
    if(d<.849){const a=heading(x,z+6.8);x=Math.sin(a)*.849;z=-6.8-Math.cos(a)*.849}
  }
  const c=constrain(s,x,z,false)
  const travelled=hyp(s.x-c.x,s.z-c.z)
  s.x=c.x;s.z=c.z
  const walk=clamp(travelled/.055)*Number(!s.dodge&&!s.stun)
  s.walk=mix(s.walk,walk,.24)
  const step=Math.floor(s.step/PI+.5)
  s.step+=travelled*3.97
  if(walk>.4&&step!==Math.floor(s.step/PI+.5)){
    cue(w,step%2?"stepa":"stepb",player(s),.66)
  }
  s.stride=arc(s.stride,angles(s.dir,dir),.35)
  s.moving+=travelled
  if(s.attack===13)landStrike(w,s)
}
function bellkeeper(w:World,s:S){
  let d=separation(s),to=heading(s.x-s.bx,s.z-s.bz)
  s.ba++
  const dark=s.lightleft<=0
  const fast=Boolean(s.enraged||dark)
  const pattern=s.beat%5
  const wants=pattern===0||pattern===3
  const canSee=!behindStone(keeper(s),player(s),-.07)
  let step=0
  let move=to
  if(s.kind===0){
    s.bdir=arc(s.bdir,to,.15)
    const min=dark?17:fast?29:44
    if((s.ba>min&&(wants||d>7.5))||s.ba>225){
      s.kind=2;s.ba=0;s.guarded=0
      cue(w,"warning",up(keeper(s),1.2))
      if(!s.votive)cue(w,"invoke",votivePoint())
    }else if(s.ba>min&&d<3.36&&canSee){
      s.kind=1;s.ba=0;s.guarded=0
      cue(w,"raise",up(keeper(s),1.9))
    }else if(d>2.13||!canSee){
      step=dark?.069:fast?.055:.043
      if(d<5.24&&!wants&&canSee&&s.beat%2)move=to+(s.beat%4===1?.613:-.613)
      if(!canSee){
        for(const c of pillars){
          if(segment2(c[0],c[1],keeper(s),player(s))<1.05&&hyp(c[0]-s.bx,c[1]-s.bz)<2.15){
            const a=angles(to,heading(c[0]-s.bx,c[1]-s.bz))
            move=to+(a>=0?-1:1)*1.1
            break
          }
        }
      }
    }
  }else if(s.kind===1){
    if(s.ba<43)s.bdir=arc(s.bdir,to,.147)
    if(s.ba===44)s.flashcue=18
    if(s.ba>=45&&s.ba<63&&d>1.8){step=.084;move=s.bdir}
    if(s.ba===49)cue(w,"hammer",up(keeper(s),1.4))
    if(s.ba===69){
      const pos=from(keeper(s),s.bdir,-2.16,.11,1.9)
      w.effect("sparks",pos);w.effect("dust",pos)
      cue(w,"scrape",pos)
      shake(s,.47)
    }
    if(s.ba>(dark?116:fast?134:157)){
      s.kind=0;s.ba=0;s.beat++
    }
  }else if(s.kind===2){
    if(s.ba<=36&&d<5.6){
      step=-.132;move=s.bdir+(s.beat%2===0?.337:-.388)
      if(Math.abs(s.bx)>7||Math.abs(s.bz)>7)move=arc(move,heading(s.bx,s.bz),.473)
    }
    if(s.ba===64)s.flashcue=17
    if(s.ba<55)s.bdir=arc(s.bdir,to,.17)
    if(s.ba===80){
      s.volley=0
      const here=from(keeper(s),s.bdir,0,.03,1.61)
      release(w,s,here,s.bdir)
      if(d<2.1&&Math.abs(angles(s.bdir,to))<1.35&&canSee){
        s.volley=1
        danger(w,s,s.bx,s.bz,2)
      }
    }
    if(s.ba>(dark?141:fast?159:177)){s.kind=0;s.ba=0;s.beat++}
  }else if(s.kind===4){
    const travel=chant(w,s)
    step=norm(travel);move=heading(travel.x,travel.z)
  }else if(s.kind===7){
    // Give up only this stroke, then continue with the next beat.
    if(s.ba>46)s.bdir=arc(s.bdir,to,.089)
    if(s.ba>96){s.kind=0;s.ba=0}
  }else if(s.kind===6){
    s.bdir=arc(s.bdir,to,.067)
    if(s.ba>97){s.kind=0;s.ba=0}
  }
  if(s.blink>8&&s.kind!==4){step=-.028;move=to}
  const c=constrain(s,s.bx+step*Math.sin(move),s.bz-step*Math.cos(move),true)
  const moved=hyp(c.x-s.bx,c.z-s.bz)
  s.bx=c.x;s.bz=c.z
  const time=Math.floor(s.bstep/PI+.5)
  s.bstep+=moved*2.52;s.bwalk=mix(s.bwalk,clamp(moved/.046),.18)
  if(time!==Math.floor(s.bstep/PI+.5))cue(w,"boot",keeper(s),.64)
}
function eyes(s:S,p:Player){
  if(s.stage===2&&p.pressed("focus"))s.focus=s.focus?0:1
  const turn=.00245*p.value("turn")+.043*(p.value("turn_r")-p.value("turn_l"))
  s.yaw+=turn
  s.pitch=clamp(s.pitch-.002*p.value("look"),-.76,.97)
  if(s.focus){
    const aim=timedTarget(s)
    const v=angles(s.yaw,heading(aim.x-s.x,aim.z-s.z))
    s.yaw+=clamp(v*(s.dodge?.074:.132),-.072,.072)
    s.pitch=mix(s.pitch,-.17,.071)
  }
}
function atRope(w:World,s:S,p:Player){
  if(s.stage!==4)return
  if(hyp(s.x,s.z+6.8)>2.02){s.channel=0;s.choice=0;return}
  const sign=p.held("use")?1:p.held("cut")?-1:0
  if(s.choice!==sign){s.choice=sign;s.channel=0}
  if(!sign)return
  // Walk the hand to the loose end while keeping the body clear of the cord.
  s.attack=0;s.dodge=0;s.walk=.43*(1-ease(.5,1,s.channel))
  const a=arc(heading(s.x,s.z+6.8),PI,.119)
  const r=mix(hyp(s.x,s.z+6.8),1.24,.165)
  s.x=r*Math.sin(a);s.z=-6.8-r*Math.cos(a)
  s.step+=.14*s.walk
  s.dir=arc(s.dir,heading(-s.x,-6.8-s.z),.214)
  s.channel+=1/46
  if(s.channel>=1){
    change(s,sign===1?5:6)
    s.attack=0;s.dodge=0;s.walk=0;s.focus=0;s.dir=0;s.x=0;s.z=-5.56;s.counter=0
    cue(w,sign===1?"rope":"swish")
  }
}
function tale(w:World,s:S,p:Player){
  if(s.stage===1){
    if(s.age===48)cue(w,"toll")
    if(s.age>=286||p.pressed("use")||p.pressed("dodge")){
      change(s,2);s.yaw=0;s.pitch=-.13;s.focus=1
    }
  }else if(s.stage===3){
    s.ba=s.age
    if(s.attack>0&&++s.attack>39)s.attack=0
    if(s.age===43){w.effect("dust",keeper(s));cue(w,"fall",keeper(s));shake(s,1)}
    if(s.age>124){
      change(s,4)
      s.yaw=heading(-s.x,-6.8-s.z);s.pitch=-.14;s.attack=0;s.stun=0
      cue(w,"breathe")
    }
  }else if(s.stage===5||s.stage===6){
    if(s.age===24){cue(w,s.stage===5?"toll":"snap");shake(s,1)}
    if(s.age===130){cue(w,s.stage===5?"dawn":"night");shake(s,.87)}
    if(s.age===510){s.won=1;w.report("won",s.stage===5?1:2)}
  }else if(s.stage===7){
    if(s.kind===1||s.kind===2){
      s.ba+=.59
      if(s.ba>156){s.ba=0;s.kind=0}
    }
    if(s.age>54&&(p.pressed("use")||p.pressed("reset"))){
      if(s.saved)startDuel(w,s,true)
      else{
        change(s,0)
        s.x=0;s.z=s.seals===0?46.5:s.seals===1?37.9:20.9
        s.yaw=0;s.dir=0;s.pitch=0;s.health=5;s.hurt=0;s.attack=0;s.stun=0;s.wt=0;s.lanes=0;s.pulse=0
      }
    }
  }
}
rule("last_toll",w=>{
  const s:S={}
  for(const k of fields)s[k]=w.value(k)
  const p=w.player(1)
  if(p.pressed("pause")&&!s.won)s.pause=s.pause?0:1
  if(!s.pause){
    if(s.deadlane>0)s.deadlane--
    if(s.freeze>0){
      if(p.pressed("dodge"))s.dodgequeue=9
      if(p.pressed("strike"))s.queue=13
      s.freeze--
    }
    else{
      s.age++
      if(p.actions.length>0)s.acted=1
      expire(s)
      advancePrayer(w,s)
      degrade(s)
      if(s.elapsed===7560&&(s.stage===0||s.stage===2))cue(w,"toll")
      if(s.stage===0||s.stage===2||s.stage===4){
        eyes(s,p)
        if(s.stage!==4||s.channel===0)adventurer(w,s,p)
        if(s.stage===0)road(w,s)
        else if(s.stage===2)bellkeeper(w,s)
        else if(s.stage===4)atRope(w,s,p)
        driveWave(w,s)
      }else tale(w,s,p)
    }
    animate(w,s)
    lens(w,s)
    display(w,s)
  }else{
    for(const k of ["hintshow","title","hud","intro","quote","decision","bossbar","helpmark","final","riposte","savebadge","mourning","recovery","prayercard","prayerbeat"])s[k]=0
  }
  soundtrack(w,s)
  for(const k of fields)if(w.value(k)!==s[k])w.set(k,s[k])
})
