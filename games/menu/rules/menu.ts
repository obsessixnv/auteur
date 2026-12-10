// Menu: three switches and a cursor.
//
// Input: y = 1 moves the cursor up a row, y = -1 down a row; x = 1 turns the
// switch of the cursor's row on, x = -1 turns it off. One record is one
// action. Input that arrives while a piece is moving is ignored, and so is an
// action that has nowhere to go (up from the top row, on when already on).

const CURSOR = 10;
const KNOBS = [11, 12, 13]; // rows from the top: y = 2, 1, 0
const SPEED = 3; // metres per second
const STEP = SPEED / 60;

const moving = (b: Body) => Math.abs(b.velocity.x) + Math.abs(b.velocity.y) > 1e-6;

// Stops a moving piece on the next cell centre ahead of it (a cell is 1 m).
//
// A piece that is exactly on a centre and has a velocity is either starting or
// arriving, and a rule has no memory to tell which. So the two are given
// different speeds: a piece starts at SPEED and arrives at half of it, by
// taking the last step in two ticks. (A piece that was asleep does not move in
// the tick it is pushed, so "it has left the centre" cannot be used either.)
function arrive(b: Body): void {
  for (const axis of ["x", "y"] as const) {
    const v = b.velocity[axis];
    if (Math.abs(v) <= 1e-6) continue;
    const p = b.position[axis];
    const ahead = v > 0 ? Math.ceil(p - 1e-4) : Math.floor(p + 1e-4);
    const left = ahead - p; // signed distance to the centre
    let push = 0;
    if (Math.abs(left) < 1e-5) {
      if (Math.abs(v) < SPEED * 0.75) push = -v; // arriving: stop
    } else if (Math.abs(left) < STEP * 0.75) push = left * 60 - v; // land on it next tick
    else if (Math.abs(left) < STEP * 1.5) push = left * 30 - v; // half speed
    if (push !== 0) b.push(axis === "x" ? push : 0, axis === "y" ? push : 0, 0);
  }
}

rule("menu", (world) => {
  const cursor = world.body(CURSOR);
  if (!cursor) return;
  const pieces = [cursor];
  for (const id of KNOBS) {
    const knob = world.body(id);
    if (!knob) return;
    pieces.push(knob);
  }
  if (pieces.some(moving)) {
    pieces.forEach(arrive);
    return;
  }
  const { x, y } = world.input;
  if (Math.abs(x) + Math.abs(y) !== 1) return;
  const row = 2 - Math.round(cursor.position.y); // 0 is the top row
  if (y !== 0) {
    const to = row - y;
    if (to >= 0 && to < KNOBS.length) cursor.push(0, y * SPEED, 0);
    return;
  }
  const knob = pieces[1 + row]!;
  const on = Math.round(knob.position.x) === 1;
  if ((x === 1 && !on) || (x === -1 && on)) knob.push(x * SPEED, 0, 0);
});
