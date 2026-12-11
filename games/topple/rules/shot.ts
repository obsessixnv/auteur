/// <reference path="../../shared/boxes.ts" />
// Topple: shots at a tower.
//
// When player 1 presses `fire`, a ball leaves the tee with a velocity of a
// tenth of the actions `power` (along x) and `lift` (up), in metres per
// second. A game has `shots` balls. `settle` ticks after the last one the
// game is over: won if at least `goal` boxes are off the table.

const TABLE = 2;
const TEE = 3;
const FIRST_BALL = 200; // balls get the IDs from here on

rule("score", (world) => {
  const table = world.body(TABLE);
  if (!table || world.outcome) return;
  // A box of the tower is off the table when it is lower than the table's top.
  const off = world.bodies.filter(
    (b) => b.moves && b.shape.kind === "box" && b.position.y < topOf(table),
  ).length;
  if (off !== world.value("score")) world.set("score", off);

  const taken = world.value("taken");
  if (taken === world.value("shots") && world.tick >= world.value("shot_at") + world.value("settle")) {
    world.report(off >= world.value("goal") ? "won" : "lost", off);
  }
});

rule("shot", (world) => {
  const tee = world.body(TEE);
  const me = world.player(1);
  const taken = world.value("taken");
  if (!tee || world.outcome || !me.pressed("fire") || taken >= world.value("shots")) return;
  const radius = world.value("ball");
  world.add({
    id: FIRST_BALL + taken,
    shape: { kind: "ball", radius },
    moves: true,
    position: { x: tee.position.x, y: topOf(tee) + radius, z: tee.position.z },
    velocity: { x: me.value("power") / 10, y: me.value("lift") / 10, z: 0 },
  });
  world.set("taken", taken + 1);
  world.set("shot_at", world.tick);
});
