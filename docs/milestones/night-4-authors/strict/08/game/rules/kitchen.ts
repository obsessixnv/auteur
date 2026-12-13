// Ticket slots, read across each recipe. 1 = tomato, 2 = leek, 3 = onion.
const recipe = [1, 2, 2, 3, 3, 1];
const prepKeys = ["tomato", "leek", "onion"];
const potKeys = ["sunset", "garden", "blush"];

// Preserve each tile's depth while positioning it on the 640 x 360 board.
function tile(w: World, id: number, x: number, y: number) {
  const b = w.body(id)!;
  const z = b.position.z, unit = (24 - z) / 960;
  b.place((x - 320) * unit, (180 - y) * unit, z);
}
function display(w: World, id: number, x: number, y: number, visible: boolean) {
  if (visible) tile(w, id, x, y);
  else if (w.body(id)!.position.x > -9) tile(w, id, -120, -150);
}
function portion(w: World, n: number, kind: number, x: number, y: number, gap: number) {
  const id = 1300 + n * 20;
  if (n > 0 && n < 7) {
    display(w, id, x, y, kind > 0);
    display(w, id + 1, x, y, kind > 0);
  }
  for (let k = 1; k <= 3; k++) {
    for (let part = 0; part < 4; part++) {
      const px = (part % 2 - 0.5) * (gap - (k === 2 ? 3 : 0));
      const py = (Math.floor(part / 2) - 0.5) * gap;
      display(w, id + (k - 1) * 4 + 2 + part, x + px, y + py, k === kind);
    }
  }
}

function ending(w: World, won: boolean, count: number) {
  const title = won ? "WON! ALL 3 SERVED" : "LOST! " + count + "/3 SERVED. CROWD LEFT";
  return w.button("replay", title + "  /  ENTER TO REPLAY",
    {x: 0, y: 228, width: 640, height: 55});
}

