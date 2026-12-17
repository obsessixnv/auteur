// The score and the room have separate native loops. An instrument attack
// keeps its original position after the caster or camera has moved away.
function soundscape(g:Frame) {
  const {w,s,hero:h}=g;
  const old=w.value("bus");
  const mode=s.paused?1:s.finish?2:s.film===LAMENT?3:
    s.stage===5?(s.film===DAWN||s.awoken===2?4:s.awoken===1||s.film===REVEAL?5:6):
    s.stage+7;
  if(mode!==old){
    const songs=["vesper","requiem","cloister","cloister","requiem","requiem"];
    const song=s.stage===5?
      (s.film===DAWN||s.awoken===2||s.finish?"vesper":
      s.awoken===1||s.film===REVEAL?"judgment":"requiem"):songs[s.stage];
    w.music(song,s.paused?.09:s.finish?.42:s.film===LAMENT?.22:s.stage===5?.784:.593);
    w.ambience(s.stage===2?"sanctum":"gale",s.paused?.09:s.finish?.19:
      s.stage===5?.332:s.stage===3?.675:.439);
    w.set("bus",mode);
  }
  if(s.paused||s.finish)return;
  if(!s.film && !s.stage && h.hp>0 && Math.abs(h.x)<13) {
    // The pair of notes from the opening now answers from opposite
    // sides of the street, including on the way back from the gate.
    const z=w.value("z");
    for(let i=0;i<2;i++) {
      const near=i?92:101,far=i?77:86;
      const key=i?"east_heard":"west_heard";
      if(has(s.bits,1<<i) || s.clock-w.value(key)<480)continue;
      if((z>near && h.z<=near) || (z<far && h.z>=far)) {
        w.soundAt(i?"answer":"songbird",vec(i?12:-12,1,90),.915);
        w.set(key,s.clock);
      }
    }
  }
  // The cut jumps from the roof to the pilgrim, over a hundred metres
  // away. These cues belong to the shot and must follow its viewpoint.
  const t=s.elapsed;
  if(s.film===INTRO && s.stage===0 && s.started) {
    if(t===42)w.sound("toll");
    if(t===76)w.sound("flock");
    if(t===289)w.sound("chain");
    if(t===431)w.sound("begin");
    if(t===666)w.sound("inhale");
    if(t===709)w.sound("songbird");
    if(t===769)w.sound("flight");
    if(t===921)w.sound("answer");
    if(t===1266)w.sound("songbird");
  }
  if(s.film===DAWN) {
    if(t===43)w.sound("flight");
    if(t===112)w.sound("songbird");
    if(s.mercy && t===282)w.sound("flight");
    if(t===416)w.sound(s.mercy?"toll":"hush");
    if(s.mercy && t===498)w.sound("answer");
  }
  const oldStep=w.value("heel"),step=Math.floor(h.phase/Math.PI)%2;
  if(oldStep!==step) {
    w.set("heel",step);
    if(!s.film && h.mode===STOP && length2(h.vx,h.vz)>.95) {
      const n=(w.value("footfall")+1)%4;
      if(s.stage===3 && h.y< -1.942) {
        const boot=relative(h,h.yaw,step?.168:-.168,0,.193);
        boot.y=-1.91;
        w.soundAt(step?"ford1":"ford2",boot,.706);
        if(g.hits.length<7)w.effect("spray",boot,vec(-h.vx*.12,.634,-h.vz*.12));
      }else w.soundAt("step"+(1+n),h,.439);
      w.set("footfall",n);
    }
  }
  for(const cue of g.sounds) {
    w.soundAt(cue.name,cue.p,.81*cue.level);
  }
}
