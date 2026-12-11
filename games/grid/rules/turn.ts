/// <reference path="../../shared/boxes.ts" />
// Grid: one cell per turn.
//
// A turn is the press of `left`, `right`, `forward` or `back` by player 1.
// A move into a wall or off the board is refused and is not a turn. The game
// is won when the token is on the exit; the score is the number of turns.

const TOKEN = 10;
const EXIT = 30;

rule("turn", (world) => {
  const token = world.body(TOKEN);
  const exit = world.body(EXIT);
  if (!token || !exit || world.outcome) return;

  const me = world.player(1);
  const x = Number(me.pressed("right")) - Number(me.pressed("left"));
  const z = Number(me.pressed("back")) - Number(me.pressed("forward"));
  // One step along one axis is a turn; anything else is not.
  if (Math.abs(x) + Math.abs(z) !== 1) return;

  const cell = world.value("cell");
  const to = { x: token.position.x + x * cell, y: token.position.y, z: token.position.z + z * cell };
  // What the token would stand in or on: fixed boxes under or around the point.
  const fixed = world.bodies.filter((b) => !b.moves && over(to, b));
  const wall = fixed.some((b) => topOf(b) > to.y);
  if (fixed.length === 0 || wall) return;

  token.place(to.x, to.y, to.z);
  const turns = world.value("turns") + 1;
  world.set("turns", turns);
  if (over(to, exit)) world.report("won", turns);
});
