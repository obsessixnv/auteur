/// <reference path="../../shared/party.ts" />
// A scoop must really land on each pan. The two tosses travel the same
// distance. Only one arc fits between each pair of candy bumpers.
rule("sundae", w => {
  const t = party(w, "SUNDAE RELAY", "TAP LEFT FOR LOW / RIGHT FOR HIGH ON LANDING",
    "SERVED WITH A CHERRY!", "A VERY EXPENSIVE PUDDLE");
  if (t < 0) return;
  const scoop = w.body(10);
  if (!scoop) throw new Error("Missing scoop");
  const i = w.value("tosses");
  const pan = w.body(20 + i);
  const p = owner(w,i);
  const ready = !!pan && scoop.touching.includes(pan.id);
  const low = i % 2 === 0;
  panel(w, "cue", i === 4 ? "AIM FOR THE CUP" :
    "P" + p + (ready ? "   TOSS " : "   GET READY   ") + (low ? "LOW" : "HIGH"), 226, 8, 290);
  panel(w, "heat", "HEAT " + Math.floor(100*w.value("heat") / w.value("burn")) + "%", 524, 8, 108);
  if (scoop.position.y < -3.1 || t >= w.value("deadline")
      || scoop.touching.some(id => id >= 30 && id < 34)) return w.report("lost", i);
  if (!ready || !pan) return;
  if (i === 4) return w.report("won", w.value("deadline") - t);
  const heat = w.value("heat") + 1;
  if (heat >= w.value("burn")) return w.report("lost", i);
  const left = action(w,p,"left",true), right = action(w,p,"right",true);
  let order = w.value("order");
  if (left !== right && !order) {
    order = left ? -1 : 1;
    w.set("order",order);
    operate(w,p,left,right);
  }
  if (!order || !reaches(w,p,order>0)) {
    // Syrup resists rolling once there is real contact. Keep the impact
    // and the small skid, but give the next cook time to react.
    const drag = w.value("syrup");
    scoop.push(-scoop.velocity.x*drag,0,-scoop.velocity.z*drag);
    scoop.spin(0,0,-scoop.angularVelocity.z*drag);
    w.set("heat", heat);
    return;
  }
  const next = w.body(pan.id + 1);
  if (!next) throw new Error("Missing next pan");
  w.set("order",0);
  operate(w,p,false,false);
  const flight = (order<0 ? w.value("short") : w.value("tall")) / 60;
  const vx = (next.position.x - scoop.position.x) / flight;
  const vy = w.value("g") * flight / 2;
  scoop.push(vx - scoop.velocity.x, vy - scoop.velocity.y, -scoop.velocity.z);
  scoop.spin(0,0,-vx - scoop.angularVelocity.z);
  w.set("tosses", i + 1);
  w.set("heat", 0);
});
