// Board coordinates are metres in the XY plane. All motion is at 60 Hz.
const MOUSE = 600;
const BOARD = 11;
const HOME = 500;
const PLATE = 562;
const LAMPS = [400, 420];
const FIXTURES = [280, 340, 540, 700];
const PACE = 0.06;

function clamp(v: number, lo: number, hi: number) {
  return Math.max(lo, Math.min(hi, v));
}

function aim(index: number, tick: number) {
  const phase = index === 0 ? 137 : 55;
  const period = index === 0 ? 312 : 360;
  return 0.75 * Math.sin((tick + phase) * 2 * Math.PI / period);
}

// The body of each lamp is the pivot. Its first strip defines the danger area.
// Compare the swept mouse with the moving rectangle in its local frame.
function patrol(w: World, i: number, clock: number, from: Vec3,
                x: number, y: number, radius: number) {
  const id = LAMPS[i];
  const pivot = w.body(id)!;
  const strip = w.body(id + 2)!.shape;
  if (strip.kind !== "box") return false;
  const length = strip.size.y;
  const width = strip.size.x;
  const sense = i === 0 ? 1 : -1;
  const base = pivot.position;
  const end = aim(i, clock);
  const c = Math.cos(end);
  const s = Math.sin(end);
  const distances = [length / 2, length / 2, 0.33, 0.605, 0.724];
  for (let part = 0; part < distances.length; ++part) {
    const b = w.body(id + part + 2)!;
    const d = distances[part] * sense;
    b.place(base.x + s * d, base.y - c * d, b.position.z);
    b.turn(0, 0, Math.sin(end / 2), Math.cos(end / 2));
  }
  // With eight intervals, relative travel to the nearest sample is under
  // 0.009 m. Include that margin so even a grazing pass is tested.
  const limit = radius + 0.009;
  for (let j = 0; j <= 8; ++j) {
    const t = j / 8;
    const a = aim(i, Math.max(0, clock - 1 + t));
    const dx = (from.x + (x - from.x) * t - base.x) * sense;
    const dy = (from.y + (y - from.y) * t - base.y) * sense;
    const along = dx * Math.sin(a) - dy * Math.cos(a);
    const across = dx * Math.cos(a) + dy * Math.sin(a);
    const gap = Math.max(0, Math.abs(across) - width / 2);
    const tip = along - clamp(along, 0, length);
    if (gap * gap + tip * tip <= limit * limit) return true;
  }
  return false;
}

function drawMouse(w: World, x: number, y: number, heading: number,
                   clock: number, took: boolean) {
  const c = Math.cos(heading);
  const s = Math.sin(heading);
  function piece(id: number, forward: number, side: number, a: number = 0) {
    const b = w.body(id)!;
    b.place(x + c * forward - s * side, y + s * forward + c * side, b.position.z);
    if (b.shape.kind === "box")
      b.turn(0, 0, Math.sin((heading + a) / 2), Math.cos((heading + a) / 2));
  }
  piece(MOUSE, 0, 0);
  for (let i = 0; i < 2; ++i) {
    const side = i === 0 ? -1 : 1;
    piece(601 + i, -0.127, side * 0.243);
    piece(603 + i, -0.127, side * 0.243);
    piece(605 + i, 0.102, side * 0.126);
  }
  piece(607, 0.27, 0);
  const flick = Math.sin(clock * 0.15);
  piece(608, -0.398, 0.053 + flick * 0.03, -0.31 - flick * 0.165);
  piece(609, -0.656, 0.039 + flick * 0.093, 0.57 - flick * 0.33);
  if (took) {
    piece(610, -0.25, 0, 0.2);
    piece(611, -0.25, -0.012);
  } else {
    w.body(610)!.place(0, 20, 0.724);
    w.body(611)!.place(0, 20, 0.785);
  }
}

