/// <reference path="../../shared/party.ts" />
// A scoop must really land on each pan. The two tosses travel the same
// distance. Only one arc fits between each pair of candy bumpers.
rule("sundae", w => {
  const level = w.value("level");
  const legs = 1 << (level-1);
  const t = party(w, "SUNDAE RELAY", "TAP LEFT FOR LOW / RIGHT FOR HIGH ON LANDING",
    "SERVED WITH A CHERRY!", "A VERY EXPENSIVE PUDDLE",
    ["ONE WAY", "THERE AND BACK", "DOUBLE RETURN / ROTATE SEATS"][level-1]);
  if (t < 0) return;
  const scoop = w.body(10);
  if (!scoop) throw new Error("Missing scoop");
  const i = w.value("tosses");
  const done = i === 4*legs;
  const leg = Math.floor(i/4);
  const back = leg % 2 !== 0;
  const station = back ? 4-i%4 : i%4;
  const pan = w.body(20 + station);
  const p = owner(w, (back ? station-1 : station) + (level === 3 ? leg : 0));
  const burn = [w.value("burn"), 83, 62][level-1];
  const deadline = legs * (w.value("deadline") - 90*(level-1));
  const ready = !!pan && scoop.touching.includes(pan.id);
  const low = (back ? station-1 : station) % 2 === 0;
  const travel = (leg+1) + "/" + legs + (back ? " < " : " > ");
  // At the last throw, leg already points to the *next* route.
  panel(w, "cue", done ? (legs % 2 === 0 ? "HOME!" : "AIM FOR THE CUP") :
    travel + "P" + p + (ready ? " TOSS " : " READY ") + (low ? "LOW" : "HIGH"), 226, 8, 290);
  panel(w, "heat", "HEAT " + Math.floor(100*w.value("heat") / burn) + "%", 524, 8, 108);
  if (scoop.position.y < -3.1 || t >= deadline
      || scoop.touching.some(id => id >= 30 && id < 34)) return finish(w,false,i);
  if (!ready || !pan) return;
  if (done) return finish(w,true,deadline - t);
  const heat = w.value("heat") + 1;
  if (heat === 1) w.sound(low ? "left" : "right");
  if (heat >= burn) return finish(w,false,i);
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
  const next = w.body(pan.id + (back ? -1 : 1));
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
