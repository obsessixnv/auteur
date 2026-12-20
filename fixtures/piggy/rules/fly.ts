/// <reference path="../../shared/party.ts" />
// Each crew member supplies one share of the opposing trim torque.
// Inertia, gravity and the cargo contacts decide how the plane responds.
rule("piggy", w => {
  const level = w.value("level");
  const t = party(w, "PIGGY AIRLINES", "HOLD THE SHOWN SIDE TO KEEP THE CRATES LEVEL",
    "PIGS CAN FLY!", "LUGGAGE CLAIM IS THAT WAY",
    ["FOUR STEADY GUSTS", "EIGHT SHIFTING GUSTS", "STORM / SIXTEEN GUSTS"][level-1]);
  if (t < 0) return;
  const wing = w.body(10);
  if (!wing) throw new Error("Missing wing");
  // A negative duration means trim left. A repeated direction
  // is a second blast from the same side, with a lull in between.
  const beat = w.value("period");
  const route = level === 1 ? [-beat,beat,-beat,beat] : level === 2 ?
    [151,-174,133,-139,156,-132,148,-126] :
    [-130,116,132,-111,150,-114,-148,135,-110,142,-108,134,115,-127,113,-124];
  let elapsed = t, phase = 0;
  while (phase < route.length && elapsed >= Math.abs(route[phase])) {
    elapsed -= Math.abs(route[phase]);
    phase++;
  }
  const gust = route[phase] || -1;
  const side = Math.sign(gust);
  const change = Math.abs(gust) - elapsed;
  // Signal before the gust arrives. Give the crew time to reverse
  // their stance, then build pressure faster. Each blast still has
  // the same peak and integrated load (duration minus 42 ticks).
  const wind = Math.max(0, Math.min(1, (elapsed-26)/16, change/16));
  if (!elapsed && phase < route.length) w.sound(side < 0 ? "left" : "right");
  const n = w.value("crew");
  let lean = 0;
  for (let p = 1; p <= n; p++) {
    const left = action(w,p,"left"), right = action(w,p,"right");
    operate(w,p,left,right);
    const weight = leans(w,p);
    if ((left && weight<0) || (right && weight>0)) lean += weight;
  }
  const tilt = 2 * Math.atan2(wing.rotation.z, wing.rotation.w);
  const damage = Math.min(100, Math.max(0, w.value("damage")
    + Math.max(0, Math.abs(tilt) - 0.115) * 7 - 0.015));
  const command = wind * (side - lean/n) * w.value("wind");
  w.motor(15, Math.max(-1.3, Math.min(1.3, command)));
  w.set("damage",damage);
  w.set("roll",Math.round(tilt*180/Math.PI));
  w.set("wave",phase);
  const next = route[phase+1];
  const warning = next === undefined ? "LAND" : next < 0 ? "<" : ">";
  panel(w,"trim",(side < 0 ? "< LEFT" : "RIGHT >") + " " +
    (Math.ceil(change/6)/10) + "S  NEXT " + warning,226,8,298);
  panel(w,"risk","RISK" + Math.ceil(damage) + "%",528,8,104);
  let under = wing;
  let stacked = true;
  for (const id of [11,12,13]) {
    const box = w.body(id);
    if (!box || box.position.y < -1.65 || Math.abs(box.position.x) > 5.4)
      return finish(w,false,phase);
    stacked = stacked && box.touching.includes(under.id) && box.position.y > under.position.y;
    under = box;
  }
  if (damage >= 100) return finish(w,false,phase);
  if (phase >= (level === 1 ? w.value("waves") : route.length)) {
    w.motor(15,0);
    finish(w,stacked && Math.abs(tilt) < 0.11, Math.floor(100 - damage));
  }
});
