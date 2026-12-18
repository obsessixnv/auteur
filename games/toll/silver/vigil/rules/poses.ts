// Rigid pieces share physical pivots. Solve knees and elbows from feet and hands.
function bend(root:P,tip:P,pole:P,r:number,h:number):P{
  const v=diff(tip,root),d=norm(v),n=unit(v)
  const corner=unit(cross(cross(v,pole),v))
  const t=(r*r+d*d-h*h)/Math.max(.0001,2*d)
  return sum(sum(root,scale(n,t)),scale(corner,Math.sqrt(Math.max(0,r*r-t*t))))
}
function pair(w:World,id:number,a:P,b:P,c:P){
  setPose(w,id,a,pointDown(diff(b,a)))
  setPose(w,id+2,b,pointDown(diff(c,b)))
}
function enemySweep(t:number){
  return .93+.75*ease(0,39,t)-3.36*ease(51,74,t)+2.64*ease(82,137,t)
}
function figure(w:World,s:S,big:boolean){
  const bind=!big&&s.stage===5?ease(0,12,s.age)-ease(54,85,s.age):0
  const origin=big?keeper(s):sum(player(s),V(0,0,-.309*bind)),id=big?200:100,k=big?1.61:1
  const heading=big?s.bdir:s.dir
  const step=big?s.bstep:s.step,walk=big?s.bwalk:s.walk
  const undone=big&&s.kind===7?s.ba:0
  const fall=undone?ease(0,16,undone)-ease(46,94,undone):0
  const charge=big&&s.kind===2?s.ba:undone?s.chargefall*(1-ease(0,23,undone)):0
  const sweep=big&&s.kind===1?s.ba:0
  const breath=Math.sin(w.tick*.06+(big?2:0)),gait=Math.sin(step)
  const stagger=big?Math.sin(s.blink*PI/16):Math.sin(s.impact*PI/23)
  const death=big?(s.stage>=3&&s.stage<=6?ease(10,65,s.age):0):(s.stage===7?ease(0,50,s.age):0)
  const fallen=big?(s.stage===4||s.stage===5||s.stage===6):false
  if(fallen){for(let i=0;i<16;i++)park(w,id+i);return}
  const dissolve=big&&s.stage===3?ease(72,113,s.age):0
  const dash=big?0:Math.sin(PI*s.dodge/33)
  const strike=big?0:s.stage===6?Math.min(s.age*.582,39):s.attack
  const pulldown=!big&&s.stage===5?ease(10,25,s.age)-ease(46,72,s.age):0
  const wind=charge?ease(0,52,charge)-ease(66,81,charge):0
  const slam=charge?ease(66,81,charge)-ease(105,151,charge):0
  const phase=big&&s.kind===4?(.63+.31*Math.sin(s.ba*.045))*ease(0,47,s.ba):0
  const impact=.069*stagger
  let swordAngle=1.19
  let elevation=big?.241:-.308
  let swing=0
  let reach=0
  if(strike){
    const t=strike,combo=s.stage===6?1:s.combo
    const a=1.84*ease(0,8,t)-3.53*ease(8,19,t)
    swordAngle=mix(1.19,a*combo,ease(0,6,t)*(1-ease(20,39,t)))
    swing=(.5*ease(0,9,t)-1.16*ease(9,18,t))*(1-ease(19,38,t))*combo
    elevation+=.94*ease(0,8,t)-.89*ease(9,19,t)-.05*ease(20,39,t)
    reach=ease(0,9,t)-ease(20,39,t)
  }else if(sweep){
    swordAngle=enemySweep(sweep)
    elevation+=.41*ease(0,34,sweep)-.991*ease(43,70,sweep)+.581*ease(81,131,sweep)
    swing=.63*ease(0,43,sweep)-1.32*ease(50,72,sweep)+.69*ease(77,131,sweep)
    reach=ease(0,52,sweep)-ease(85,139,sweep)
  }else if(charge){
    swordAngle=1.19*(1-wind-slam)
    elevation+=.97*wind-.66*slam
    reach=wind+slam
  }
  elevation-=.746*fall
  swordAngle-=.416*fall
  elevation+=phase*.68+(s.stage===6?.569*reach:0)
  const lean=.413*fall-.65*fall*ease(12,46,undone)-(big?.095:.031)-.112*walk-.73*dash+.26*stagger-1.09*death-.42*slam+.128*wind-.21*reach-.297*bind
  const yaw=heading+swing+.083*gait*walk
  const yawQ=facing(heading)
  const coatQ=facing(yaw,lean,.073*gait*walk+.087*stagger)
  const rear=dash*.051+slam*.17
  const height=.936-.229*fall+.006*breath-.047*walk*Math.abs(Math.cos(step))-.29*dash-.515*death-.103*slam-.101*reach-.102*stagger
  const hips=from(origin,heading,.033*gait*walk,height*k-4*dissolve,-rear*k)
  const body=(x:number,y:number,z:number)=>sum(hips,rotate(coatQ,V(x*k,y*k,z*k)))
  const feet=(x:number,y:number,z:number)=>from(origin,heading,x*k,y*k,z*k)
  setPose(w,id,hips,coatQ)
  setPose(w,id+1,body(0,.622,.005),facing(heading+swing*.32,lean*.41+.033*breath-.18*death))
  setPose(w,id+2,hips,facing(heading-swing*.27,lean*.15))
  if(!big){
    const breeze=.086*Math.sin(w.tick*.123)+.092*Math.cos(w.tick*.081)
    setPose(w,390,body(-.087,.483,.142),
             facing(yaw*.72+heading*.28+breeze,-.087-.684*walk-.48*dash+breeze,-.132-.09*gait*walk))
    setPose(w,391,body(-.201,-.03,.099),facing(heading,-.133-.21*gait*walk-.43*dash,breeze-.221))
  }
  let blade=V()
  for(let i=0;i<2;i++){
    const sign=i===0?-1:1
    const anchor=from(hips,heading,.104*k*sign,0,0)
    const stride=walk*.32*gait*sign
    const fd=(big?0:s.stride)
    const contact=clamp(Math.cos(step)*sign)
    const lift=.177*walk*contact*contact
    const shoe=up(feet(sign*.125+stride*Math.sin(fd)+.052*sign*dash,
                     .105+lift+.104*dash+(sign===1?.051:.008)*reach,
                     .044*sign+stride*Math.cos(fd)+.36*dash*sign+.212*sign*reach-.31*death),-4*dissolve)
    const knee=bend(anchor,shoe,rotate(yawQ,V(sign*.21,0,-1)),.43*k,.426*k)
    pair(w,id+3+i,anchor,knee,shoe)
    setPose(w,id+7+i,shoe,facing(heading+.088*sign,-lift-.14*dash-.58*death))
    const fold=walk*(.29+Math.sin(step-.8)*.16*sign)+dash*.57+.12*Math.sin(w.tick*.083+sign*.9)
    setPose(w,id+14+i,body(.127*sign,0,.115),facing(heading+.133*sign-swing*.27,-.18-fold-.2*death,
             sign*(.084+dash*.11+walk*.095)))
    const shoulder=body(sign*.242,.411,0)
    let grip:P
    if(i===1){
      let dx=.165+.075*walk
      let dy=-.437
      let fwd=.265-.243*walk*gait
      if(big){dy=-.371;dx=.214;fwd=.317-.153*walk*gait}
      if(reach>0||phase>0){
        const angle=swordAngle*.58
        dx=mix(dx,.48*Math.sin(angle)-.115,reach)
        dy=mix(dy,.098*Math.sin(swordAngle)+.071*wind-.095*slam,reach)+.42*phase
        fwd=mix(fwd,.509*Math.cos(angle)+.035,reach)
      }
      grip=from(shoulder,heading,k*dx,k*dy,k*fwd)
      blade=grip
    }else{
      let dx=-.066-.083*walk-.427*reach
      let dy=-.548+.142*walk-.014*dash+.34*reach+.48*phase+.69*pulldown
      let fwd=.134+walk*.329*gait+.195*dash-.192*reach+.323*pulldown
      if(charge){dx+=.3*reach;fwd+=.344*reach}
      grip=from(shoulder,heading,k*dx,k*dy,k*fwd)
    }
    if(i===0&&bind>0){
      const on=ease(0,12,s.age)-ease(48,66,s.age)
      const knot=sum(ropeGrip(s),V(-.059,.279,.013))
      grip=sum(scale(grip,1-on),scale(knot,on))
    }
    const limit=diff(grip,shoulder)
    if(norm(limit)>.631*k)grip=sum(shoulder,scale(unit(limit),.631*k))
    if(i===1)blade=grip
    const elbow=bend(shoulder,grip,rotate(yawQ,V(sign*.45,-.66,.86)),.324*k,.315*k)
    pair(w,id+9+i,shoulder,elbow,grip)
  }
  const plant=s.stage===5&&!big?ease(67,132,s.age):0
  if(plant){
    blade=V(mix(blade.x,.314,plant),mix(blade.y,1.337,plant),mix(blade.z,-5.703,plant))
    swordAngle=mix(swordAngle,.13,plant)
    elevation=mix(elevation,-1.58,plant)
  }
  let tilt=elevation+dash*.39+death*.136-.047*walk*gait
  let direction=heading+swordAngle
  if(!big&&s.singlecut&&s.stage===2&&strike){
    const knotVector=diff(knot(),blade)
    const influence=ease(9,13,strike)*(1-ease(13,17,strike))
    direction=arc(direction,Math.atan2(knotVector.x,-knotVector.z),influence)
    tilt=mix(tilt,Math.atan2(knotVector.y,hyp(knotVector.x,knotVector.z)),influence)
  }
  const bladeQ=facing(direction,tilt,.112)
  setPose(w,id+13,blade,bladeQ)
  if(big&&s.stage===2&&sweep>=53&&sweep<74&&!s.guarded){
    maceContact(w,s,blade,bladeQ)
  }
  setPose(w,big?375:374,sum(blade,rotate(bladeQ,V(0,.086,-k*(big?1.321:.675)))))

}
// Use the very same hand origin and quaternion that drew the keeper's mace.
// Compare each part of the weapon to the player's upright capsule. A rim
// travelling across the target is wider than one frame of angular travel.
function maceContact(w:World,s:S,grip:P,q:Quat){
  const axis=rotate(q,V(0,0,-1))
  const p=player(s)
  const d=diff(p,grip)
  const reach=(d.x*axis.x+d.z*axis.z)/Math.max(.00001,axis.x*axis.x+axis.z*axis.z)
  const cuts=(low:number,high:number,r:number)=>{
    const at=sum(grip,scale(axis,clamp(reach,low,high)))
    const close=up(p,clamp(at.y,.23,1.608))
    return norm(diff(close,at))<r
  }
  if(!(cuts(-.413,1.859,.524)||cuts(1.861,2.479,.836)))return
  if(behindStone(keeper(s),p,-.07))return
  s.guarded=1
  danger(w,s,s.bx,s.bz,1)
}
function animate(w:World,s:S){
  figure(w,s,false)
  figure(w,s,true)
  illumination(w,s)
  for(let i=0;i<3;i++)w.set("cloth"+i,.071*Math.sin(w.tick*.041+2*i)+.055*Math.cos(w.tick*.075+i)-.066)
  for(let i=0;i<9;i++){
    if(s.wt&&(s.lanes&(1<<i))){
      const p=wavePoint(s,i)
      setPose(w,300+i,up(p,.032*Math.sin(w.tick*.411+i*2.7)),facing(s.wa,-.13+.113*Math.cos(w.tick*.329+i*1.6)))
      if((w.tick+i*4)%18===0)w.effect("sparks",up(p,.124),V(0,.43,.01))
    }else park(w,300+i)
  }
  for(let i=0;i<2;i++){
    const p=seal(i),y=i<s.seals?-9*ease(0,50,s.seals===i+1?(58-s.broken)*1.51:58):0
    setPose(w,310+i,up(p,y),facing(0,0,w.tick*.021))
    setPose(w,312+i,V(0,y,p.z))
  }
  setPose(w,314,V(0,s.saved?0:-11,10))
  swingBell(w,s)
  prayer(w,s)
  placeBonds(w,s)
  trails(w,s)
  vows(w,s)
  heralds(w,s)
  aftermath(w,s)
}

