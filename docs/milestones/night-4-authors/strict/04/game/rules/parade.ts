// Fanfare. All calculations live in the side elevation seen by both crew.
function limit(v: number, lo: number, hi: number): number {
  return Math.min(hi, Math.max(lo, v));
}

function show(w: World, started: boolean, hit: number, won: boolean,
              gates: number, bells: number, points: number, heat: number, reel: number) {
  w.button("title", "FANFARE", {x: 4, y: 4, width: 120, height: 26});
  w.button("gates", "GATES " + gates + "/5", {x: 128, y: 4, width: 156, height: 26});
  w.button("bells", "BELLS " + bells + "/2", {x: 288, y: 4, width: 156, height: 26});
  w.button("points", "SCORE " + points, {x: 448, y: 4, width: 188, height: 26});
  if (hit || won) {
    const message = won ? "WON!  PARADE COMPLETE  -  BOTH INTACT" :
      hit === 1 ? "LOST!  BALLOON HIT THE BRIDGE" :
      hit === 3 ? "LOST!  BALLOON HIT THE ROOF" : "LOST!  BASKET CAUGHT THE ROOF";
    w.button("result", message, {x: 4, y: 327, width: 632, height: 29});
    return;
  }
  if (!started) {
    w.button("launch", "W TO LAUNCH  -  CLEAR ALL 5 GATES INTACT",
      {x: 49, y: 44, width: 542, height: 30});
    w.button("tip", "CATCH BELLS WITH THE BASKET FOR A BONUS",
      {x: 49, y: 280, width: 542, height: 28});
  }
  const motion = heat > 0 ? "RISING" : heat < 0 ? "VENT" : "LEVEL";
  const winch = reel > 0 ? "IN" : reel < 0 ? "OUT" : "SET";
  w.button("pilot", "P1 W HEAT S VENT - " + motion,
    {x: 4, y: 327, width: 312, height: 29}, 1);
  w.button("winch", "P2 UP REEL DOWN LOWER " + winch,
    {x: 320, y: 327, width: 316, height: 29}, 2);
}

function rig(w: World, x: number, y: number, bx: number, by: number, fire: boolean) {
  for (let id = 10; id <= 19; id++) w.body(id)!.place(x, y, 0);
  w.body(20)!.place(x, y + .78, 0);
  w.body(21)!.place(x, y - .685, 0);
  w.body(22)!.place(x, y - .767, 0);
  w.body(23)!.place(x, y - .839, 0);
  w.body(24)!.place(x, y, .756);
  w.body(25)!.place(x, y, 1.005);
  w.body(26)!.place(x, y, 1.036);
  w.body(27)!.place(x, fire ? y - .902 : -20, .27);
  w.body(28)!.place(x, fire ? y - .946 : -20, .34);

  // The ropes telescope from burner to basket rim. Tilt them with the load.
  const length = y - .83 - (by + .195);
  const a = Math.atan2(bx - x, length);
  for (let i = 0; i < 10; i++) {
    const segment = w.body(30 + i)!;
    const t = (i % 5 + .5) / 5;
    const offset = (i < 5 ? -1 : 1) * .19;
    segment.place(x + offset + (bx - x) * t, y - .83 - length * t, .05 + i * .009);
    segment.turn(0, 0, Math.sin(a * .5), Math.cos(a * .5));
  }
  w.body(40)!.place(bx, by, 0);
  w.body(41)!.place(bx, by, .231);
  w.body(42)!.place(bx, by + .19, .265);
  w.body(43)!.place(bx, by - .19, .26);
  for (let i = 0; i < 3; i++) w.body(44 + i)!.place(bx + (i - 1) * .23, by, .28);
  w.body(47)!.place(bx - .02, by + .33, .1);
  w.body(48)!.place(bx + .085, by + .32, .224);
  w.body(49)!.place(bx - .05, by + .46, .1);
  w.body(3010)!.place(10.43 + x * .89, 2.4, -14);
  w.view(9000)!.look({x: x + 4.5, y: 0, z: 90}, {x: x + 4.5, y: 0, z: 0});
}

