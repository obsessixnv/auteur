// Release the clock after the handles engage. The motor pushes back on
// the case. Trigger sound from actual swing, even if the motor stalls.
rule("clock",w=>{
  const stage=w.value("stage");
  if(stage!==1 && stage!==2)return;
  if(stage===2 && !w.value("lift_at"))return;
  // During lowering the hinge holds its last target and the ticking stops.
  if(stage===2 && w.value("lower_at"))return;
  const elapsed=stage===1?w.tick:w.tick-w.value("lift_at");
  w.motor(8201,.39*Math.sin(elapsed*.07));
  const dial=w.body(8200)!,load=w.body(4)!;
  const x=rotate(inv(load.rotation),minus(dial.position,load.position)).x;
  const side=Math.sign(x);
  if(Math.abs(x)>.04 && side!==w.value("clock_side")){
    w.set("clock_side",side);
    w.set("beats",w.value("beats")+1);
    w.soundAt(side>0?"tock":"tick",dial.position,.095);
  }
});
