function lens(w:World,s:S){
  const cam=w.view(1)!
  let eye:P,look:P,angle=52
  const t=s.age
  s.focusdistance=7
  s.aperture=0
  if(s.stage===1&&t<252){
    if(t<124){
      const k=ease(0,132,t)
      eye=V(-2.2+k*3,6.097+k*1.53,5.56-k*1.71)
      look=V(0,8.781-.56*k,-6.8)
      angle=40-6*k
      s.focusdistance=12-k*1.7
      s.aperture=15
    }else{
      const k=ease(124,260,t)
      eye=V(2.4-3.68*k,1.08+1.23*k,1.74-.47*k)
      look=V(0,2.1+.36*k,-2.4)
      angle=42-8*k
      s.focusdistance=4.28-.69*k
      s.aperture=19
    }
  }else if(s.stage===5||s.stage===6){
    const dawn=s.stage===5
    if(t<96){
      const k=ease(0,108,t)
      eye=V(-1.718-.176*k,1.659-.317*k,-7.796+.81*k)
      look=V(-.013,1.31,-6.093)
      angle=38-4*k
      s.focusdistance=2.57-.39*k
      s.aperture=14
    }else if(t<238){
      const k=ease(96,250,t)
      if(dawn){
        eye=V(1.616-3.98*k,1.311-.51*k,-2.613+1.904*k)
        look=V(0,1.225+1.706*k,-5.84)
        angle=36+19*k
      }else{
        eye=V(-2.772+5.183*k,3.376+2.775*k,1.473-1.144*k)
        look=V(0,6.615+.451*k,-6.8)
        angle=45+5*k
      }
    }else{
      const k=ease(238,516,t)
      eye=V(-2.421+4.839*k,1.18+k*1.36,3.8+4.753*k)
      look=V(0,4.38+1.5*k,-6.8)
      angle=57-12*k
    }
  }else{
    const view=follow(s)
    eye=view.eye;look=view.look;angle=view.angle
  }
  if(s.shake>.004)eye=sum(eye,V(.046*Math.sin(w.tick*2.39)*s.shake,.052*Math.cos(w.tick*2.61)*s.shake,0))
  cam.look(eye,look,angle)
  heavens(w,s,eye)
}


function heavens(w:World,s:S,eye:P){
  if((s.stage===5||s.stage===6)&&s.age>=126){
    setPose(w,s.stage===5?600:601,eye)
    if(s.stage===6)setPose(w,602,V(-23,11,-37))
    s.skyglow=0
    park(w,351)
    return
  }
  const sun=-.554, altitude=.254-.146*s.sunset
  const days=s.stage===5?ease(91,204,s.age):0
  const night=s.stage===6?ease(77,213,s.age):0
  const phase=clamp(s.sunset+night-days)
  const q=facing(sun,altitude+.351*days)
  s.skyglow=(1-.48*phase)*(1-night)
  const at=(x:number,y:number,d:number)=>sum(eye,rotate(q,V(x,y,-d)))
  setPose(w,350,at(0,0,66),q)
  setPose(w,351,at(2.73-2.73*phase+15*days,.715*(1-phase)+4*days,65),q)
  setPose(w,352,at(0,0,65.8),mul(q,qz(w.tick*.00041)))
}

