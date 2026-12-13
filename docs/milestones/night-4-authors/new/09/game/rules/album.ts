// REEDLIGHT. The pointer samples the frame already on screen. Only after
// exposing that frame do we advance the birds to their next poses.
function put(piece: Body, x: number, y: number) {
  const z = piece.position.z;
  const scale = (24 - z) / 960;
  piece.place((x - 320) * scale, (180 - y) * scale, z);
}

function fly(w: World, frame: number) {
  for (let b = 0; b < species.length; b++) {
    const [start, travel, bank, rise, duration, period, offset] = flights[b];
    const t = (frame + offset) % period;
    const u = Math.min(1, t / duration);
    const x = start + travel * u;
    const y = t >= duration ? 340 : bank - rise * Math.sin(Math.PI * u) + 3 * Math.sin(t / 7);
    const direction = Math.sign(travel);
    const flap = 0.85 * Math.sin(t * 0.26 + b);
    for (let k = 0; k < markings[b].length; k++) {
      const part = w.body(10 + 30 * b + k)!;
      let [dx, dy] = markings[b][k];
      // The three wing feathers fan about a common shoulder.
      if (k >= 12) {
        const angle = flap + [-0.58, -0.35, -0.34][k - 12];
        const radius = 23 - k;
        dx = -3 - radius * Math.cos(angle);
        dy = -1 + radius * Math.sin(angle);
        const turn = direction * (angle - Math.PI / 2) / 2;
        part.turn(0, 0, Math.sin(turn), Math.cos(turn));
      }
      put(part, x + direction * dx, y + dy);
    }
  }
  for (let j = 0; j < glints.length; j++) {
    put(w.body(500 + j)!, glints[j] + 8 * Math.sin(frame / 49 + j), 178 + 3.2 * j);
  }
}

// Closest approach of the camera ray to the actual capsule or ball.
// The thin, flat cattail stems use their rotated rectangular footprints.
function inView(part: Body, px: number, py: number): boolean {
  const dx = (px - 320) / 960;
  const dy = (180 - py) / 960;
  const {x, y, z} = part.position;
  const q = part.rotation;
  const vx = -2 * q.z * q.w;
  const vy = 1 - 2 * q.z * q.z;
  const shape = part.shape;
  if (shape.kind === "box") {
    const u = dx * (24 - z) - x, v = dy * (24 - z) - y;
    return Math.abs(vy * u - vx * v) * 2 <= shape.size.x &&
           Math.abs(vx * u + vy * v) * 2 <= shape.size.y;
  }
  const half = shape.kind === "capsule" ? shape.length / 2 : 0;
  const dd = 1 + dx * dx + dy * dy;
  const dv = dx * vx + dy * vy;
  const dp = dx * x + dy * y + 24 - z;
  const axis = (dp * dv / dd - vx * x - vy * y) / (1 - dv * dv / dd);
  const a = Math.max(-half, Math.min(half, axis));
  const depth = (dp + dv * a) / dd;
  const ex = x + vx * a - dx * depth, ey = y + vy * a - dy * depth;
  const ez = 24 - z - depth;
  return ex * ex + ey * ey + ez * ez <= shape.radius * shape.radius;
}

function obscured(w: World, x: number, y: number): boolean {
  for (const layer of marsh) {
    for (let j = 1; j < layer.length; j++) {
      const [x2, y2] = layer[j];
      if (x > x2) continue;
      const [x1, y1] = layer[j - 1];
      if (y >= y1 + (y2 - y1) * (x - x1) / (x2 - x1)) return true;
      break;
    }
  }
  for (const id of cattails) if (inView(w.body(id)!, x, y)) return true;
  return false;
}

function subject(w: World, x: number, y: number): number {
  if (obscured(w, x, y)) return -2;
  for (let b = species.length - 1; b >= 0; b--) {
    for (let k = 0; k < markings[b].length; k++) {
      if (inView(w.body(10 + 30 * b + k)!, x, y)) return b;
    }
  }
  return -1;
}

