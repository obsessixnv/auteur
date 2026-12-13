// Moth 07. The pilot controls the direction of the thrust vector and its duration.
function movePart(w: World, id: number, x: number, y: number, z: number, angle: number) {
  const part = w.body(id);
  if (!part) return;
  part.place(x, y, z);
  part.turn(0, 0, Math.sin(angle / 2), Math.cos(angle / 2));
}

function pose(w: World, x: number, y: number, bank: number, flame: boolean) {
  const a = -bank * Math.PI / 180;
  const c = Math.cos(a), s = Math.sin(a);
  for (const [id, u, v, z, trim] of MODULE) {
    movePart(w, id, x + c * u - s * v, y + s * u + c * v, z, a + trim * Math.PI / 180);
  }
  for (let j = 0; j < 3; j++) {
    const gap = j === 0 ? 1 : j === 1 ? .9 : 1.36 + .10 * Math.sin(w.tick * 1.71);
    movePart(w, 50 + j, x + s * gap, flame ? y - c * gap : -60, j === 1 ? .32 : .15 - j * .073, a);
  }
}

// Project the outer lower corners of both skids into world space.
// At the permitted angles the outboard skid is always the lowest point on the craft.
function skids(w: World, bank: number) {
  const shoe = w.body(32);
  if (!shoe || shoe.shape.kind !== "box") throw new Error("Missing landing gear");
  const span = MODULE[2][1] + shoe.shape.size.x / 2;
  const length = -MODULE[2][2] + shoe.shape.size.y / 2;
  const a = bank * Math.PI / 180;
  const c = Math.cos(a), s = Math.sin(a);
  return { depth: length * c + span * Math.abs(s), shift: -length * s, radius: span * c };
}

function instruments(w: World, bank: number, dx: number, dy: number, h: number, fuel: number) {
  w.set("bank", bank);
  w.set("dx", dx);
  w.set("dy", dy);
  w.set("height", Math.max(0, h));
  w.set("drift", dx);
  w.set("drop", -dy);
  w.set("fuel", fuel);
  w.set("seconds", fuel / 60);
  const flags = [Math.abs(bank) <= w.value("max_tilt"), Math.abs(dx) <= w.value("max_drift"),
    -dy <= w.value("max_drop")];
  for (let i = 0; i < 3; i++) {
    const backing = w.body(503 + i);
    const indicator = w.body(522 + i);
    if (!backing || !indicator) continue;
    const show = i === 2 ? !flags[i] : flags[i];
    indicator.place(indicator.position.x, show ? backing.position.y : -60, indicator.position.z);
  }
  const baseline = w.body(510);
  if (baseline && baseline.shape.kind === "box") {
    const y = baseline.position.y - baseline.shape.size.y / 2 - .165;
    for (let i = 0; i < 12; i++) {
      const pip = w.body(550 + i);
      if (pip) pip.place(pip.position.x, fuel * 12 > i * w.value("capacity") ? y : -60, pip.position.z);
    }
  }
}

function announce(w: World, message: string, y: number) {
  const width = 24 + message.length * 12;
  return w.button("mission", message, { x: (640 - width) / 2, y, width, height: 32 });
}

function ending(w: World, reason: number, score: number) {
  const messages = ["TOUCHDOWN", "MISSED PAD", "TILTED", "SIDEWAYS IMPACT", "HARD LANDING", "OUT OF RANGE"];
  const message = reason === 0 ? "TOUCHDOWN   +" + score : messages[reason];
  return announce(w, message + "    /    R TO RETRY", 156);
}

