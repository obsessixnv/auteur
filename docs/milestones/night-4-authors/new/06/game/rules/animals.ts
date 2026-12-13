// The animals use local coordinates along their right side and their nose.
function pose(w: World, base: number, x: number, z: number, dx: number, dz: number, bounce: number) {
  const pos = w.body(base)!.position;
  const face = w.body(base + (base === 100 ? 2 : 1))!.position;
  if (Math.hypot(dx, dz) < .0001) {
    dx = face.x - pos.x;
    dz = face.z - pos.z;
  }
  const len = Math.hypot(dx, dz) || 1;
  dx /= len;
  dz /= len;
  function pin(id: number, side: number, y: number, front: number) {
    w.body(base + id)!.place(x - dz * side + dx * front, y + bounce, z + dx * side + dz * front);
  }
  if (base === 100) {
    pin(0, 0, .48, 0);
    pin(1, 0, .59, .19);
    pin(2, 0, .69, .421);
    pin(3, 0, .743, .585);
    pin(4, 0, .78, .755);
    pin(5, -.27, .856, .452);
    pin(6, .27, .856, .452);
    pin(7, -.23, .237, -.21);
    pin(8, .23, .237, -.21);
    const wag = .18 * Math.sin(w.tick * .4);
    pin(9, wag * .45, .648, -.394);
    pin(10, wag, .77, -.631);
    pin(11, 0, .887, .116);
    const angle = Math.atan2(-dx, -dz) / 2;
    w.body(111)!.turn(0, Math.sin(angle), 0, Math.cos(angle));
    return;
  }
  pin(0, 0, .483, 0);
  pin(1, 0, .542, .373);
  pin(2, -.205, .638, .355);
  pin(3, .205, .638, .355);
  pin(4, -.23, .597, -.066);
  pin(5, .23, .597, -.066);
  pin(6, -.166, .193, -.236);
  pin(7, .166, .193, -.236);
  pin(8, 0, .475, -.381);
  pin(9, 0, .757, .416);
}

function ripple(w: World, x: number, z: number, radius: number) {
  for (let i = 0; i < 15; ++i) {
    const a = i * (2 * Math.PI / 15);
    w.body(300+i)!.place(x + radius*Math.cos(a), radius ? .35 : -3, z + radius*Math.sin(a));
  }
}

function sun(w: World, time: number) {
  w.body(25)!.place(3.018, 1.377 - .58*time*time, -5.85 + .16*time);
}
