// The camera looks straight down the Z axis. Angles increase clockwise from noon.
const rings = ["outer", "middle", "inner"];
const railRadii = [110, 81, 52];

function movePart(w: World, id: number, x: number, y: number) {
  const part = w.body(id)!;
  const z = part.position.z;
  const scale = (24 - z) / 960;
  part.place((x - 320) * scale, (180 - y) * scale, z);
}
function rotatePart(w: World, id: number, angle: number) {
  const half = -angle * Math.PI / 360;
  w.body(id)!.turn(0, 0, Math.sin(half), Math.cos(half));
}
function radial(w: World, id: number, angle: number, radius: number, visible = true) {
  const t = angle * Math.PI / 180;
  movePart(w, id, visible ? 176 + radius * Math.sin(t) : -100, 180 - radius * Math.cos(t));
}
function wrap(angle: number) {
  return angle - 360 * Math.floor((angle + 180) / 360);
}
function comet(w: World, bearing: number, aboveHorizon: boolean) {
  movePart(w, 5, aboveHorizon ? 176 : -200, 180);
  rotatePart(w, 5, bearing);
  for (let i = 0; i < 3; i++) {
    const a = bearing + [0, -1, 1][i] * w.value("limit");
    radial(w, 6 + i, a, i === 0 ? 76 : 75, aboveHorizon);
    rotatePart(w, 6 + i, a);
  }
  for (let i = 0; i < 10; i++) {
    const t = 10 - i;
    const a = bearing - t * 1.58;
    radial(w, 650 + i, a, 137 - t * t * 0.038, aboveHorizon || i < 7);
    rotatePart(w, 650 + i, a);
  }
  for (let i = 660; i <= 663; i++) radial(w, i, bearing, 137, aboveHorizon);
}
function ringFace(w: World, index: number, angle: number, offset: number, lit: boolean, held: number) {
  const gear = 600 + index * 10;
  rotatePart(w, gear, angle);
  for (let i = 1; i <= 5; i++) radial(w, gear + i, angle, railRadii[index], i < 4 || lit);
  const row = 740 + index * 20;
  const y = 108 + index * 46;
  movePart(w, row + 2, lit ? 380 : -100, y);
  movePart(w, row + 7, held < 0 ? 478 : -100, y);
  movePart(w, row + 8, held > 0 ? 598 : -100, y);
  // Keep the full circle on the dial, but give fine corrections more room.
  const distance = Math.abs(offset);
  const limit = w.value("limit");
  const travel = distance <= limit ? 10 * distance / limit :
    10 + 27 * Math.sqrt((distance - limit) / (180 - limit));
  const x = 538 + Math.sign(offset) * travel;
  movePart(w, row + 13, x, y);
  movePart(w, row + 14, x, y);
}
function shutter(w: World, result: string, best = 0) {
  const label = result === "won" ? "WON / SPACE RETRY" :
                result === "lost" ? "LOST " + best + "S / SPACE" : "SPACE / OPEN DOME";
  return w.button("shutter", label, { x: 373, y: 307, width: 238, height: 29 });
}

rule("observatory", w => {
  const player = w.player(1);
  const old = w.outcome;
  const ready = w.value("active") === 0;
  let start = false;
  if (ready) {
    const x = player.value("pointer_x"), y = player.value("pointer_y");
    start = player.pressed("open") || (player.held("pointer_inside") && player.held("pointer_click") &&
      x >= 373 && x < 611 && y >= 307 && y < 336);
    if (!start && old && old.result !== "playing") {
      shutter(w, old.result, w.value("best_time"));
      return;
    }
  }
  const moving = !ready || start;
  const ticks = moving ? (start ? 1 : w.value("elapsed") + 1) : 0;
  const duration = w.value("duration");
  const bearing = -90 + 180 * ticks / duration;
  w.set("elapsed", ticks);
  w.set("bearing", bearing);
  w.set("sky", Math.ceil((duration - ticks) / 60));
  const pointer = player.held("pointer_inside") && (player.held("pointer_down") || player.held("pointer_click"));
  const px = player.value("pointer_x"), py = player.value("pointer_y");
  let allLit = moving;
  let turned = false;
  for (let i = 0; i < rings.length; i++) {
    const name = rings[i];
    const hit = pointer && Math.abs(py - (108 + 46 * i)) <= 13;
    const left = player.held(name + "_left") || (hit && Math.abs(px - 478) <= 13);
    const right = player.held(name + "_right") || (hit && Math.abs(px - 598) <= 13);
    const axis = moving ? Number(right) - Number(left) : 0;
    const prior = start ? 0 : w.value(name + "_hold");
    const held = axis === 0 ? 0 : axis * prior > 0 ? prior + axis : axis;
    const age = Math.abs(held);
    const turn = age === 1 || (age >= 19 && (age - 19) % 9 === 0);
    const previous = start ? w.value(name + "_start") : w.value(name);
    const angle = wrap(previous + (moving ? w.value(name + "_rate") / 60 : 0) +
                       (turn ? axis * w.value("nudge") : 0));
    const offset = wrap(angle - bearing);
    const lit = Math.abs(offset) <= w.value("limit") + 0.000001;
    w.set(name, angle);
    w.set(name + "_hold", held);
    w.set(name + "_error", offset);
    w.set(name + "_lit", Number(lit));
    ringFace(w, i, angle, offset, lit, held);
    turned = turned || turn;
    allLit = allLit && lit;
  }
  if (turned) w.sound("tooth");
  const last = start ? 0 : w.value("streak");
  const streak = allLit ? last + 1 : 0;
  const best = Math.max(start ? 0 : w.value("best"), streak);
  w.set("streak", streak);
  w.set("best", best);
  w.set("focus", Math.floor(streak * 100 / 60) / 100);
  const bestTime = Math.floor(best * 100 / 60) / 100;
  w.set("best_time", bestTime);
  if (streak === 1) w.sound("steady");
  movePart(w, 12, allLit ? 176 : -100, 180);
  for (let i = 0; i < 20; i++) {
    movePart(w, 840 + i, streak * 20 >= (i + 1) * w.value("need") ? 387.5 + 11 * i : -100, 284);
  }
  const won = streak >= w.value("need");
  const over = won || ticks >= duration;
  comet(w, bearing, won || !over);
  w.set("active", Number(moving && !over));
  if (over) {
    const result = won ? "won" : "lost";
    w.report(result, best);
    w.sound(won ? "plate" : "dusk");
    shutter(w, result, bestTime);
  } else if (!moving) {
    shutter(w, "");
  } else if (start && old) {
    w.report("playing");
  }
});
