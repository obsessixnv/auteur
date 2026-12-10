// Grid: one cell per turn.
//
// A turn is an input record that arrives while the token is at rest:
// x = -1 or 1 moves along x, z = -1 or 1 moves along z. Input that arrives
// while a piece is moving is not a turn and is ignored. A move into a wall or
// off the board is refused and is not a turn.
//
// A rule keeps no state. Where a moving piece is going is read from the world:
// it is the next cell centre in the direction it moves.

const CELL = 1; // metres
const SPEED = 3; // metres per second: a move takes 20 ticks
const STEP = SPEED / 60; // metres per tick
const TOKEN = 10;
const BEAD = 20;
const BOARD = 5; // cells on a side

const moving = (b: Body) => Math.abs(b.velocity.x) + Math.abs(b.velocity.z) > 1e-6;

// Stops a moving piece on the next cell centre ahead of it (a cell is 1 m).
//
// A piece that is exactly on a centre and has a velocity is either starting or
// arriving, and a rule has no memory to tell which. So the two are given
// different speeds: a piece starts at SPEED and arrives at half of it, by
// taking the last step in two ticks. (A piece that was asleep does not move in
// the tick it is pushed, so "it has left the centre" cannot be used either.)
function arrive(b: Body): void {
  for (const axis of ["x", "z"] as const) {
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
    if (push !== 0) b.push(axis === "x" ? push : 0, 0, axis === "z" ? push : 0);
  }
}

rule("turn", (world) => {
  const token = world.body(TOKEN);
  const bead = world.body(BEAD);
  if (!token || !bead) return;
  if (moving(token) || moving(bead)) {
    arrive(token);
    arrive(bead);
    return;
  }
  const { x, z } = world.input;
  // One step along one axis is a turn; anything else is not.
  if (Math.abs(x) + Math.abs(z) !== 1) return;
  const toX = Math.round(token.position.x / CELL) + x;
  const toZ = Math.round(token.position.z / CELL) + z;
  if (toX < 0 || toX >= BOARD || toZ < 0 || toZ >= BOARD) return;
  // A wall is a body with an ID from 100 to 199. The API does not say what
  // shape a body has or whether it can move, so the ID range is the only way
  // to know.
  for (const b of world.bodies) {
    if (b.id < 100 || b.id > 199) continue;
    if (Math.round(b.position.x / CELL) === toX && Math.round(b.position.z / CELL) === toZ) return;
  }
  token.push(x * SPEED, 0, z * SPEED);
  bead.push(SPEED, 0, 0);
});
