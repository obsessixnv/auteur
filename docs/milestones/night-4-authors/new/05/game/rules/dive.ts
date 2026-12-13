// PEARL RUN. Logical screen distances are in pixels, elapsed time in ticks.
// The camera has a focal length of 960 pixels at a distance of 24 metres.
function position(w: World, id: number, x: number, y: number, z: number) {
  const scale = (24 - z) / 960;
  w.body(id)!.place((x - 320) * scale, (180 - y) * scale, z);
}

function drawDiver(w: World, x: number, y: number, elapsed: number, swimming: boolean) {
  const kick = swimming ? 3 * Math.sin(elapsed / 5) : 0;
  position(w, 300, x, y, 0);
  position(w, 301, x + 1, y, .24);
  position(w, 302, x + 1, y, .30);
  position(w, 303, x - 2, y - 2, .35);
  position(w, 304, x, y + 11, -.19);
  position(w, 305, x, y + 15, .01);
  position(w, 306, x - 8, y + 10 - kick / 2, -.14);
  position(w, 307, x + 8, y + 10 + kick / 2, -.11);
  position(w, 308, x - 5, y + 21 + kick, -.11);
  position(w, 309, x + 5, y + 21 - kick, -.11);
  for (let j = 0; j < 3; j++) {
    const age = (elapsed + j * 18) % 54;
    const dx = (x > 406 ? -1 : 1) * (13 + age / 7 + 2 * Math.sin(age / 7));
    position(w, 310 + j, x + dx, y + 3 - age * .43, .14 + j * .04);
  }
}

// A cluster of pearls is picked up as a whole. Store collected pieces behind
// the water, retaining their original X and Y coordinates for the next dive.
function collect(w: World, x: number, y: number, reset: boolean) {
  const helmet = w.body(300)!.shape;
  if (helmet.kind !== "ball") return 0;
  let found = 0;
  for (let shell = 0; shell < 8; shell++) {
    const id = 200 + shell * 10;
    if (!reset && w.body(id)!.position.z < 0) continue;
    let touched = false;
    let count = 0;
    for (let j = 0; j < 4; j++) {
      const pearl = w.body(id + j);
      if (!pearl || pearl.shape.kind !== "ball") break;
      count++;
      const dx = 320 + 40 * pearl.position.x - x;
      const dy = 180 - 40 * pearl.position.y - y;
      const reach = 40 * (pearl.shape.radius + helmet.radius) + w.value("reaching");
      if (dx * dx + dy * dy <= reach * reach) touched = true;
    }
    if (reset || touched) {
      for (let j = 0; j < count; j++) {
        const p = w.body(id + j)!.position;
        w.body(id + j)!.place(p.x, p.y, reset ? 0 : -6);
      }
      if (!reset) {
        found += count;
        w.effect("sparks", { x: (x - 320) / 40, y: (180 - y) / 40, z: .1 });
      }
    }
  }
  return found;
}

function readout(w: World, air: number, home: number, haul: number) {
  const full = w.value("capacity");
  const lit = Math.ceil(air * 18 / full);
  const old = Math.ceil(w.value("air") * 18 / full);
  for (let i = Math.min(lit, old); i < Math.max(lit, old); i++) {
    position(w, 420 + i, 466.5 + 9 * i, 147, i < lit ? 1.71 : -6);
  }
  position(w, 406, 543, 182, air <= home + 120 ? 1.75 : -6);
  position(w, 407, 545, 75, haul >= w.value("quota") ? 1.78 : -6);
  w.set("air", air);
  w.set("seconds", Math.ceil(air / 6) / 10);
  w.set("home", Math.ceil(home / 6) / 10);
  w.set("haul", haul);
}

function finalSign(w: World, result: string, haul: number) {
  const message = result === "won" ? "WON! " + haul + " ABOARD" : "OUT OF AIR!";
  return w.button("again", message + "  /  R TO RETRY", {x: 41, y: 201, width: 358, height: 30});
}

rule("dive", w => {
  const me = w.player(1);
  const dock = w.value("dock_x");
  const top = w.value("surface");
  const radius = w.value("dock_radius");
  let haul = w.value("haul");
  let started = w.value("started") === 1;
  let restart = me.pressed("restart");
  if (w.outcome && w.outcome.result !== "playing") {
    if (!restart) restart = finalSign(w, w.outcome.result, haul);
    if (!restart) return;
  }
  if (restart) {
    w.report("playing");
    w.set("started", 0);
    w.set("elapsed", 0);
    w.set("diver_x", dock);
    w.set("diver_y", top);
    collect(w, dock, top, true);
    readout(w, w.value("capacity"), 0, 0);
    drawDiver(w, dock, top, 0, false);
    return;
  }
  let down = me.held("dive");
  if (!started && !down) {
    started = w.button("start", "DOWN TO DIVE", {x: 132, y: 202, width: 176, height: 28});
    if (!started) return;
    down = true;
  }
  const elapsed = w.value("elapsed") + 1;
  const air = w.value("air") - 1;
  const horizontal = Number(me.held("right")) - Number(me.held("left"));
  const vertical = Number(down) - Number(me.held("rise"));
  const speed = w.value("swim_speed");
  const drag = w.value("drag_per_pearl");
  const rise = w.value("rise_speed");
  const velocity = vertical > 0 ? w.value("sink_speed") : vertical * rise / (1 + drag * haul);
  const x = Math.min(w.value("east"), Math.max(w.value("west"), w.value("diver_x") + horizontal * speed / 60));
  const y = Math.min(w.value("floor"), Math.max(top, w.value("diver_y") + velocity / 60));
  haul += collect(w, x, y, false);

  // The axes are independent, so the slower one sets the earliest return.
  // Additional pickups on the return route can increase this estimate.
  const horizontalTime = (Math.abs(x - dock) - radius) / speed;
  const riseTime = (y - top) * (1 + drag * haul) / rise;
  const home = Math.ceil(60 * Math.max(horizontalTime, riseTime));
  drawDiver(w, x, y, elapsed, horizontal !== 0 || vertical !== 0);
  readout(w, air, home, haul);
  w.set("diver_x", x);
  w.set("diver_y", y);
  w.set("started", 1);
  w.set("elapsed", elapsed);

  if (air <= 0 || (home === 0 && haul >= w.value("quota"))) {
    const result = air <= 0 ? "lost" : "won";
    w.report(result, result === "won" ? haul : 0);
    finalSign(w, result, haul);
  }
});