function showCheese(w: World, took: boolean) {
  const p = w.body(PLATE)!.position;
  const xs = [0,-0.088,-0.195,-0.334,-0.326,0.16,-0.286];
  const ys = [-0.218,0.015,0.214,0.375,0.188,-0.138,-0.199];
  for (let i = 0; i < xs.length; ++i) {
    const b = w.body(570 + i)!;
    b.place(p.x + xs[i], (took ? 20 : p.y) + ys[i], b.position.z);
  }
}

function banner(w: World, state: string, took: boolean) {
  const text = state === "won" ? "HOME SAFE!  CLICK TO PLAY AGAIN" :
               state === "lost" ? "CAUGHT!  CLICK TO RETRY" :
               took ? "CHEESE TAKEN!  GET BACK HOME" :
                      "DODGE LIGHT / STEAL THE CHEESE";
  return w.button("banner",text,{x:120, y:327, width:400, height:26});
}

rule("midnight", w => {
  const p = w.player(1);
  const mouse = w.body(MOUSE)!;
  const board = w.body(BOARD)!;
  const arch = w.body(HOME)!.position;
  const home = {x: arch.x, y: arch.y + 0.1, z: mouse.position.z};
  const plate = w.body(PLATE)!.position;
  if (mouse.shape.kind !== "ball" || board.shape.kind !== "box") return;
  const r = mouse.shape.radius;
  const past = w.outcome?.result;
  let reset = p.pressed("retry");
  let clicked = false;
  let took = w.value("cheese") === 1;
  if (past === "won" || past === "lost") {
    if (!reset) {
      clicked = banner(w,past,took);
      if (!clicked) return;
      reset = true;
    }
  }
  const clock = reset ? 0 : w.value("clock") + 1;
  const dx = Number(p.held("right")) - Number(p.held("left"));
  const dy = Number(p.held("up")) - Number(p.held("down"));
  const stride = PACE / Math.max(1, Math.sqrt(dx * dx + dy * dy));
  const heading = reset ? 0 : (dx || dy) ? Math.atan2(dy,dx) : w.value("heading");
  const old = reset ? home : mouse.position;
  const bx = board.shape.size.x / 2 - r - 0.18;
  const by = board.shape.size.y / 2 - r - 0.22;
  let x = reset ? old.x : clamp(old.x + dx * stride, -bx, bx);
  let y = reset ? old.y : clamp(old.y + dy * stride, -by, by);
  // Slide along either bread counter, so holding a diagonal at the lip
  // keeps the mouse in the lane while the lamp swings away.
  for (const id of FIXTURES) {
    const counter = w.body(id)!;
    if (counter.shape.kind !== "box") continue;
    const q = counter.position;
    const a = counter.shape.size.x / 2 + r;
    const b = counter.shape.size.y / 2 + r;
    if (Math.abs(old.y - q.y) < b - 0.00001 && Math.abs(x - q.x) < a)
      x = q.x + (old.x < q.x ? -a : a);
    if (Math.abs(x - q.x) < a - 0.00001 && Math.abs(y - q.y) < b)
      y = q.y + (old.y < q.y ? -b : b);
  }
  let caught = 0;
  for (let i = 0; i < LAMPS.length; ++i) {
    if (patrol(w,i,clock,old,x,y,r)) caught = i + 1;
  }
  let state = "playing";
  if (reset) {
    took = false;
    showCheese(w,false);
    w.report("playing");
  } else if (caught) {
    state = "lost";
    w.effect("sparks",{x,y,z:0.68},{x:0,y:0,z:1});
    w.report(state,0);
  } else if (!took && Math.hypot(x - plate.x, y - plate.y) <= 0.68) {
    took = true;
    showCheese(w,true);
    w.effect("sparks",{x,y,z:0.6},{x:0,y:1,z:0});
  } else if (took && Math.hypot(x - home.x, y - home.y) <= 0.66) {
    state = "won";
    w.effect("sparks",{x:home.x,y:home.y,z:0.72});
    w.report(state,1);
  }
  drawMouse(w,x,y,heading,clock,took);
  w.set("clock",clock);
  w.set("heading",heading);
  w.set("cheese",took ? 1 : 0);
  w.set("caught",caught);
  if (!clicked) banner(w,state,took);
});
