// A day is a reversible plan until both cans are committed.
const crops = ["apple", "peach", "plum"];
const strip = { x: 16, y: 324, width: 608, height: 33 };

function moveAcross(w: World, id: number, distance: number) {
  const part = w.body(id);
  if (!part) return;
  const p = part.position;
  part.place(p.x + distance, p.y, p.z);
}

function showWater(w: World, n: number, active: boolean) {
  const distance = w.value("offstage") * (active ? -1 : 1);
  moveAcross(w, 100 + n, distance);
  moveAcross(w, 200 + n * 2, distance);
  moveAcross(w, 201 + n * 2, distance);
}

function market(w: World, sold: number, packed: number, needed: number) {
  const totals = w.value("totals") === 1;
  const result = sold === needed ? "ORDER FILLED! " : "MARKET CLOSED! ";
  const title = totals
    ? "PICKED " + packed + "   SOLD " + sold + "   EXTRA " + (packed - sold) + "   < BACK"
    : result + sold + "/" + needed + " SOLD   TOTALS >";
  if ((w.button("market", title, strip) || w.player(1).pressed("close")) && w.outcome) {
    w.set("totals", totals ? 0 : 1);
  }
}

rule("orchard", w => {
  const needed = w.value("apple_goal") + w.value("peach_goal") + w.value("plum_goal");
  if (w.outcome) {
    market(w, w.value("sold"), w.value("packed"), needed);
    return;
  }
  const p = w.player(1);
  const day = w.value("day");
  const click = p.held("pointer_click") && p.held("pointer_inside");
  const x = p.value("pointer_x"), y = p.value("pointer_y");
  let water = w.value("water");
  const pours = [];
  for (let i = 0; i < crops.length; i++) {
    const name = crops[i];
    let pour = w.value(name + "_pour");
    const tapped = click && y >= 63 && y < 321 && x >= 14 + i * 204 && x < 218 + i * 204;
    if (p.pressed(name) || tapped) {
      if (pour) {
        pour = 0;
        water++;
      } else if (water > 0) {
        const bloom = day - w.value(name + "_bloom");
        pour = bloom >= 0 && bloom < w.value("bloom_days") ? 2 : 1;
        water--;
      }
    }
    pours.push(pour);
  }

  const last = day === w.value("days");
  const prompt = last ? "SPACE OR CLICK TO SELL AT MARKET" : "SPACE OR CLICK TO END DAY " + day;
  const finish = water === 0 && (p.pressed("close") || w.button("next", prompt, strip));
  if (!finish) {
    if (water !== w.value("water")) w.set("water", water);
    for (let i = 0; i < crops.length; i++) {
      const field = crops[i] + "_pour";
      if (pours[i] !== w.value(field)) {
        showWater(w, i, pours[i] > 0);
        w.set(field, pours[i]);
      }
    }
    return;
  }

  let packed = 0;
  let sold = 0;
  for (let i = 0; i < crops.length; i++) {
    const name = crops[i];
    const previous = w.value(name);
    const count = previous + pours[i];
    const goal = w.value(name + "_goal");
    for (let unit = previous; unit < Math.min(goal, count); unit++) {
      moveAcross(w, 400 + i * 10 + unit, -w.value("offstage"));
    }
    if (previous < goal && count >= goal) moveAcross(w, 500 + i, -w.value("offstage"));
    packed += count;
    sold += Math.min(count, goal);
    w.set(name, count);
    w.set(name + "_pour", 0);
    if (w.value(name + "_pour")) showWater(w, i, false);
  }
  w.set("packed", packed);
  w.set("sold", sold);
  w.set("water", last ? 0 : w.value("cans"));
  if (last) {
    w.report(sold === needed ? "won" : "lost", sold);
    if (p.pressed("close")) market(w, sold, packed, needed);
    return;
  }
  w.set("day", day + 1);
  moveAcross(w, 2, w.value("sun_step"));
  if (day % w.value("bloom_days") === 0) {
    moveAcross(w, 210, w.value("sign_step"));
    for (let i = 300; i < 324; i++) moveAcross(w, i, w.value("bloom_step"));
  }
});
