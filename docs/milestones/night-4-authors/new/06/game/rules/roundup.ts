// Clover Run. Movement is in the XZ plane and velocities are metres per second.
function limit(v: number, lo: number, hi: number) {
  return Math.max(lo, Math.min(hi, v));
}

function resetMeadow(w: World) {
  pose(w, 100, 4.96, 3.29, 0, -1, 0);
  pose(w, 200, -2.9, -1.38, 1, 0, 0);
  pose(w, 210, .1, 2.16, 1, 0, 0);
  pose(w, 220, 3.13, -1.02, 1, 0, 0);
  for (const key of ["slot0","slot1","slot2","bark","home","escaped","elapsed"]) w.set(key, 0);
  w.set("ready", 1);
  w.set("sunset", w.value("round_time"));
  ripple(w, 0, 0, 0);
  sun(w, 0);
  w.report("playing");
}

const replayBox = {x: 80, y: 327, width: 480, height: 28};

function hintSign(w: World, elapsed: number, creep: boolean, cooldown: number) {
  const tip = elapsed < 215 ? "ARROWS MOVE   /   HERD LEFT   /   AVOID RED GAP" :
    (creep ? "CREEPING" : "WASD MOVE") + (cooldown ? "   /   BARK RESTING" : "   /   SPACE BARK") + "   /   SHIFT CREEP";
  w.button("hint", tip, {x: 18, y: 328, width: 604, height: 26});
}

function resultSign(w: World, won: boolean, escaped: boolean) {
  const title = won ? "ALL THREE HOME!" : escaped ? "SHEEP ESCAPED!" : "SUNSET! TIME UP";
  w.button("replay", title + "   /   ENTER TO REPLAY", replayBox);
}

function walkHome(w: World, i: number, stall: number) {
  const id = 200 + 10*i;
  const p = w.body(id)!.position;
  const bed = w.body(39 + stall)!.position;
  const ex = bed.x - p.x, ez = bed.z - p.z;
  const far = Math.hypot(ex, ez);
  const speed = Math.min(1, .049 / Math.max(.001, far));
  pose(w, id, p.x + speed*ex, p.z + speed*ez, far < .05 ? 1 : ex, far < .05 ? 0 : ez, 0);
}

