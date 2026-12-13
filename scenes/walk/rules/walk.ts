// Short rocking steps with the original rigid legs and flat soles.
// Position and rotation are sensors. Only velocities go to the solver.
// No support or motor on the loose handle. The director's grip carries it.

function ease(s: number): number {
  const x = Math.max(0, Math.min(1, s));
  return x * x * (3 - 2 * x);
}

// One 60 Hz servo update. The quaternion error in world coordinates has
// vector part sin(angle/2) * axis. Use the short arc and a small-angle
// velocity. Gravity, joint reactions and floor contacts still act in Avian.
function drive(b: Body, x: number, y: number, z: number, target: Quat): void {
  const p = b.position, q = b.rotation;
  const { x: a, y: c, z: d, w: r } = target;
  const factor = q.x*a + q.y*c + q.z*d + q.w*r < 0 ? -120 : 120;
  b.stop();
  b.push(60 * (x - p.x), 60 * (y - p.y), 60 * (z - p.z));
  b.spin(
    factor * (a*q.w - r*q.x - c*q.z + d*q.y),
    factor * (c*q.w - r*q.y - d*q.x + a*q.z),
    factor * (d*q.w - r*q.z - a*q.y + c*q.x)
  );
}

rule("walk", w => {
  const left = w.body(15), right = w.body(16);
  if (!left || !right || left.shape.kind !== "box") throw new Error("flat soles required");
  const { x: width, y: length, z: depth } = left.shape.size;
  const spacing = w.value("hip");
  const rest = w.value("rest"), slow = w.value("transfer");
  const up = slow + w.value("rise"), swing = w.value("swing");
  const period = 2 * (rest + up) + swing;
  const tick = Math.min(w.tick + 1, period * w.value("steps"));
  const i = Math.min(Math.floor(tick / period), w.value("steps") - 1);
  const t = tick - i * period;
  const stance = i % 2 === 0 ? 1 : -1;
  // Slow around contact. The other foot must clear the floor before it
  // advances. Use the reverse path when returning to double support.
  const shift = Math.min(t, period - t) - rest;
  const tilt = w.value("transfer_angle") * ease(shift / slow)
    + (w.value("roll") - w.value("transfer_angle")) * ease((shift - slow) / (up - slow));
  const roll = -stance * tilt;
  const c = Math.cos(roll), s = Math.sin(roll);
  const angle = w.value("pitch");
  const progress = ease((t - rest - up) / swing);
  const pitch = angle * (i === 0 ? progress : 2 * progress - 1);

  // The planted sole's centre stays over the same point on the floor.
  // Its lowest corner, rather than its centre, carries the load as it rocks.
  const drop = Math.cos(pitch) * length;
  const sole = (Math.abs(s)*width + Math.abs(c*Math.sin(pitch))*depth) / 2;
  const hx = stance * spacing * (1 - c) - s * drop;
  const hy = sole - s * stance * spacing + c * drop;
  const hz = length * (2 * i * Math.sin(angle) + Math.sin(pitch));

  const cr = Math.cos(roll / 2), sr = Math.sin(roll / 2);
  for (const leg of [left, right]) {
    const side = leg === left ? -1 : 1;
    const theta = side * stance * pitch;
    const ct = Math.cos(theta / 2), st = Math.sin(theta / 2);
    drive(leg, hx + c * side * spacing + s * drop / 2,
      hy + s * side * spacing - c * drop / 2, hz - length * Math.sin(theta) / 2,
      { x: cr * st, y: sr * st, z: sr * ct, w: cr * ct });
  }

  // Local offsets come from the standing rig. Stabilise the trunk,
  // head and arms. Body 17 has only the director's physical grip.
  for (const id of [10, 11, 12, 13, 14]) {
    const part = w.body(id);
    if (!part) throw new Error("missing limb " + id);
    const x = w.value("x_" + id), y = w.value("y_" + id);
    drive(part, hx + c*x - s*y, hy + s*x + c*y, hz + w.value("z_" + id),
      { x: 0, y: 0, z: sr, w: cr });
  }
  w.set("landed", Math.floor(tick / period));
});
