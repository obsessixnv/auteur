function lookInput(g:Deck){
  const {d,pad:p}=g
  function key(s:string){return Number(p.held(s))}
  const dx=p.value("pan")*.00281+p.value("view_x")*.000047+
        (key("pan_r")-key("pan_l"))*.039
  const dy=p.value("tilt")*.00244+p.value("view_y")*.000032+
        (key("tilt_down")-key("tilt_up"))*.028
  if(d.lock<0){
    d.azimuth=wrapAngle(d.azimuth-bounded(dx,-1,1))
    d.slope=bounded(d.slope+bounded(dy,-.54,.54),-.69,1.09)
  }
}
function compose(g:Deck,eye:Place,at:Place,iris=0,focus=at){
  const d=g.d,v=g.world.view(1)!
  g.eye=eye;g.target=at
  d.camera_x=eye.x;d.camera_y=eye.y;d.camera_z=eye.z
  d.iris=iris
  d.focus=Math.max(.31,Math.hypot(eye.x-focus.x,eye.y-focus.y,eye.z-focus.z))
  v.look(eye,at)
}
function follow(g:Deck){
  const {d,map}=g
  const f=g.enemy[d.lock]
  const big=!!f&&d.chapter===3
  const fallen=d.action===FALL
  // At a winch, ease towards the nearest three-quarter view so the
  // diver's helmet does not cover the hand on the crank. The stick
  // still controls azimuth. Preserve the normal camera collision test.
  let pan=0
  if(!f&&d.station>=0&&d.action===SEARCH){
    if(d.age===0)d.work_view=d.azimuth
    const gap=wrapAngle(d.work_view-map.fixtures[d.station].yaw)
    const side=gap>.42?1:-1
    const weight=curve(Math.min(d.age,d.span-d.age)/d.impact)
    pan=side*weight*bounded(1.25-gap*side,0,1.15)
  }
  d.work_pan+=bounded(pan-d.work_pan,-.073,.073)
  const orbit=d.azimuth+d.work_pan,detail=curve(Math.abs(d.work_pan)/.58)
  const close=big?5.36:3.86-.48*detail
  const radius=close+.396*bounded(Math.hypot(d.vx,d.vz)/7.46)+
    (d.action===FLY?.57:0)+(fallen?curve(d.age/123)*1.06:0)
  // Open the angle on a tight duel, preserving the orbit radius. Ease
  // back over the right shoulder on release or when the foe falls.
  const tight=f&&!big?curve((4.83-planGap(f,d))/2.79):0
  const arc=f?(big?1:.456+1.052*tight):0
  d.aspect+=bounded((arc-d.aspect)*.174,-.108,.129)
  if(f){
    const toward=bearing(d,f)
    const gap=planGap(f,d)
    const delta=wrapAngle(toward-d.azimuth)
    d.azimuth=wrapAngle(d.azimuth+bounded(delta*.16,-.116,.116))
    const v=f.y-d.y+(big?1.16:.02)
    d.slope+=.088*(bounded((big?.167:.283+.124*tight)-Math.atan2(v,gap+radius),-.27,.66)-d.slope)
  }
  if(fallen){d.slope+=.008*(1.17-d.slope);d.azimuth=wrapAngle(d.azimuth+.0036)}
  const dip=fallen?.78*curve(d.age/70):0
  const anchor=up(d,1.34-dip-.207*detail)
  const offsetX=.404*(1-detail)+d.aspect
  // Keep the far mooring and the diver in one shot, restoring the
  // player's original inclination as soon as the landing is complete.
  const casting=d.link>=0&&(d.action===CAST||d.action===FLY)
  d.open_air+=((casting?1:0)-d.open_air)*.153
  const incline=d.slope+.095*detail+(.061-d.slope)*d.open_air
  const rise=Math.sin(incline)*radius
  const depth=Math.sqrt(radius*radius-.82*d.aspect*(offsetX+.404))
  const ideal=offset(anchor,orbit,offsetX,rise,-Math.cos(incline)*depth)
  const gap=clip(g,anchor,ideal,.234)
  const cover=Math.max(.055,gap-.007)
  const blend=d.scope&&d.scope<cover?.094:1
  d.scope+=blend*(cover-d.scope)
  const eye=towards(anchor,ideal,d.scope)
  const floor=ground(map,eye.x,eye.z)
  if(eye.y<floor+.31)eye.y=floor+.31
  // At close quarters raise the lens over the near shoulder.
  eye.y+=.36*curve((.63-d.scope)/.4)
  const look=offset(anchor,orbit,offsetX*d.scope,-.6*Math.sin(incline),.6*Math.cos(incline))
  if(f){
    const a=up(f,big?2.98:1.04)
    const mid=towards(look,a,.32+.391*curve((d.aspect-.175)/1.167))
    mid.y=bounded(mid.y,d.y+1.07,d.y+(big?2.46:1.42))
    look.x=mid.x;look.y=mid.y;look.z=mid.z
  }
  if(d.shudder){
    const r=d.shudder*.0043
    eye.x+=r*Math.cos(1.796*d.clock);eye.y+=r*.83*Math.sin(d.clock*2.35)
  }
  compose(g,eye,look)
}
function projection(g:Deck){
  const {d}=g
  if(d.paused)return
  const f=g.enemy[0]
  const t=d.elapsed,k=d.film
  const shot=(subject:Place,yaw:number,side:number,y:number,distance:number,
     targetY:number,ahead:number,aperture=0)=>{
    const eye=offset(subject,yaw,side,y,distance)
    const aim=offset(subject,yaw,0,targetY,ahead)
    compose(g,eye,aim,aperture,up(subject,targetY))
  }
  if(!d.started){
    const a=.5+.5*Math.sin(d.clock*.005)
    compose(g,offset(d,0,1.42+.3*a,1.3,-4.76),offset(d,0,.36,2.29,6.12))
  }else if(k===1){
    if(t<168){
      const u=curve(t/176)
      compose(g,pt(-11.8+5.2*u,1.52+7.78*u,13-5.2*u),pt(0,6.17+1.24*u,1.8-3.6*u))
    }else if(t<332){
      const u=curve((t-168)/171)
      shot(d,0,1.34-u*.98,1.22+u*.17,1.33-u*.55,1.05+u*.13,.03,12.5)
      d.focus=Math.max(.31,d.focus-.15)
    }else{
      const u=curve((t-332)/212)
      compose(g,offset(d,0,2.66-2.26*u,1.21+.73*u,-1.89-1.91*u),
        offset(d,0,.42,1.15+.28*Math.sin(pi*u),.6+u*(1-u)*3))
    }
  }else if(k===2){
    if(d.chapter===3&&t<173){
      const a=curve(t/180)
      compose(g,pt(-4.691+.26*a,31.722-.64*a,-18.439-1.44*a),pt(-39,6,-3.893))
    }else{
      const a=curve((t-(d.chapter===3?173:0))/(d.chapter===3?94:158))
      shot(d,0,1.91-1.5*a,1.35+.59*a,-5.57+1.8*a,2.62-1.37*a,5.3-4.7*a)
    }
  }else if(k===3){
    if(t<126){
      const u=curve(t/126)
      compose(g,offset(d,d.yaw,1.15,1.06+.21*u,-1.7),up(f,.25+u*1.14))
    }else if(t<259){
      const u=curve((t-126)/133)
      const crown=.93*(1-u)*curve((t-126)/40)
      shot(f,f.yaw,1.92-u,1.52+u*1.81,4.24-u*1.95,2.13+1.97*u+crown,0,21)
    }else{
      const u=curve((t-259)/108)
      compose(g,offset(d,d.yaw,1.32-.8*u,1.06+.66*u,-2.74-2*u),up(f,3.98-1.29*u))
    }
  }else if(k===4||k===5||d.decision){
    const turn=bearing(f,d)
    if(k===4){
      if(t<134){
        const u=curve(t/134)
        shot(f,turn,-1.56+u*1.54,2.78+u*.37,2.22,3.12,.41,18)
      }else{
        const u=curve((t-134)/168)
        shot(f,turn,-6.7+u*4.2,1.07+u*4.86,6.62,2.71,0)
      }
    }else{
      const u=d.decision?1:curve(t/282)
      shot(f,turn,-4.8+1.79*u,2.2-.71*u,4.3,3.34-2.53*u,0,8)
    }
  }else if(k===6||k===7||d.win){
    const flood=d.choice===1
    if(t<102&&!d.win)shot(d,d.yaw,.92,1.42,-.8,1.17,.73,15)
    else{
      const u=d.win?1:curve((t-102)/(lengthOf[k]-102))
      shot(d,d.yaw,3.43+u*4.2,1.97+u*(flood?7.46:4.03),-5.31-u*6,
        .93+u*(flood?4.42:.18),1.08+u*5.87)
    }
  }else follow(g)
}
