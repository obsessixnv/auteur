// Inputs are heard on the same tick as their contacts. The music loop survives
// ducking when the player opens the pause card.
function cue(w:World,n:string,p?:P,gain=1){
  if(p)w.soundAt(n,p,gain)
  else w.sound(n)
}
function soundtrack(w:World,s:S){
  const ending=s.stage===5||s.stage===6
  const scene=s.stage===0||s.stage===1?1:s.stage===2?(s.enraged||s.lightleft<=0)?3:2:0
  let level=scene===1?.79:scene===2?.86:.89
  if(s.stage===1)level*=1-ease(0,64,s.age)
  if(s.stage===2)level*=.56+.44*ease(0,93,s.age)
  if(s.stage===7)level=0
  const wind=s.pause?.29:ending?.41:.764
  if(s.pause)level*=.233
  level=Math.round(clamp(level)*25)/25
  if(scene!==s.song||level!==s.mix){
    w.music(scene===1?"prelude":scene===2?"march":scene===3?"threnody":null,level)
    s.song=scene;s.mix=level
  }
  if(wind!==s.wind){w.ambience("wind",wind);s.wind=wind}
}