rule("parade", w => {
  const pilot = w.player(1);
  const crew = w.player(2);
  const heat = Number(pilot.held("heat")) - Number(pilot.held("vent"));
  const reel = Number(crew.held("haul")) - Number(crew.held("lower"));
  const started = w.value("started") > 0 || heat > 0 || reel !== 0;
  let gates = w.value("gates"), bells = w.value("bells");
  if (w.outcome || !started) {
    show(w, started, w.value("hit"), w.outcome?.result === "won", gates, bells, w.value("points"), 0, 0);
    return;
  }

  // Burner response eases into a climb or descent. Release to hold height.
  const x = w.value("distance") + w.value("speed");
  let v = .84 * w.value("climb") + .16 * .064 * heat;
  const y = limit(w.value("altitude") + v, w.value("min_height"), w.value("max_height"));
  if (y === w.value("min_height") || y === w.value("max_height")) v = 0;
  const rope = limit(w.value("line") - .036 * reel, w.value("short_line"), w.value("long_line"));
  const swing = .086 * Math.sin(x * 2.45) * (rope - .94);
  const bx = x + swing, by = y - rope;
  rig(w, x, y, bx, by, heat > 0);
  w.set("started", 1);
  w.set("distance", x);
  w.set("altitude", y);
  w.set("climb", v);
  w.set("line", rope);

  const bag = w.body(10)!.shape, basket = w.body(40)!.shape;
  if (bag.kind !== "ball" || basket.kind !== "box") return;
  const halfWidth = basket.size.x / 2, halfHeight = basket.size.y / 2;
  let hit = 0;
  for (let i = 0; i < 5; i++) {
    const span = w.body(100 + i)!;
    if (span.shape.kind !== "box") continue;
    const p = span.position, s = span.shape.size;
    const left = p.x - s.x / 2, right = p.x + s.x / 2;
    // Each bridge includes its supporting trusses, up to the top of the course.
    const top = i % 2 === 0 ? p.y + s.y / 2 : w.value("max_height") + bag.radius;
    const bottom = p.y - s.y / 2;
    // A circular envelope catches corners later than a square of the same width.
    const dx = x - limit(x, left, right), dy = y - limit(y, bottom, top);
    const balloonOverlap = dx * dx + dy * dy <= bag.radius * bag.radius;
    const basketOverlap = bx + halfWidth >= left && bx - halfWidth <= right &&
      by - halfHeight <= top && by + halfHeight >= bottom;
    if (balloonOverlap || basketOverlap) {
      hit = i % 2 === 1 ? 1 : balloonOverlap ? 3 : 2;
      w.effect("sparks", {x: limit(hit === 2 ? bx : x, left, right),
        y: i % 2 === 0 ? top : Math.max(bottom, y), z: .65}, {x: -1, y: i % 2 === 0 ? 1 : -1, z: 0});
      w.sound("snag");
      break;
    }
    if (x - bag.radius > right && bx - halfWidth > right) gates = i + 1;
  }
  if (!hit) {
    for (let i = 0; i < 2; i++) {
      const field = i === 0 ? "first" : "second";
      if (w.value(field)) continue;
      const bell = w.body(200 + i * 10)!;
      if (bell.shape.kind !== "ball") continue;
      const dx = Math.max(0, Math.abs(bx - bell.position.x) - halfWidth);
      const dy = Math.max(0, Math.abs(by - bell.position.y) - halfHeight);
      if (dx * dx + dy * dy <= bell.shape.radius * bell.shape.radius) {
        for (let j = 0; j < 5; j++) w.body(bell.id + j)!.place(bell.position.x, -20, 0);
        bells++;
        w.set(field, 1);
        w.effect("sparks", {x: bx, y: by, z: .6});
        w.sound("bell");
      }
    }
  }
  const won = !hit && gates === 5 && x + .000001 >= w.body(150)!.position.x;
  const points = gates * 100 + bells * 50;
  w.set("gates", gates);
  w.set("bells", bells);
  w.set("points", points);
  w.set("hit", hit);
  if (hit) w.report("lost", points);
  if (won) {
    w.report("won", points);
    w.sound("finish");
    for (let i = 0; i < 5; i++) w.effect("sparks", {x: x + i * 1.7, y: .16 + (i % 2), z: .7});
  }
  show(w, started, hit, won, gates, bells, points, heat, reel);
});