rule("lunch", w => {
  const chef = w.player(1), cook = w.player(2);
  const old = w.outcome;
  let restart = false;
  if (old && (old.result === "won" || old.result === "lost")) {
    if (!chef.pressed("restart") && !cook.pressed("restart") &&
        !ending(w, old.result === "won", old.score)) return;
    restart = true;
    w.report("playing");
  }

  const get = (name: string) => restart ? 0 : w.value(name);
  let ticks = restart ? w.value("duration") : get("clock");
  let veg = get("veg"), cut = get("cut"), served = get("served");
  let waste = get("waste"), misses = get("misses"), wrong = get("wrong");
  let flash = Math.max(0, get("flash") - 1), mistake = get("mistake");
  let sent = get("sent"), mixed = get("mixed");
  let flight = get("flight"), slot = get("destination");
  let source = get("source"), transfer = get("transfer");
  const filled: number[] = [], items: number[] = [], x: number[] = [];
  let first = -1;
  for (let i = 0; i < 6; i++) {
    filled.push(get("filled" + i));
    items.push(get("item" + i));
    x.push(get("pos" + i));
    // The cook sees the previous frame. Select the lead tray in the mint zone.
    if (items[i] && x[i] >= w.value("zone_start") && x[i] <= w.value("zone_end") &&
        (first < 0 || x[i] > x[first])) first = i;
  }

  // A catch is committed on arrival at the pot.
  if (flight > 0) {
    flight--;
    if (flight === 0) {
      filled[slot] = 1;
      mixed++;
      if (filled[slot % 2 === 0 ? slot + 1 : slot - 1]) {
        served++;
        w.sound("serve");
      } else w.sound("add");
      transfer = 0;
    }
  }
  // Support the same key table in two linked windows and on a shared keyboard.
  for (let pot = 0; pot < 3 && !flight; pot++) {
    const pressed = cook.pressed(potKeys[pot]) ||
      (chef.value("session_players") < 2 && chef.pressed(potKeys[pot]));
    if (!pressed) continue;
    flash = 42;
    if (first < 0) {
      mistake = 1;
      w.sound("miss");
    } else {
      const offset = pot * 2;
      const dest = offset + (recipe[offset] === items[first] ? 0 : 1);
      if (recipe[dest] !== items[first] || filled[dest]) {
        mistake = 0;
        waste++;
        wrong++;
        w.sound("miss");
      } else {
        slot = dest;
        transfer = items[first];
        source = x[first];
        flight = 18;
        mistake = 2;
      }
      items[first] = 0;
      x[first] = 0;
    }
    break;
  }

  for (let i = 0; i < 6; i++) {
    if (!items[i]) continue;
    x[i] += w.value("travel");
    if (x[i] > w.value("zone_end")) {
      items[i] = 0;
      x[i] = 0;
      waste++;
      misses++;
      flash = 42;
      mistake = 0;
      w.sound("miss");
    }
  }

  // Keep a partial chop on release. Selecting another vegetable replaces the pile.
  const length = w.value("chop_ticks");
  let chopping = false;
  for (let k = 1; k <= 3; k++) {
    if (!chef.held(prepKeys[k - 1])) continue;
    if (k !== veg) { veg = k; cut = 0; }
    if (cut < length) {
      cut++;
      chopping = true;
      if (cut % (length / 3) === 0) w.sound("chop");
    }
    break;
  }
  if (chef.pressed("send") && cut >= length) {
    for (let i = 0; i < 6; i++) {
      if (items[i]) continue;
      items[i] = veg;
      x[i] = w.value("launch");
      sent++;
      veg = 0;
      cut = 0;
      w.sound("send");
      break;
    }
  }
  ticks--;
  const win = served === 3, lost = ticks <= 0 && !win;

  // Draw the same state that the next tick will read.
  tile(w, 1000, 320 - 620 * (1 - ticks / w.value("duration")), 43);
  const advance = (w.value("duration") - ticks) * w.value("travel");
  for (let i = 0; i < 11; i++) {
    const link = 148 + ((i * 32 + advance) % 352);
    tile(w, 1500 + i, link, 238);
    tile(w, 1511 + i, link, 272);
  }
  for (let i = 0; i < 5; i++) {
    const mark = 152 + ((i * 46 + advance) % 230);
    tile(w, 1560 + i, mark, 251);
    tile(w, 1570 + i, mark, 259);
  }
  const blade = chopping ? (cut % 16) * 0.95 : 0;
  tile(w, 1260, 46, 235 + blade);
  tile(w, 1261, 69, 239 + blade);
  tile(w, 1262, 69, 246 + blade);
  portion(w, 0, veg, 85, 257, 8 + 5 * cut / length);
  display(w, 1540, 163, 342, cut >= length);
  for (let i = 0; i < 3; i++) {
    display(w, 1250 + i, 13, 266 - 13 * i, cut >= length * (i + 1) / 3);
    display(w, 1530 + i, 578, 264, flash > 0 && i === mistake);
    const complete = filled[i * 2] + filled[i * 2 + 1] === 2;
    const px = 46 + 209 * i;
    for (let j = 0; j < 5; j++) {
      display(w, 1130 + j * 10 + i, px + (j === 3 ? -6 : j === 4 ? 4 : 0),
        110 + (j === 3 ? 3 : 0), complete);
    }
    display(w, 1180 + i, px, 110, lost && !complete);
    display(w, 1190 + i, px, 110, lost && !complete);
    for (let j = 0; j < 3; j++) {
      display(w, 1210 + i * 3 + j, 193 + 127 * i + (j - 1) * 26,
        175 - ((w.tick + 9 * j) % 28) / 2, complete);
    }
  }
  for (let i = 0; i < 6; i++) {
    const pot = Math.floor(i / 2), side = i % 2;
    const ax = 192 + 209 * pot, ay = 105 + 28 * side;
    display(w, 1100 + i, ax, ay, !!filled[i]);
    display(w, 1110 + i, ax - 3, ay + 1, !!filled[i]);
    display(w, 1120 + i, ax + 1.5, ay - 0.5, !!filled[i]);
    display(w, 1200 + i, 182 + 127 * pot + 22 * side, 175, !!filled[i]);
    portion(w, i + 1, items[i], x[i], 255, 13);
    w.set("item" + i, items[i]);
    w.set("pos" + i, x[i]);
    w.set("filled" + i, filled[i]);
  }
  const f = 1 - flight / 18;
  const destX = 182 + 127 * Math.floor(slot / 2) + 22 * (slot % 2);
  portion(w, 7, transfer, source + f * (destX - source), 255 - 80 * f - 32 * Math.sin(Math.PI * f), 11);
  w.set("clock", ticks);
  w.set("seconds", Math.ceil(ticks / 60));
  w.set("veg", veg);
  w.set("cut", cut);
  w.set("served", served);
  w.set("waste", waste);
  w.set("wrong", wrong);
  w.set("misses", misses);
  w.set("flash", flash);
  w.set("mistake", mistake);
  w.set("flight", flight);
  w.set("destination", slot);
  w.set("transfer", transfer);
  w.set("source", source);
  w.set("sent", sent);
  w.set("mixed", mixed);
  if (win || lost) {
    ending(w, win, served);
    if (lost) w.sound("end");
    w.report(win ? "won" : "lost", served);
  }
});
