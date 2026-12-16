// A clear lift arms one footfall. A planted boot can gain and lose a
// contact as the ankle rocks forward without making another sound.
function stationBoot(w:World, id:number) {
  const boot=w.body(id)!
  const key="nr_air"+id, air=w.value(key)
  if(!w.touching(id,1)) {
    if(boot.position.y>.063 || air)
      w.set(key,Math.max(air,.01,-boot.velocity.y))
  } else if(air) {
    w.set(key,0)
    if(!w.value("walk_stable")) return
    const step=w.value("nr_step")
    const load=Math.min(1,.34+air*1.35+.32*w.value("walk_speed"))
    if(w.value("working") && w.value("walk_speed")<.2)
      w.soundAt("nr_shift"+(step%3),boot.position,load)
    else
      w.soundAt("nr_boot"+step,boot.position,load)
    const stride=1+Math.floor(w.tick/113)%2+3*(id===22 ? 1 : 0)
    w.set("nr_step",(step+stride)%6)
  }
}

function stationPump(w:World) {
  const at={x:0,y:.88,z:-3.66}
  const y=w.value("bar_y"), phase=w.value("nr_lever")
  const strokes=w.value("strokes"), pressure=w.value("pressure")
  const prior=w.value("nr_ratchet")
  if(strokes>prior) {
    w.soundAt("nr_valve",at,.71)
    w.set("nr_ratchet",strokes)
  }
  // Arm at the upper stop, then track actual travel in each direction.
  // A short stroke vents softly but cannot make the check valve seat.
  if(y<.94) return
  if(phase===1 && y<1.188 && w.value("working") && !w.value("powered")) {
    w.soundAt("nr_push"+strokes,at,.79+.17*pressure)
    w.set("nr_lever",2)
  } else if(phase===2 && y<1.09) {
    w.set("nr_lever",3)
  } else if((phase===3 && y>1.122) || (phase===2 && y>1.205)) {
    w.soundAt("nr_pull"+Math.max(0,strokes-1),at,phase===3 ? .83 : .46)
    w.set("nr_lever",y>1.205 ? 1 : 0)
  } else if(!phase && y>1.205) {
    w.set("nr_lever",1)
  }
}

function stationAudio(w:World) {
  const powered=w.value("powered"), board=w.value("boarding"), cab=w.value("nr_cab")
  const coast=Math.min(1,Math.hypot(w.value("walk_x"),w.value("walk_z")-2)/23)
  const target=board ? .19*Math.min(1,(174-cab)/42) :
               .65+.21*coast-(w.value("working") ? .11 : 0)
  const sea=w.value("nr_sea")
  if(cab===174) w.ambience(null)
  else if(cab<174 && Math.abs(target-sea)>.003) {
    const level=sea+Math.min(.024,Math.max(-.012,target-sea))
    w.ambience("nr_weather",level)
    w.set("nr_sea",level)
  }
  if(board) {
    if(!cab) w.sound("nr_ignition")
    if(cab<=174) w.set("nr_cab",cab+1)
    return
  }

  stationBoot(w,22)
  stationBoot(w,32)
  stationPump(w)
  if(powered) {
    const start=w.value("nr_generator"), motor={x:0,y:.54,z:-4}
    if(!start) {
      w.set("nr_generator",w.tick+1)
      return
    }
    const age=w.tick+1-start
    if(age===7) w.soundAt("nr_charge",motor,.85)
    if(age===53) w.sound("nr_pager")
    // Half a second of overlap. Each new grain continues at the source.
    if(age%120===55) w.soundAt("nr_run",motor,.79)
  }
}
