// A top-down helm. Positive bow angles point toward the top of the chart.
// Obstacles are fixed in the chart, while the hull can rotate freely.
function overlaps(x: number, z: number, c: number, s: number, a: number, b: number, obstacle: Body) {
  const dx = obstacle.position.x - x;
  const dz = obstacle.position.z - z;
  const along = Math.abs(dx * c - dz * s);
  const across = Math.abs(dx * s + dz * c);
  if (obstacle.shape.kind === "ball") {
    return Math.hypot(Math.max(0, along - a), Math.max(0, across - b)) <= obstacle.shape.radius;
  }
  if (obstacle.shape.kind !== "box") return false;
  const u = obstacle.shape.size.x / 2;
  const v = obstacle.shape.size.z / 2;
  const cos = Math.abs(c);
  const sin = Math.abs(s);
  // Test all four separating axes of the two rectangles.
  return Math.abs(dx) <= u + cos * a + sin * b && Math.abs(dz) <= v + cos * b + sin * a
      && along <= a + cos * u + sin * v && across <= b + cos * v + sin * u;
}

function positionTug(w: World, hull: Body, x: number, z: number, angle: number, delta: number) {
  const c = Math.cos(delta);
  const s = Math.sin(delta);
  for (let id = 200; id <= 213; id++) {
    const part = w.body(id);
    if (!part) continue;
    const dx = part.position.x - hull.position.x;
    const dz = part.position.z - hull.position.z;
    part.place(x + c * dx + s * dz, part.position.y, z - s * dx + c * dz);
    part.turn(0, Math.sin(angle / 2), 0, Math.cos(angle / 2));
  }
}

const obstacles = [3, 4, 5, 6, 40, 81, 82, 83, 151, 154, 157, 160];

rule("dock", w => {
  if (w.outcome) return;
  const hull = w.body(200);
  const berth = w.body(80);
  if (!hull || !berth || hull.shape.kind !== "box" || berth.shape.kind !== "box") return;
  const helm = w.player(1);
  const engine = w.player(2);
  const turn = Number(helm.held("port")) - Number(helm.held("starboard"));
  const ahead = engine.held("ahead") || helm.held("local_ahead");
  const brake = engine.held("brake") || helm.held("local_brake");
  const reverse = engine.held("reverse") || helm.held("local_reverse");
  if (!turn && !ahead && !brake && !reverse && !w.value("elapsed")) return;

  const elapsed = w.value("elapsed") + 1;
  const remaining = w.value("limit") * 60 - elapsed;
  w.set("elapsed", elapsed);
  w.set("left", Math.ceil(remaining / 60));

  const delta = turn * w.value("turn_rate") / 60;
  const bow = (w.value("bow") + delta + 540) % 360 - 180;
  const angle = bow * Math.PI / 180;
  const c = Math.cos(angle);
  const s = Math.sin(angle);
  let speed = w.value("speed");
  if (brake || ahead === reverse) {
    const decel = brake || ahead ? w.value("braking") : w.value("drag");
    speed = Math.sign(speed) * Math.max(0, Math.abs(speed) - decel / 60);
  } else {
    speed += (ahead ? 1 : -1) * w.value("acceleration") / 60;
    speed = Math.max(-w.value("astern_speed"), Math.min(speed, w.value("full_speed")));
  }

  const x = hull.position.x + speed * c / 60;
  const z = hull.position.z - speed * s / 60;
  const a = hull.shape.size.x / 2;
  const b = hull.shape.size.z / 2;
  const knots = Math.ceil(Math.abs(speed) * w.value("units_to_knots") - 0.000001);
  w.set("speed", speed);
  w.set("knots", speed < 0 ? -knots : knots);
  w.set("bow", bow);
  positionTug(w, hull, x, z, angle, delta * Math.PI / 180);

  for (const id of obstacles) {
    const wall = w.body(id);
    if (wall && overlaps(x, z, c, s, a, b, wall)) {
      w.set("hit", 1);
      return w.report("lost");
    }
  }
  if (remaining <= 0) {
    w.set("timeout", 1);
    return w.report("lost");
  }

  // The entire rotated hull must fit on the green water for half a second.
  const inside = Math.abs(x - berth.position.x) + a * Math.abs(c) + b * Math.abs(s) <= berth.shape.size.x / 2
              && Math.abs(z - berth.position.z) + b * Math.abs(c) + a * Math.abs(s) <= berth.shape.size.z / 2;
  const settled = inside && knots <= w.value("max_knots") && Math.abs(bow) <= w.value("max_bow");
  const held = settled ? w.value("held") + 1 : 0;
  w.set("held", held);
  w.set("moor", Math.floor(100 * held / w.value("hold_ticks")));
  if (held >= w.value("hold_ticks")) {
    w.set("docked", 1);
    w.set("speed", 0);
    w.set("knots", 0);
    w.report("won", Math.ceil(remaining / 60));
  }
});

// The crew can switch between the result and a tip without hiding the harbour.
rule("report", w => {
  if (!w.outcome) return;
  const won = w.outcome.result === "won";
  const hit = w.value("hit");
  const title = won ? "MOORED!  " + w.outcome.score + " SEC LEFT" : hit ? "LOST - HULL HIT" : "LOST - TIDE TURNED";
  const tip = won ? "TRY FOR A FASTER DOCK" : hit ? "AVOID PIERS AND BUOYS" : "USE FULL SPEED THEN BRAKE";
  const tips = w.value("tips");
  const caption = tips ? tip + "   /   BACK" : title + "   /   TIP";
  if (w.button("debrief", caption, {x: 0, y: 319, width: 640, height: 41})) {
    w.set("tips", 1 - tips);
  }
});
