// The three pockets are numbered like their postage dots, starting at one.
const ports = ["cove", "reef", "isle"];
const captions = ["1   COVE", "2   REEF", "3   ISLE"];

function controls(w: World, sending: boolean): number {
  const pilot = w.player(1);
  let picked = 0;
  for (let i = 0; i < ports.length; i++) {
    let caption = captions[i];
    if (sending && w.value("choice") === i + 1)
      caption = w.value("choice") === w.value("port") ? "DELIVERED!" : "WRONG PORT";
    if (sending && w.value("choice") === 0 && i === 1) caption = "TOO LATE";
    const click = w.button(ports[i], caption, {x: 34 + i * 200, y: 290, width: 172, height: 46});
    if (click || pilot.pressed(ports[i])) picked = i + 1;
  }
  return picked;
}

// Translate each part of a parcel in the screen plane. Compensate for depth
// so paper, tape and the raised dots stay registered throughout the slide.
function unit(w: World, z: number): number {
  return (1 - z / w.view(1)!.position.z) / w.value("px");
}

function xOf(w: World, part: Body): number {
  return w.value("screen_width") / 2 + part.position.x / unit(w, part.position.z);
}

function parcel(w: World, n: number, x: number, y: number): void {
  const id = 200 + n * 10;
  const box = w.body(id);
  if (!box) return;
  const dx = x - xOf(w, box);
  const dy = w.value("screen_height") / 2 - y - box.position.y / unit(w, box.position.z);
  for (let i = 0; i < 4 + w.value("tag_" + n); i++) {
    const part = w.body(id + i)!;
    const p = part.position;
    const scale = unit(w, p.z);
    part.place(p.x + dx * scale, p.y + dy * scale, p.z);
  }
}

function layer(w: World, id: number, layerName: string): void {
  const part = w.body(id)!;
  const p = part.position;
  const z = w.value(layerName) / w.value("px");
  const scale = unit(w, z) / unit(w, p.z);
  part.place(p.x * scale, p.y * scale, z);
}

function belt(w: World, first: number, head: number): void {
  const pitch = w.value("pitch");
  for (let i = first; i < Math.min(w.value("total"), first + w.value("slots_visible")); i++)
    parcel(w, i, head - (i - first) * pitch, w.value("belt_y"));

  const spacing = w.value("tread_spacing");
  const offset = (first * pitch + head) % spacing;
  for (let i = 0; i < w.value("treads"); i++) {
    const tread = w.body(100 + i)!;
    const p = tread.position;
    const x = (i - 1) * spacing + offset - w.value("screen_width") / 2;
    tread.place(x * unit(w, p.z), p.y, p.z);
  }
}

function meter(w: World, fraction: number): void {
  const n = w.value("clock_segments");
  for (let i = 0; i < n; i++)
    layer(w, 130 + i, i < n * fraction ? "layer_clock" : "layer_off");
}

function finish(w: World): void {
  const lost = w.value("bad") >= w.value("max_bad");
  layer(w, lost ? 405 : 404, "layer_off");
  layer(w, lost ? 407 : 406, "layer_flash");
  // Close the live instructions and expose the receipt under the timer.
  meter(w, 0);
  layer(w, 120, "layer_off");
  layer(w, 171, "layer_cover");
  layer(w, 172, "layer_cover");
  layer(w, lost ? 174 : 173, "layer_finish");
  layer(w, lost ? 177 : 175, "layer_finish");
  layer(w, lost ? 178 : 176, "layer_finish");
  layer(w, 179, "layer_title");
  layer(w, lost ? 181 : 180, "layer_cover");
  w.sound(lost ? "lost" : "won");
  w.report(lost ? "lost" : "won", w.value("good"));
}

function send(w: World, sent: number, launch: number, choice: number): void {
  const correct = choice === w.value("port");
  w.set("choice", choice);
  w.set("sent", sent + 1);
  w.set("launch", launch);
  w.set("flight", w.value("flight_ticks"));
  layer(w, (correct ? 40 : 60) + sent, "layer_score");
  if (correct) {
    w.set("good", w.value("good") + 1);
  } else {
    const bad = w.value("bad");
    w.set("bad", bad + 1);
    layer(w, 82 + bad, "layer_score");
  }
  if (choice) layer(w, 420 + (choice - 1) * 10 + (correct ? 6 : 7), "layer_flash");
  w.sound(correct ? "ping" : "bump");
}

function deliver(w: World, sent: number, flight: number): void {
  const choice = w.value("choice");
  const launch = w.value("launch");
  const t = 1 - (flight - 1) / w.value("flight_ticks");
  const slide = t * t * (3 - 2 * t);
  const start = launch - w.value("pitch");
  belt(w, sent, start + (w.value("gate_entry") - start) * slide);
  w.set("flight", flight - 1);
  if (flight > 1) {
    const pocket = choice ? xOf(w, w.body(420 + (choice - 1) * 10)!) : w.value("screen_width") + w.value("pitch");
    const x = launch + (pocket - launch) * (1 - (1 - t) * (1 - t));
    const y = w.value("belt_y") + (choice ? t * (w.value("drop_y") - w.value("belt_y")) : 0);
    parcel(w, sent - 1, x, y);
    return;
  }
  for (let i = 0; i < 4 + w.value("port"); i++) w.remove(200 + (sent - 1) * 10 + i);
  if (choice) layer(w, 420 + (choice - 1) * 10 + (choice === w.value("port") ? 6 : 7), "layer_off");
  if (sent === w.value("total") || w.value("bad") >= w.value("max_bad")) return finish(w);
  w.set("port", w.value("tag_" + sent));
  w.set("age", 0);
  meter(w, 1);
}

rule("dispatch", w => {
  if (w.outcome) return;
  const sent = w.value("sent");
  const flight = w.value("flight");
  const ending = sent === w.value("total") || w.value("bad") >= w.value("max_bad");
  const choice = ending && flight === 1 ? 0 : controls(w, flight > 0);
  if (flight > 0) return deliver(w, sent, flight);

  // The first parcel rolls in, then waits for a click. Subsequent
  // departures are timed and the interval shortens throughout the shift.
  const age = w.value("age");
  const windowTicks = w.value("first_window") - (sent - 1) * w.value("shorten");
  const fraction = sent === 0 ? Math.min(1, age / w.value("feed_in")) / 2 : age / windowTicks;
  const head = w.value("gate_entry") + (w.value("gate_exit") - w.value("gate_entry")) * fraction;
  belt(w, sent, head);
  meter(w, sent === 0 ? 1 : 1 - fraction);
  if (choice || (sent > 0 && age + 1 >= windowTicks)) return send(w, sent, head, choice);
  if (sent > 0 || age < w.value("feed_in")) w.set("age", age + 1);
});