function portrait(w: World, b: number, show: boolean) {
  // Translate the tiny posed copy as one group so the checked-in species
  // is recognizable on the contact sheet even while the original is hidden.
  const plate = w.body(221 + b)!;
  const x = 164 + 164 * b;
  put(plate, show ? x : -60, 324);
  const copies = markings[b].length;
  for (let k = 0; k < copies; k++) {
    const part = w.body(100 + b * 30 + k)!;
    const z = part.position.z;
    const scale = (24 - z) / 960;
    const shift = (show ? 1 : -1) * (x + 65) * scale;
    part.place(part.position.x + shift, part.position.y, z);
  }
}

function finder(w: World, x: number, y: number, flash: boolean) {
  for (let j = 0; j < 4; j++) {
    const a = j % 2 === 0 ? -1 : 1, b = j < 2 ? -1 : 1;
    put(w.body(400 + j * 2)!, x + 10 * a, y + 14 * b);
    put(w.body(401 + j * 2)!, x + 14 * a, y + 10 * b);
    const left = flash ? 320 + a * 305 : -60;
    const top = 164.5 + b * 111.5;
    put(w.body(410 + j * 2)!, left - 9 * a, top);
    put(w.body(411 + j * 2)!, left, top - b * 10);
  }
}

function filmStrip(w: World, count: number) {
  for (let j = 0; j < 5; j++) {
    put(w.body(200 + j)!, j < count ? 567 + 13 * j : -60, 19);
  }
}

const promptBox = {x: 177, y: 7, width: 286, height: 25};
const messages = [
  "CLICK EACH BIRD ONCE", "CARDINAL ADDED!", "KINGFISHER ADDED!",
  "GOLDFINCH ADDED!", "ALREADY IN ALBUM!", "MISSED THE BIRD!", "REEDS IN THE WAY!",
  "WON! CLICK TO REPLAY", "LOST! CLICK TO RETRY"
];

rule("camera", w => {
  const p = w.player(1);
  let frame = w.value("frame");
  let film = w.value("film");
  let album = w.value("album");
  let notice = w.value("notice");
  let timer = Math.max(0, w.value("timer") - 1);
  let result = w.value("result");
  const x = p.value("pointer_x"), y = p.value("pointer_y");
  const active = p.held("pointer_inside") && y >= w.value("top") && y < w.value("bottom");
  if (result !== 0) {
    const again = w.button("replay", messages[result + 6], promptBox);
    if (!again && !p.pressed("retry")) {
      if (w.value("timer") > 0) w.set("timer", timer);
      if (timer === 54) finder(w, -60, -60, false);
      return;
    }
    for (let b = 0; b < species.length; b++) {
      if (w.value(species[b])) portrait(w, b, false);
      w.set(species[b], 0);
    }
    frame = -1;
    film = 5;
    album = 0;
    notice = 0;
    result = 0;
    timer = 0;
    w.report("playing");
    filmStrip(w, film);
  } else {
    if (active && (p.held("pointer_click") || p.pressed("expose"))) {
      const b = subject(w, x, y);
      film--;
      timer = 60;
      filmStrip(w, film);
      if (b < 0) {
        notice = b === -2 ? 6 : 5;
      } else if (w.value(species[b])) {
        notice = 4;
      } else {
        notice = b + 1;
        album++;
        portrait(w, b, true);
        w.set(species[b], 1);
      }
      if (album === 3) result = 1;
      else if (film === 0) result = 2;
      if (result) w.report(result === 1 ? "won" : "lost", album);
      w.sound(result === 1 ? "complete" : result === 2 ? "rewind" :
              notice <= 3 ? "saved" : "click");
    }
    if (result) w.button("replay", messages[result + 6], promptBox);
    else w.button("guide", messages[timer ? notice : 0], promptBox);
  }
  const aim = active && !result;
  finder(w, aim ? x : -60, aim ? y : -60, timer > 54);
  if (!result) fly(w, ++frame);
  w.set("frame", frame);
  w.set("timer", timer);
  w.set("film", film);
  w.set("album", album);
  w.set("notice", timer ? notice : 0);
  w.set("result", result);
});