// Shared anchor between the left wrist, brass handle and swinging cord.
function ropeGrip(s:S):P{
  const grip=ease(0,12,s.age)-ease(56,85,s.age)
  const pull=ease(11,25,s.age)-ease(49,82,s.age)
  return V(.17*s.tongue*(1-grip)-.109*grip-.13*pull,1.502-.124*grip-.467*pull,-6.8+.269*grip+.331*pull)
}

// Two coupled pendula. The lip can be struck from either direction.
// The angle limit also keeps the skirt clear of the masonry.
function swingBell(w:World,s:S){
  const ring=s.stage===5,cut=s.stage===6,t=s.age
  const forward=(s.stage===0&&s.pulse===27)||(s.stage===1&&t===2)||(s.stage===2&&s.kind===2&&s.ba===34)
  const blow=(s.stage===0&&s.pulse===89)||(s.stage===1&&t===48)||(s.stage===2&&s.kind===2&&s.ba===80)
  if(!s.freeze){
    if(forward)s.bvel-=.022
    if(blow){s.bvel+=.016;s.tvel=-.039}
    if(ring&&t===1)s.bvel+=.04
    if(ring&&t===24)s.tvel=-.128
    if(ring&&t>61&&t<288&&t%59===14)s.bvel+=Math.sign(s.bvel)*.014
    if(cut&&t===24)s.tvel=.031
    s.bvel=(-.00281*s.bell+s.bvel)*.989
    s.tvel=(-.0079*s.tongue+s.tvel)*.985
    s.bell=clamp(s.bell+s.bvel,-.938,.938)
    s.tongue=clamp(s.tongue+s.tvel,s.bell-.354,s.bell+.354)
    if(Math.abs(s.tongue-s.bell)>.353)s.tvel=s.bvel-(s.tvel-s.bvel)*.48
  }
  const q=qz(s.bell)
  const hinge=sum(V(0,11,-6.8),rotate(q,V(0,-.98,0)))
  setPose(w,315,V(0,11,-6.8),q)
  setPose(w,317,hinge,qz(s.tongue))
  const loose=cut&&t>=24
  s.connected=loose?0:1;s.frayed=loose?1:0
  const tug=ring?ease(1,24,t)*(1-ease(48,85,t)):0
  const high=s.stage===3?1-ease(26,121,t):s.stage===4||ring||cut?0:1
  const h=ring?ropeGrip(s):V(.17*s.tongue,1.502,-6.8)
  const f=loose?ease(24,56,t):0
  setPose(w,316,V(h.x+.34*f,h.y-f*1.433+high*2.479,h.z+f*.254),
     facing(0,-f*1.562,s.tongue*.18+.24*tug))
  if(loose){
    const whip=ease(24,41,t)-ease(44,118,t)*.73
    setPose(w,320,V(-1.16*whip+Math.sin(t*.1)*whip*.54,1.79+3.75*whip,-6.8-.51*whip))
  }else park(w,320)
}
