// Four streams, each with a separate waist and pair of arms.
rule("wave", w => {
  for(let p=1;p<=4;p++) {
    const seat = w.player(p);
    const left = seat.pressed("left");
    if (!left && !seat.pressed("right")) continue;
    const base = 1000*p;
    w.motor(base+40, left ? 0.16 : -0.16);
    for(let arm=0;arm<2;arm++) {
      const up = arm===0 ? left : !left;
      w.motor(base+53+10*arm, up ? -1.35 : 0);
      w.motor(base+54+10*arm, up ? -0.84 : 0);
    }
  }
});
