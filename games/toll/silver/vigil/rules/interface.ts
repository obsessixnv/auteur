function advice(s:S):number{
  if(s.stage===0){
    const p=seal(s.seals),d=hyp(s.x-p.x,s.z-p.z)
    const facingSeal=Math.abs(angles(s.yaw,heading(p.x-s.x,p.z-s.z)))
    if(s.seals<2&&d<2.55)return 3
    if(s.seals===0){
      if(s.moving<1.53)return 1
      if(facingSeal>1.3)return 21
      return 2
    }
    if(s.seals<2&&s.z<24.76&&facingSeal>1.26)return 21
    if(s.deadlane>0)return 27
    if(s.wt&&s.wz<s.z&&s.z-s.wz<12.5&&s.z-s.wz>.15){
      if(behindStone(player(s),V(s.x,0,s.wz),-.06))return 17
      return 4
    }
    if(s.seals===1){
      if(s.pulse<105&&s.z>30)return 4
      if(s.z>28&&s.pulse>158)return 7
      return 5
    }
    if(s.z<12.83&&Math.abs(s.x)>2.713)return 25
    return s.broken?18:6
  }
  if(s.stage===2){
    if(s.perfect>0)return 11
    if(s.votive&&s.answer===1&&s.kind===7&&s.votive<91)return 33
    if(s.votive&&s.answer===2&&s.votive<92)return s.wt&&!s.volley?34:35
    if(s.votive&&s.answer===3&&s.votive<78)return 36
    if(!s.votive&&!s.links&&s.kind!==1){
      if(inReach(s)){
        if(appeals(s))return s.ba<68||s.singlecut?32:4
        if(s.wt&&!s.volley)return 4
        if(!s.kind||s.kind===2)return 31
      }
      if(s.age<80&&nearBell(s)<3.42&&s.z>6.36&&s.x>-2.41&&s.focus)return 30
    }
    if(s.elapsed>=7560&&s.elapsed<7780)return 13
    if(s.elapsed>=6990&&s.elapsed<7170)return 28
    if(!s.focus)return 14
    if(s.kind===4){
      const p=resonator(s.goal)
      if(s.ba>36&&hyp(p.x-s.x,p.z-s.z)<2.57)return 3
      if(s.windflash>0&&s.wt)return 4
      return s.links===3?23:24
    }
    if(s.kind===6)return 19
    if(s.deadlane>0)return 17
    if(s.kind===2&&s.ba<137&&behindStone(keeper(s),player(s),-.074))return 17
    if(s.kind===2&&s.ba<83&&s.beat<4){
      if(s.ba>=49||separation(s)<4.4)return 4
      return 7
    }
    if(s.stage===2&&s.blocked>0)return 10
    if(s.kind===1&&s.ba<70&&s.beat<4)return s.beat<2?29:9
    if(s.beat<=2&&s.age>140)return 8
    if(s.age<72&&s.deaths===0)return 8
  }
  if(s.stage===4){
    if(hyp(s.x,s.z+6.8)>2.02){
      return Math.abs(angles(s.yaw,heading(-s.x,-6.8-s.z)))>1.53?22:12
    }
  }
  return 0
}
function display(w:World,s:S){
  const t=s.age
  const ending=s.stage===5||s.stage===6
  s.healthbar=s.health/5;s.lifebar=s.life/42
  s.healthghost=Math.max(s.healthbar,s.healthghost-.0048)
  s.lifeghost=Math.max(s.lifebar,s.lifeghost-.0024)
  s.cooldown=1-s.evade/47
  s.blood=s.stage===7?.49*(1-ease(0,90,t)):s.impact/23
  if(s.health===1&&s.stage===2)s.blood=Math.max(s.blood,.16+.063*Math.cos(t*.081))
  s.bossbar=s.stage===2?ease(0,27,t):s.stage===3?1-ease(31,69,t):0
  s.hud=Number(s.stage===0||s.stage===2||s.stage===4)
  s.dusk=Number(s.lightleft<=0)
  s.moonstage=Math.floor(24*(1-s.lightleft))
  s.helpmark=s.hud&&s.stage===2?.76:0
  s.title=s.stage===0&&!s.seals?1-ease(2.48,6.12,Math.max(s.moving,s.acted?1.42+s.elapsed*.021:0)):0
  const near=nearBell(s)
  const shown=s.stage===2&&!s.votive&&!s.links&&s.kind!==1
  const visit=Math.max((1-ease(91,138,t))*(1-ease(3.43,4.04,near)),1-ease(2.48,3.04,near))
  s.prayercard=shown?visit*ease(0,12,t):0
  s.prayerbeat=s.prayercard*Number(appeals(s))
  s.prayerbar=appeals(s)&&!s.votive?clamp(1-s.ba/68):0
  const cue=advice(s)
  if(s.hint!==cue){
    s.hint=cue;s.hintshow=.18
  }
  s.hintshow=cue?Math.min(1,s.hintshow+.084):0
  s.riposte=s.stage===2?clamp(s.counter/27)*clamp(1-s.perfect/29):0
  s.recovery=s.hud?clamp(s.restored/19)*clamp((83-s.restored)/11):0
  s.glint=Math.max(s.perfect/48,s.restored/168)
  s.intro=s.stage===1?1:0
  s.letterbox=ending?1-ease(328,431,t):s.intro
  s.phrase=t<126?0:1
  s.quote=s.intro*(s.phrase===0?ease(0,24,t)-ease(102,128,t):ease(131,157,t)-ease(234,261,t))
  s.savebadge=s.stage===2&&s.deaths===0?ease(0,24,t)-ease(128,168,t):0
  s.mourning=s.stage===7?ease(20,54,t):0
  s.decision=s.stage===4&&hyp(s.x,s.z+6.8)<=2.02?Math.min(s.decision+.072,1):0
  const flare=ease(100,125,t)-ease(132,166,t)
  s.flash=s.stage===5?.812*flare:0
  s.coldflash=s.stage===6?.69*flare:0
  s.gloam=.24*s.sunset
  if(ending)s.gloam=mix(s.gloam,s.stage===5?0:.176,ease(95,154,t))
  s.final=ending?ease(404,484,t):0
}