// A camera arm with a shoulder that can change sides at a column.
// Test the actual projected horizontal reach against every shaft, the current
// gate and the moving keeper. The nearest point limits the arm immediately.
// Ease back out more slowly as the near face clears.
function cameraRoom(s:S,angle:number,offset:number,reach:number,pitch:number):number{
  const v=sum(side(angle,offset),front(angle,-reach*Math.cos(pitch)))
  let q=1
  const bound=(start:number,v:number,lo:number,hi:number)=>{
    if(v<-.00001)q=Math.min(q,(lo-start)/v)
    if(v>.00001)q=Math.min(q,(hi-start)/v)
  }
  if(s.stage===0||s.stage===7&&!s.saved){
    bound(s.x,v.x,-5.343,5.343)
    bound(s.z,v.z,s.seals===0?39.29:s.seals===1?22.29:7.43,50.43)
  }else{
    bound(s.x,v.x,-9.37,9.37)
    bound(s.z,v.z,-9.68,9.54)
  }
  const d=v.x*v.x+v.z*v.z
  const avoid=(px:number,pz:number,r:number)=>{
    const x=s.x-px,z=s.z-pz
    const b=x*v.x+z*v.z
    if(b>=0)return
    const disc=b*b-d*(x*x+z*z-r*r)
    if(disc>0)q=Math.min(q,(-b-Math.sqrt(disc))/d)
  }
  for(const col of pillars)avoid(col[0],col[1],col[2]+.272)
  if(s.stage===2||s.stage===7&&s.saved)avoid(s.bx,s.bz,1.34)
  if(s.links&1)avoid(-6.735,.381,.871)
  if(s.links&2)avoid(6.735,.381,.871)
  return reach*clamp(q,.021,1)
}
function follow(s:S):{eye:P,look:P,angle:number}{
  const duel=s.stage===2||s.stage===3||s.stage===7||s.stage===1
  const a=s.yaw
  const p=seal(s.seals)
  const closeSeal=s.stage===0&&s.seals<2?ease(5.18,1.221,hyp(p.x-s.x,p.z-s.z)):0
  const ropeClose=s.stage===4?ease(5.016,1.381,hyp(s.x,s.z+6.8)):0
  const shoulder=s.stage===0&&s.seals===1?1-2*ease(58,7,s.broken):1
  // At the left pier, put the player on the right so their hood never
  // covers the knot. Keep the fallen bell in view as it hits the paving.
  const leftBell=s.stage===2?ease(3.21,2.533,nearBell(s))*ease(-.315,-1.23,s.x)*(1-ease(35,91,s.votive)):0
  const viewSide=duel?mix(s.kind===4?1.36:1.87,-1.651,leftBell):(.86+.896*closeSeal+1.66*ropeClose)*shoulder
  let range=duel?3.69:3.37
  if(s.stage===7)range=3.12
  if(s.stage===3)range=3.65
  if(s.stage===1)range=4.06
  let pitch=clamp(s.pitch,-.75,.95)
  // Look down a little to show the seal over a shoulder on the final step.
  pitch-=.158*closeSeal*clamp(1-2.27*Math.abs(pitch))
  pitch-=.179*leftBell*clamp(1-1.42*Math.abs(pitch+.17))
  let best=-100,which=viewSide
  for(const option of [viewSide,.55*shoulder,0,-.726*shoulder,-viewSide]){
    const distance=cameraRoom(s,a,option,range,pitch)
    const score=distance-.334*Math.abs(option-viewSide)-.268*Math.abs(option-s.camb)
    if(score>best){best=score;which=option}
  }
  s.camb+=clamp((which-s.camb)*.171,-.161,.161)
  s.camd=Math.min(s.camd+.072,cameraRoom(s,a,s.camb,range,pitch))
  const tight=1-ease(.15,2.973,s.camd)
  const height=duel?1.724:1.429
  const pressed=duel?ease(.481,.068,s.camd):0
  const central=duel?-.583-.202*pressed:-.668
  const gaze=mix(pitch,central,tight*tight*.581+tight*.419)
  const angle=(duel?57:53)+(duel?28:24)*tight+9*pressed
  const offset=s.camb*s.camd/range
  const hero=player(s)
  const h=mix(Math.max(.45,height-Math.sin(pitch)*s.camd),duel?2.667:2.475,tight)
  const eye=from(hero,a,offset,h,-s.camd*Math.cos(pitch))
  const axis=duel?s.camb*.137:s.camb*(.1*closeSeal+.167*ropeClose)
  let look=from(eye,a-axis,0,4*Math.sin(gaze),4*Math.cos(gaze))
  if(s.stage===7)look=up(look,-.69*ease(0,65,s.age))
  return {eye,look,angle}
}