rule("flight", w => {
  const hull = w.body(30);
  const pad = w.body(11);
  if (!hull || !pad || pad.shape.kind !== "box") return;
  const top = pad.position.y + pad.shape.size.y / 2;
  const p = w.player(1);
  const ended = w.outcome?.result === "won" || w.outcome?.result === "lost";
  const reset = p.pressed("reset") || (ended && ending(w, w.value("reason"), w.outcome?.score || 0));
  if (reset) {
    const x = w.value("launch_x"), y = w.value("launch_y"), angle = w.value("launch_bank");
    instruments(w, angle, w.value("launch_dx"), w.value("launch_dy"), y - skids(w, angle).depth - top, w.value("capacity"));
    pose(w, x, y, angle, false);
    w.set("released", 0);
    w.set("burning", 0);
    w.set("reason", 0);
    w.report("playing");
    return;
  }
  if (ended) return;
  if (!w.value("released")) {
    if (!p.pressed("launch") && !announce(w, "ENTER TO DROP   /   LAND WITH 3 GREEN LIGHTS", 153)) {
      w.set("height", hull.position.y - skids(w, w.value("bank")).depth - top);
      return;
    }
    w.set("released", 1);
  }

  const dt = 1 / 60;
  const steer = Number(p.held("right")) - Number(p.held("left"));
  const limit = w.value("max_bank");
  const bank = Math.max(-limit, Math.min(limit, w.value("bank") + steer * w.value("steer_rate") * dt));
  const burn = p.held("burn") && w.value("fuel") > 0;
  const fuel = w.value("fuel") - Number(burn);
  const a = bank * Math.PI / 180;
  const power = burn ? w.value("power") : 0;
  const dx = w.value("dx") + dt * power * Math.sin(a);
  const dy = w.value("dy") + dt * (power * Math.cos(a) - w.value("gravity"));
  let x = hull.position.x + dx * dt;
  let y = hull.position.y + dy * dt;
  const gear = skids(w, bank);
  const surface = top + gear.depth;
  const height = y - surface;
  const outside = x < w.value("left_wall") || x > w.value("right_wall") || y > w.value("ceiling");
  const contact = height <= 0;
  if (contact) {
    // Interpolate the impact so even a fast crossing is judged at the surface.
    const before = hull.position.y - top - skids(w, w.value("bank")).depth;
    const fraction = Math.max(0, Math.min(1, before / (before - height)));
    x = hull.position.x + dx * dt * fraction;
    y = surface;
  }
  const done = contact || outside;
  instruments(w, bank, dx, dy, height, fuel);
  pose(w, x, y, bank, burn && !done);
  w.set("burning", Number(burn && !done));
  if (done) {
    const miss = Math.abs(x + gear.shift - pad.position.x) + gear.radius > pad.shape.size.x / 2;
    const reason = outside ? 5 : miss ? 1 : Math.abs(bank) > w.value("max_tilt") ? 2 :
      Math.abs(dx) > w.value("max_drift") ? 3 : -dy > w.value("max_drop") ? 4 : 0;
    w.set("reason", reason);
    const score = reason ? 0 : 100 + fuel;
    w.report(reason ? "lost" : "won", score);
    ending(w, reason, score);
    if (contact) {
      w.effect("dust", { x: x + gear.shift, y: top, z: .7 });
      if (reason) w.effect("sparks", { x, y: y - .4, z: .8 });
    }
    return;
  }

  const decel = w.value("power") * Math.cos(a) - w.value("gravity");
  const brake = dy * dy / (2 * decel) - dy * w.value("reaction_time");
  if (fuel === 0) announce(w, "TANK EMPTY", 53);
  else if (dy < -w.value("max_drop") && !burn && height < brake) announce(w, "BURN", 53);
  else if (burn && Math.abs(bank) > w.value("max_tilt")) {
    // Include the remaining sideways impulse during a turn back to vertical.
    const rate = w.value("steer_rate") * Math.PI / 180;
    const turnImpulse = power * (1 - Math.cos(a)) / rate;
    const lead = power * Math.abs(Math.sin(a)) * w.value("reaction_time") * .7;
    if (-Math.sign(bank) * dx < turnImpulse + lead) {
      announce(w, bank < 0 ? "D  LEVEL" : "A  LEVEL", 53);
    }
  }
  if (burn && height < 1.2 && w.tick % 12 === 0) {
    w.effect("dust", { x: x + gear.shift, y: top, z: .5 });
  }
});