rule("roundup", w => {
  const keys = w.player(1);
  if (w.outcome && w.outcome.result !== "playing") {
    // Decide the next screen before drawing, including on the restart tick.
    const px = keys.value("pointer_x") - replayBox.x, py = keys.value("pointer_y") - replayBox.y;
    const clicked = keys.held("pointer_click") && keys.held("pointer_inside") &&
      px >= 0 && px < replayBox.width && py >= 0 && py < replayBox.height;
    if (clicked || keys.pressed("retry")) {
      resetMeadow(w);
      hintSign(w, 0, false, 0);
    } else {
      resultSign(w, w.outcome.result === "won", w.value("escaped") === 1);
      // Let the last sheep reach its hay even after the clock stops.
      for (let i=0; i<3; i++) {
        const stall = w.value("slot" + i);
        const id = 200 + 10*i;
        const p = w.body(id)!.position;
        if (stall) walkHome(w, i, stall);
        else if (p.x > w.body(14)!.position.x && p.x < w.body(14)!.position.x + 1.65) {
          pose(w, id, p.x + .042, p.z * .945, 1, 0, 0);
        }
      }
      if (w.value("bark") >= 64) ripple(w, 0, 0, 0);
    }
    return;
  }
  const elapsed = w.value("elapsed") + 1;
  const duration = w.value("round_time") * 60;
  const left = Math.max(0, Math.ceil((duration - elapsed)/60));
  w.set("elapsed", elapsed);
  w.set("sunset", left);
  sun(w, elapsed / duration);

  const west = w.body(12)!.position.x;
  const east = w.body(14)!.position.x;
  const north = w.body(10)!.position.z;
  const south = w.body(11)!.position.z;
  const shape = w.body(200)!.shape;
  const radius = shape.kind === "ball" ? shape.radius : 0;
  const gate = w.body(13)!.position.z - radius;
  const hole = w.body(15)!.position.z - radius;
  const dog = w.body(100)!.position;
  const creep = keys.held("creep");
  const dx = Number(keys.held("right")) - Number(keys.held("left"));
  const dz = Number(keys.held("down")) - Number(keys.held("up"));
  const step = w.value("pace") * (creep ? .55 : 1) / (60 * Math.max(1, Math.hypot(dx,dz)));
  const x = limit(dog.x + dx*step, west + .21, east - .13);
  const z = limit(dog.z + dz*step, north + .21, south - .21);
  const running = Math.abs(dx) + Math.abs(dz) > 0;
  pose(w, 100, x, z, dx, dz, running && !creep ? .079*Math.abs(Math.sin(.33*elapsed)) : 0);

  const bark = w.value("bark");
  const woof = keys.pressed("bark") && bark === 0;
  const cooldown = woof ? 87 : Math.max(0, bark - 1);
  const loud = cooldown > 50;
  if (woof) w.sound("woof");
  w.set("bark", cooldown);
  w.set("ready", Number(cooldown === 0));
  const reach = w.value(loud ? "loud" : "reach");
  if (cooldown >= 64) ripple(w, x, z, (88 - cooldown)*reach/24);
  else if (cooldown === 63) ripple(w, 0, 0, 0);

  let home = w.value("home");
  let escaped = false;
  const stalls = [w.value("slot0"), w.value("slot1"), w.value("slot2")];
  const flock = [w.body(200)!.position, w.body(210)!.position, w.body(220)!.position];
  for (let i=0; i<3; i++) {
    const id = 200 + 10*i;
    const p = flock[i];
    if (stalls[i]) {
      walkHome(w, i, stalls[i]);
      continue;
    }

    // Grazing loops, with lush grass beyond the broken rails tempting strays.
    const t = elapsed / 60;
    const danger = limit((p.x - 3) / 4, 0, 1);
    const drift = w.value("drift");
    let vx = drift * (.43 + .86*Math.cos(1.13*t + 1.94*i) + danger);
    let vz = drift * Math.sin(.94*t + 2.46*i) - .31*danger*p.z;
    const ax = p.x - x, az = p.z - z;
    const distance = Math.max(.01, Math.hypot(ax,az));
    const pressure = creep && !loud ? 0 : limit((reach - distance) / 1.22, 0, 1);
    const speed = w.value("flee") * (loud ? 1.27 : 1);
    vx += pressure * (speed*ax / distance - vx);
    vz += pressure * (.8*speed*az / distance - vz);

    // Keep a little space around each fleece and follow nearby flock mates.
    for (let j=0; j<3; j++) {
      if (j === i || stalls[j]) continue;
      const sx = flock[j].x - p.x, sz = flock[j].z - p.z;
      const gap = Math.max(.01, Math.hypot(sx,sz));
      const pull = gap < 1.23 ? -5.8*(1.23-gap) : gap < 4.2 ? .069*(gap-1.23) : 0;
      vx += pull*sx/gap;
      vz += pull*sz/gap;
    }

    // Sheep turn away from rails and slide along the entrance towards the hay.
    const funnel = limit((west + 2.36 - p.x) / 1.57, 0, 1);
    vz -= funnel * 1.57 * p.z;
    if (funnel > .5 && Math.abs(p.z) < gate) vx -= .73*funnel;
    vz += 2.15 * (Math.max(0,north + 1.42 - p.z) - Math.max(0,p.z - south + 1.42));
    const scale = Math.min(1, speed / Math.max(.01,Math.hypot(vx,vz))) / 60;
    const nz = limit(p.z + vz*scale, north + radius, south - radius);
    let nx = p.x + vx*scale;
    if (Math.abs(nz) >= gate) nx = Math.max(nx, west + radius);
    if (Math.abs(nz) >= hole) nx = Math.min(nx, east - radius);

    if (nx < west) {
      let best = 0, cost = 100;
      for (let s=1; s<=3; s++) {
        const d = Math.abs(nz - w.body(39+s)!.position.z);
        if (!stalls.includes(s) && d < cost) { best = s; cost = d; }
      }
      stalls[i] = best;
      w.set("slot" + i, best);
      home++;
      w.effect("sparks", {x: west, y: .55, z: nz});
      if (home < 3) w.sound("bell");
    }
    if (nx > east + radius) escaped = true;
    pose(w, id, nx, nz, nx-p.x, nz-p.z, .093*pressure*Math.abs(Math.sin(.37*elapsed+i)));
  }

  w.set("home", home);
  w.set("escaped", Number(escaped));
  if (home === 3 || escaped || elapsed >= duration) {
    const won = home === 3;
    w.report(won ? "won" : "lost", 100*home + (won ? left : 0));
    resultSign(w, won, escaped);
    w.sound(won ? "chorus" : "down");
  } else {
    hintSign(w, elapsed, creep, cooldown);
  }
});
