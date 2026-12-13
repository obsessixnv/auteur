// Steer the lantern through the drawing plane. The steering filter includes
// inertia, so releasing a key lets the lamp coast a little in the draft.
function strikesRock(w: World, x: number, y: number, radius: number): boolean {
  for (let id = 100; id <= 115; id++) {
    const rock = w.body(id);
    if (!rock || rock.shape.kind !== "box") continue;
    const dx = x - rock.position.x;
    const dy = y - rock.position.y;
    const q = rock.rotation;
    const cos = 1 - 2 * q.z * q.z;
    const sin = 2 * q.z * q.w;
    const u = Math.max(0, Math.abs(dx * cos + dy * sin) - rock.shape.size.x / 2);
    const v = Math.max(0, Math.abs(dy * cos - dx * sin) - rock.shape.size.y / 2);
    if (u * u + v * v <= radius * radius) return true;
  }
  return false;
}

function movePiece(w: World, id: number, dx: number, dy: number): void {
  const part = w.body(id);
  if (!part) return;
  const p = part.position;
  part.place(p.x + dx, p.y + dy, p.z);
}

// A small moving target keeps hovering pilots engaged. Each wing pivots
// independently of the light's much slower vertical bob.
function flutter(w: World, id: number, index: number, t: number): void {
  const phase = t / 24 + index * 2;
  const bob = w.value("bob") * (Math.sin(phase) - Math.sin(phase - 1 / 24));
  if (t > 0) for (let i = 0; i <= 8; i++) movePiece(w, id + i, 0, bob);
  for (let i = 1; i <= 2; i++) {
    const wing = w.body(id + i);
    if (!wing) continue;
    const half = (i === 1 ? 1 : -1) * (0.32 + 0.21 * Math.sin(w.tick * 0.6 + index));
    wing.turn(0, 0, Math.sin(half), Math.cos(half));
  }
}

// The gust vane points toward the next push even when the wind is slack.
function vane(w: World, strength: number): void {
  const shaft = w.body(670);
  if (!shaft || shaft.shape.kind !== "box") return;
  const direction = strength >= 0 ? 1 : -1;
  for (let i = 0; i < 2; i++) {
    const tip = w.body(671 + i);
    if (!tip) continue;
    const p = tip.position;
    tip.place(p.x, shaft.position.y + direction * shaft.shape.size.y / 3, p.z);
    const a = (i === 0 ? 1 : -1) * direction * Math.PI / 8;
    tip.turn(0, 0, Math.sin(a), Math.cos(a));
  }
  for (let k = 0; k < 3; k++) {
    const bar = w.body(673 + k);
    if (!bar) continue;
    const p = bar.position;
    const on = Math.abs(strength) > (k + 0.4) / 3;
    bar.place(p.x, p.y, on ? shaft.position.z : -1);
  }
}

function finish(w: World, won: boolean, caught: number, impact: boolean): void {
  if (!won) {
    for (const id of [300, 309, 310, 311]) w.remove(id);
  }
  if (impact) w.set("impact", 1);
  const camera = w.view(1);
  if (camera) {
    const y = w.value("end_pan") * (won ? 1 : -1);
    camera.look({x: 0, y, z: camera.position.z}, {x: 0, y, z: 0});
  }
  w.report(won ? "won" : "lost", caught);
}

rule("flight", w => {
  const lamp = w.body(300);
  if (!lamp || lamp.shape.kind !== "ball" || w.outcome) return;
  const pilot = w.player(1);
  const horizontal = Number(pilot.held("right")) - Number(pilot.held("left"));
  const vertical = Number(pilot.held("up")) - Number(pilot.held("down"));
  const age = w.value("elapsed");
  if (age === 0 && !horizontal && !vertical) {
    for (let i = 0; i < 3; i++) flutter(w, 400 + 10 * i, i, 0);
    vane(w, 0);
    return;
  }
  const t = age + 1;
  const phase = 2 * Math.PI * t / w.value("period");
  const wind = w.value("wind") * Math.sin(phase);
  vane(w, Math.sin(phase));
  const response = w.value("response");
  const speed = w.value("speed");
  const vx = w.value("vx") * (1 - response) + speed * horizontal * response;
  const vy = w.value("vy") * (1 - response) + (speed * vertical + wind) * response;
  const x = lamp.position.x + vx / 60;
  const y = lamp.position.y + vy / 60;
  w.set("elapsed", t);
  w.set("vx", vx);
  w.set("vy", vy);
  const seconds = Math.ceil((w.value("burn") - t) / 60);
  w.set("seconds", seconds);
  if (seconds < w.value("seconds")) w.remove(640 + seconds);
  let caught = w.value("flies");
  const hit = strikesRock(w, x, y, lamp.shape.radius);
  if (hit || seconds <= 0) return finish(w, false, caught, hit);

  for (let i = 300; i <= 312; i++) movePiece(w, i, vx / 60, vy / 60);
  for (let i = 500; i < 510; i++) movePiece(w, i, 0, wind / 114);
  for (let f = 0; f < 3; f++) {
    const id = 400 + 10 * f;
    const light = w.body(id);
    if (!light) continue;
    const dx = light.position.x - x;
    const dy = light.position.y - y;
    const reach = w.value("reach");
    if (dx * dx + dy * dy <= reach * reach) {
      caught++;
      for (let k = 0; k <= 8; k++) w.remove(id + k);
    } else {
      flutter(w, id, f, t);
    }
  }
  w.set("flies", caught);
  if (caught === 3) finish(w, true, caught, false);
});
