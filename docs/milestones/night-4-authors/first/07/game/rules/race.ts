// Horizontal progress is measured in strides. The two rows run in parallel.
function runCat(w: World, id: number, x: number, hop: number, leg: number) {
  const cat = w.body(id);
  const roof = w.body(id === 100 ? 400 : 300);
  if (!cat || !roof || roof.shape.kind !== "box") return;
  const foot = roof.position.y + roof.shape.size.y / 2 + hop;
  const y = foot + w.value("body_height");
  for (let k = 0; k < 16; k++) {
    const piece = w.body(id + k);
    if (!piece) continue;
    const pos = piece.position;
    if (k >= 12) {
      // Stretch both legs on takeoff and tuck the paws at the apex.
      const rear = k === 12 || k === 14;
      const paw = k >= 14;
      const offset = w.value(rear ? "rear_leg" : "front_leg") + (rear ? -leg : leg);
      const h = piece.shape.kind === "box" ? piece.shape.size.y / 2 : 0;
      piece.place(x + offset + (paw ? w.value("toe") : 0), foot + h, pos.z);
    } else {
      piece.place(x + (pos.x - cat.position.x), y + (pos.y - cat.position.y), pos.z);
    }
  }
}

rule("race", w => {
  const p = w.player(1);
  let stamina = w.value("stamina");
  let turn = w.value("turn");
  let you = w.value("you");
  let rival = w.value("rival");
  const goal = w.value("goal");
  const origin = w.value("origin");
  const step = w.value("step");
  const duration = w.value("duration");
  let left = w.value("remaining");
  let start = w.value("from_you");
  let other = w.value("from_rival");
  let leap = w.value("leap");

  let recover = false;
  let sprint = false;
  if (w.outcome) {
    const message = w.outcome.result === "won" ? "WON!  THE LAST CHIMNEY IS YOURS" :
      you === goal ? "TIED!  RIVAL WINS THE TIE" : "LOST!  RIVAL TOOK THE CHIMNEY";
    w.button("result", message, {x: 24, y: 325, width: 592, height: 26});
  } else {
    const rest = w.button("rest", "A RECOVER  +1 ENERGY", {x: 24, y: 325, width: 292, height: 26});
    const dash = w.button("dash", stamina > 0 ? "D SPRINT   -1 ENERGY" : "EMPTY!  RECOVER FIRST", {x: 324, y: 325, width: 292, height: 26});
    recover = rest || p.pressed("recover");
    sprint = dash || p.pressed("sprint");
  }
  const go = sprint && stamina > 0;
  if (!w.outcome && (go || recover)) {
    const youNow = w.body(100);
    const rivalNow = w.body(200);
    if (!youNow || !rivalNow) return;
    start = youNow.position.x;
    other = rivalNow.position.x;
    left = duration;
    leap = go ? w.value("high_jump") : w.value("low_jump");
    w.set("from_you", start);
    w.set("from_rival", other);
    w.set("leap", leap);
    stamina = go ? stamina - 1 : Math.min(w.value("capacity"), stamina + 1);
    you = Math.min(goal, you + (go ? w.value("wind") : 1));
    rival = Math.min(goal, rival + w.value("rival_pace"));
    w.set("stamina", stamina);
    w.set("you", you);
    w.set("rival", rival);
    if (rival >= goal) w.report("lost", you);
    else if (you >= goal) w.report("won", you);
    else {
      turn++;
      w.set("turn", turn);
      w.set("wind", w.value("stride" + turn));
      w.set("next", w.value("stride" + (turn + 1)));
    }
  }

  if (left > 0) {
    left--;
    const t = 1 - left / duration;
    const arc = 4 * t * (1 - t);
    const extension = arc * w.value("stretch");
    const meX = start + (origin + step * you - start) * t;
    const rivalX = other + (origin + step * rival - other) * t;
    runCat(w, 100, meX, leap * arc + (you === goal ? w.value("perch") * t : 0), extension);
    runCat(w, 200, rivalX, w.value("rival_jump") * arc + (rival === goal ? w.value("perch") * t : 0), extension);
    w.set("remaining", left);
  }
});
