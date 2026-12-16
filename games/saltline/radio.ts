// A grain lasts nine ticks. Start its successor at six, selecting the
// phase that continues the current firing order through the crossfade.
function powertrain(w:World, car:Body, speed:number, grip:number, drive:boolean) {
  const prior=w.value("audio_gear")
  let gear=prior || 1
  if(gear===1 && speed>6.4) gear=2
  if(gear===2 && speed<4.8) gear=1
  if(gear===2 && speed>12.2) gear=3
  if(gear===3 && speed<10.4) gear=2
  if(prior && prior<gear && drive) w.soundAt("shift",car.position,.84)
  w.set("audio_gear",gear)

  const ratio=gear===1 ? 204 : gear===2 ? 122 : 78
  const load=drive ? 710+(4-grip)*128 : 190
  const demand=Math.max(724,Math.min(2500,load+speed*ratio+(drive && gear===1 ? 358 : 0)))
  const old=w.value("audio_rpm") || 724
  const rpm=old+(demand-old)*(demand>old ? .14 : .088)
  w.set("audio_rpm",rpm)
  if(w.tick%6) return
  const order=Math.round(rpm/100), phase=w.value("audio_phase")
  const gain=(drive ? .83 : .47)+.14*ramp(rpm,700,2450)
  w.soundAt("diesel"+order+"_"+phase,along(car.position,car.velocity,.075),gain)
  w.set("audio_phase",(phase+order)%2)
}

function roadNoise(w:World, car:Body, speed:number, grip:number) {
  const p=w.player(1), at=car.position, prev=w.value("audio_contact")
  const cooldown=w.value("audio_shock")
  w.set("audio_contact",grip)
  if(cooldown) w.set("audio_shock",cooldown-1)
  // The leading and trailing axles can land on different ticks.
  if(!cooldown && grip>prev && car.velocity.y<-.52) {
    if(prev===0) w.sound("landing")
    else w.soundAt("suspension",at,1)
    w.set("audio_shock",10)
  } else if(speed>.8 && p.pressed("brake") && !cooldown) {
    w.soundAt("brake",at,.62+.38*ramp(speed,2,9))
    w.set("audio_shock",9)
  } else if(!cooldown && !w.value("audio_touch") && car.touching.length && speed>1.2) {
    w.soundAt("suspension",at,.46+.54*ramp(speed,1,11))
    w.set("audio_shock",25)
  }
  if(speed>.48 && grip && w.tick%12===0) {
    const skid=p.held("brake") ? .41 : Math.abs(w.value("angle"))*.51
    const wheel=Math.min(1,.54*speed/15+skid+.21)*Math.sqrt(grip/4)
    w.soundAt("tyres"+((w.tick/12)%3),along(at,car.velocity,.19),wheel)
  }
}

function fairlead(w:World, car:Body, van:Body) {
  const length=w.value("length"), last=w.value("audio_length")
  const load=w.value("tension"), prev=w.value("audio_drum")
  const delta=last ? length-last : 0
  const turn=delta>.0001 ? 1 : delta<-.0001 ? -1 : 0
  const count=turn*prev>0 ? prev+turn : turn
  w.set("audio_drum",count)
  w.set("audio_length",length)
  if(!last) w.sound("hook")

  // Read actual spool travel. Both players can run the winch, and the
  // pawl drops when the drum reaches its stop even with the key held.
  if(turn && w.tick>=w.value("audio_next")) {
    const point=eyelet(car).point
    if(turn>0) w.soundAt("pay",point,.89)
    else if(-delta*60>1.7) w.soundAt("reel",point,.78)
    else if(-delta*60<1.46) w.soundAt("haul",point,.95)
    else w.soundAt("winch",point,.85)
    w.set("audio_next",w.tick+12)
  }
  if(!turn && Math.abs(prev)>=9) w.sound("pawl")

  const quiet=w.value("audio_strain")
  if(quiet) w.set("audio_strain",quiet-1)
  else if(load>9400 || w.value("strain")) {
    w.sound("strain")
    w.set("audio_strain",52)
  } else if(load>4000 && turn<0 && Math.floor(length/3.6)!==Math.floor(last/3.6)) {
    w.soundAt("strain",mix(eyelet(car).point,eyelet(van).point,.63),.65)
  }
}

rule("audio",w=>{
  const car=w.body(2)!, p=w.player(1)
  const speed=Math.abs(w.value("speed")), grip=w.value("contact")
  const end=w.value("end"), elapsed=w.value("elapsed"), age=w.value("audio_end")
  const music=w.value("audio_music")
  const touching=Number(car.touching.length>0)
  w.set("audio_touch",touching)
  // A rollover can happen well before the hull reaches the water.
  if(!w.value("audio_water") && w.value("truck_wet")>.045) {
    w.sound("splash")
    w.set("audio_water",1)
  }
  if(end) {
    if(end===2 && touching && !w.value("audio_touch") && !w.value("audio_impact")) {
      w.soundAt("suspension",car.position,.91)
      w.set("audio_impact",1)
    }
    if(!age) {
      if(end===3) w.sound("snap")
      if(end===1) w.sound("safe")
      else w.sound("lost")
    }
    if(age<24) {
      w.ambience("shore",.35+.22*(1-age/24))
      w.music("crossing",music*(1-age/24))
      w.set("audio_end",age+1)
    } else if(age===24) {
      w.music(null)
      w.set("audio_end",age+1)
    }
    return
  }

  // Yield space to an impending landing or overstressed cable, then
  // bring the strings forward as both vehicles settle on dry land.
  const target=!elapsed ? .5 : grip<3 || w.value("tension")>9400 ? .37 :
               w.value("rescued") ? .72 : w.value("hooked") ? .56 : .62
  if(!w.tick) w.ambience("shore",.57)
  if(music!==target) {
    const level=music ? music+bound(target-music,.017) : target
    w.music("crossing",level)
    w.set("audio_music",level)
  }
  const drive=(elapsed>0 || p.held("gas")) && !p.held("brake") && p.held("gas")!==p.held("back")
  powertrain(w,car,speed,grip,drive)
  if(!elapsed) return
  roadNoise(w,car,speed,grip)
  if(w.value("hooked")) fairlead(w,car,w.body(3)!)
})
