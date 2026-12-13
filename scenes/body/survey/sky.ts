/// <reference path="../balance/brace.ts" />
// Same physical trial as the standing test. Orbit the figure, look up
// towards the light, then return to the original view before the push.
rule("daylight", w => {
  const view = w.view(90)!;
  const phase = Math.min(1, w.tick/570);
  const orbit = Math.atan2(-1.65, 3.65) - 2*Math.PI*phase;
  const rim = Math.sin(Math.PI * phase)**2;
  const pan = Math.max(0, 1-Math.abs(phase-0.279)/0.146);
  const sweep = pan*pan*(3-2*pan);
  const distance = Math.hypot(1.65,3.65) + rim*0.8;
  const y = 1.54 - 1.31*rim;
  const lift = Math.atan2(0.89-y, distance);
  const sky = Math.atan2(1, Math.hypot(0.5,0.35));
  view.look({x:distance*Math.sin(orbit), y, z:distance*Math.cos(orbit)},
    {x:0, y:y+distance*Math.tan(lift+sweep*(sky-lift)), z:0});
});
