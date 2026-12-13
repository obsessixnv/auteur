// A parcel is one case plus its tape, tag and raised ink. Translate the
// complete assembly with the case so the printed number travels with it.
function parcel(w: World, i: number, x: number, y: number, z: number) {
  const id = 200 + i * 10;
  const from = w.body(id)!.position;
  for (let k = id; k < id + 10; k++) {
    const b = w.body(k);
    if (b) {
      const p = b.position;
      b.place(x + (p.x - from.x), y + (p.y - from.y), z + (p.z - from.z));
    }
  }
}

function conveyor(w: World, sent: number, left: number) {
  const belt = w.body(30)!.position;
  const deck = w.body(40)!;
  const crate = w.body(200)!;
  if (deck.shape.kind !== "box" || crate.shape.kind !== "box") return;
  const y = deck.position.y + (deck.shape.size.y + crate.shape.size.y) / 2;
  const pitch = w.value("pitch");
  for (let i = sent; i < w.value("total"); i++) {
    parcel(w, i, left + (i - sent) * pitch, y, belt.z);
  }
  for (let i = 33; i <= 36; i++) {
    const b = w.body(i)!;
    b.place(left, b.position.y, b.position.z);
  }
  const stride = pitch / 4;
  const offset = (left - w.value("first_x")) % stride;
  for (let i = 0; i < 24; i++) {
    w.body(40 + i)!.place((i - 12) * stride + offset, deck.position.y, deck.position.z);
  }
}

function errorLamps(w: World, bad: number) {
  for (let i = 0; i < w.value("limit"); i++) {
    const p = w.body(25 + i)!.position;
    w.body(27 + i)!.place(p.x, i < bad ? p.y + .05 : -2, p.z);
  }
}

function reopen(w: World) {
  for (const key of ["good", "sent", "bad", "age", "depart", "choice", "running", "bay", "dune", "rose"]) w.set(key, 0);
  w.set("origin", w.value("first_x"));
  errorLamps(w, 0);
  conveyor(w, 0, w.value("first_x"));
  w.report("playing");
}

rule("post", w => {
  const me = w.player(1);
  const end = w.outcome && w.outcome.result;
  if (end === "won" || end === "lost") {
    const message = end === "won" ? "SHIFT WON" : "SHIFT LOST";
    if (w.button("again", message + "  /  PLAY AGAIN", {x: 16, y: 175, width: 608, height: 37}) || me.pressed("again")) reopen(w);
    return;
  }
  const sent = w.value("sent");
  const route = w.value("route" + sent);
  const depart = w.value("depart");
  const choice = w.value("choice");
  const first = w.value("first_x");
  const pitch = w.value("pitch");
  const labels = ["1  BAY", "2  DUNE", "3  ROSE"];
  const keys = ["bay", "dune", "rose"];
  let selected = 0;
  for (let i = 0; i < 3; i++) {
    let caption = labels[i];
    if (depart && choice === i + 1) caption = choice === route ? "GOOD!" : "WRONG!";
    if (depart && choice === 0 && route === i + 1) caption = "TOO LATE!";
    const click = w.button(keys[i], caption, {x: 29 + i * 207, y: 302, width: 168, height: 38});
    // Also let the player click inside the chute directly above its button.
    const px = me.value("pointer_x"), py = me.value("pointer_y");
    const bin = me.held("pointer_inside") && me.held("pointer_click") &&
      py >= 215 && py < 346 && Math.abs(px - (113 + i * 207)) < 92;
    if (click || bin || me.pressed(keys[i])) selected = i + 1;
  }
  if (!depart) {
    // At opening the operator can study the desk until the first dispatch.
    if (!selected && !w.value("running")) return;
    const age = w.value("age");
    const duration = w.value("slow") - sent * w.value("ramp");
    const left = first - (age / duration) * pitch;
    conveyor(w, sent, left);
    if (selected || age >= duration) {
      w.set("running", 1);
      w.set("choice", selected);
      w.set("depart", 1);
      w.set("origin", left);
      w.sound(selected ? "send" : "buzzer");
    } else {
      w.set("age", age + 1);
    }
    return;
  }

  // Pull the next box into position while this one arcs to the chosen bin.
  const length = w.value("flight");
  const t = depart / length;
  const ease = t * t * (3 - 2 * t);
  const begin = w.value("origin");
  const target = w.body(choice ? 101 + (choice - 1) * 10 : 66)!.position;
  const belt = w.body(30)!.position;
  const x = begin + (target.x - begin) * ease;
  const z = belt.z + (target.z - belt.z) * ease;
  conveyor(w, sent + 1, first + (begin + pitch - first) * (1 - ease));
  if (depart < length) {
    parcel(w, sent, x, .7 + Math.sin(t * Math.PI) * 1.65 - Math.pow(t, 6) * 1.3, z);
    w.set("depart", depart + 1);
    return;
  }
  parcel(w, sent, x, -4, z);
  const right = route === choice;
  const good = w.value("good") + (right ? 1 : 0);
  const bad = w.value("bad") + (right ? 0 : 1);
  if (right) w.set(keys[route - 1], w.value(keys[route - 1]) + 1);
  w.set("sent", sent + 1);
  w.set("good", good);
  w.set("bad", bad);
  w.set("age", 0);
  w.set("depart", 0);
  errorLamps(w, bad);
  w.effect(right ? "sparks" : "dust", {x, y: .8, z});
  if (bad >= w.value("limit")) {
    w.report("lost", good);
  } else if (sent + 1 >= w.value("total")) {
    w.report("won", good);
    w.sound("fanfare");
    return;
  }
  if (choice) w.sound(right ? "stamp" : "buzzer");
});
