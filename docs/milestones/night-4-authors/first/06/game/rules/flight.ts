// The dynamic contact shoe carries the entire vehicle. Its thin, raised
// fairing sits on the camera side of the physics plane, clear of the shoe.
const TRIM = [
  [-.36, .19, -28], [.36, .19, 28],
  [0, .39, 0], [0, .68, 0], [0, .87, 0], [0, .68, 0],
  [-.07, .69, 0], [0, .26, 0], [-.23, 1, 0], [-.23, 1.143, 0],
  [-.51, .02, 0], [.51, .02, 0],
  [0, -.29, 0], [0, -.18, 0]
];
const VERDICTS = ["LANDED", "MISSED PAD", "BAD ANGLE", "HARD HIT", "SIDE SLIP", "OFF COURSE"];
const ADVICE = ["FUEL LEFT", "CENTER SKIDS", "LET GO OF A/D", "BURN EARLIER", "BRAKE DRIFT", "STAY IN RANGE"];

function pose(w: World, x: number, y: number, angle: number, firing: boolean) {
  const c = Math.cos(angle), s = Math.sin(angle);
  for (let i = 0; i < TRIM.length; ++i) {
    const p = w.body(11 + i);
    if (!p) continue;
    const [dx, dy, trim] = TRIM[i];
    const half = (angle + trim * Math.PI / 180) / 2;
    const hidden = i >= 12 && !firing;
    p.place(x + c * dx - s * dy, hidden ? -23 : y + s * dx + c * dy, p.position.z);
    p.turn(0, 0, Math.sin(half), Math.cos(half));
  }
  const pointer = w.body(30);
  if (pointer) pointer.place(pointer.position.x, 4.7 + (y - 4.78) * .9715, pointer.position.z);
}

function light(w: World, id: number, visible: boolean) {
  const p = w.body(id);
  if (p) p.place(p.position.x, p.position.y, visible ? 1.615 : .92);
}

function gauges(w: World, down: number, drift: number, lean: number, fuel: number) {
  light(w, 70, down > w.value("max_down"));
  light(w, 71, Math.abs(drift) > w.value("max_drift"));
  light(w, 72, Math.abs(lean) > w.value("max_lean"));
  const fraction = fuel / w.value("capacity");
  for (let i = 0; i < 10; ++i) light(w, 60 + i, i < fraction * 10);
  w.set("fuel", fuel);
  w.set("reserve", Math.ceil(fraction * 100));
  w.set("down", down);
  w.set("drift", drift);
  w.set("lean", lean);
}

function verdict(w: World, reason: number) {
  const details = w.value("details");
  const extra = reason === 0 ? " " + w.value("reserve") + "%" : "";
  const text = details ? ADVICE[reason] + extra : VERDICTS[reason] + extra;
  if (w.button("result", text, {x: 462, y: 306, width: 168, height: 39}) ||
      w.player(1).pressed("launch")) w.set("details", 1 - details);
}

function finish(w: World, shoe: Body, reason: number, x: number, y: number) {
  const angle = -w.value("lean") * Math.PI / 180;
  shoe.stop();
  shoe.place(x, y, 0);
  shoe.turn(0, 0, Math.sin(angle/2), Math.cos(angle/2));
  pose(w, x, y, angle, false);
  if (!w.outcome) {
    w.set("impact_x", x);
    w.set("impact_y", y);
    w.set("reason", reason);
    w.report(reason === 0 ? "won" : "lost", reason === 0 ? w.value("reserve") : 0);
  }
  verdict(w, reason);
}

// Round outward so that each warning lamp agrees with the actual limits.
function decimeters(v: number): number {
  return Math.sign(v) * Math.ceil(Math.abs(v) * 10 - .00001);
}

rule("descent", w => {
  const shoe = w.body(10), pad = w.body(1), floor = w.body(2);
  if (!shoe || !pad || shoe.shape.kind !== "box" || pad.shape.kind !== "box") return;
  if (!floor || floor.shape.kind !== "box") return;
  const pilot = w.player(1);
  const x = w.value("impact_x"), y = w.value("impact_y");
  if (w.outcome) return finish(w, shoe, w.value("reason"), x, y);

  const free = w.value("launched");
  const half = shoe.shape.size.x / 2, thick = shoe.shape.size.y / 2;
  const top = pad.position.y + pad.shape.size.y / 2;
  let lean = w.value("lean");
  if (!free) {
    gauges(w, w.value("down"), w.value("drift"), lean, w.value("fuel"));
    if (!w.button("drop", "ENTER TO DROP", {x: 462, y: 306, width: 168, height: 39})
        && !pilot.pressed("launch")) return;
    w.set("launched", 1);
  }

  // Judge first contact using the pre-impact velocities saved before the
  // solver could brake the shoe, even if it struck an edge or tipped over.
  const a = lean * Math.PI / 180;
  const clearance = thick * Math.cos(a) + half * Math.abs(Math.sin(a));
  if (w.touching(10, 1)) {
    const reach = half * Math.cos(a) + thick * Math.abs(Math.sin(a));
    const fits = Math.abs(x - pad.position.x) + reach <= pad.shape.size.x / 2;
    const reason = !fits ? 1 : Math.abs(lean) > w.value("max_lean") ? 2 :
        w.value("down") > w.value("max_down") ? 3 :
        Math.abs(w.value("drift")) > w.value("max_drift") ? 4 : 0;
    w.set("altitude", 0);
    return finish(w, shoe, reason, x, top + clearance);
  }
  if (w.touching(10, 2) || w.touching(10, 3)) {
    const ground = floor.position.y + floor.shape.size.y / 2;
    return finish(w, shoe, 1, x, Math.max(y, ground + clearance));
  }
  if (x < w.value("left_limit") || x > w.value("right_limit") || y > w.value("ceiling"))
    return finish(w, shoe, 5, x, y);

  const turn = Number(pilot.held("right")) - Number(pilot.held("left"));
  const target = w.value("max_roll") * turn;
  const rate = w.value("roll_rate") / 60;
  lean += Math.max(-rate, Math.min(rate, target - lean));
  const angle = -lean * Math.PI / 180;
  const fuel = w.value("fuel");
  const burn = fuel > 0 && pilot.held("burn");
  const thrust = burn ? w.value("engine") : 0;
  const vx = (free ? shoe.velocity.x : w.value("initial_x")) - thrust * Math.sin(angle) / 60;
  const vy = (free ? shoe.velocity.y : w.value("initial_y")) + (thrust * Math.cos(angle) - w.value("gravity")) / 60;
  const px = shoe.position.x + vx / 60, py = shoe.position.y + vy / 60;
  shoe.turn(0, 0, Math.sin(angle/2), Math.cos(angle/2));
  shoe.push(vx - shoe.velocity.x, vy - shoe.velocity.y, 0);
  pose(w, px, py, angle, burn && py > top + .42);
  gauges(w, decimeters(-vy), decimeters(vx), lean, fuel - Number(burn));
  w.set("impact_x", px);
  w.set("impact_y", py);
  w.set("offset", Math.round(10 * (px - pad.position.x)));
  const base = py - thick * Math.cos(angle) - half * Math.abs(Math.sin(angle));
  w.set("altitude", Math.max(0, Math.round(10 * (base - top))));
});
