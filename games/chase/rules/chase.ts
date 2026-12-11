// Chase: steer the player to the goal before the chaser touches it.
//
// Player 1 holds `left`, `right`, `forward`, `back`; `jump` jumps when the
// player stands on something. The game is won when the player touches the
// goal plate and lost when the chaser touches the player. The score is the
// number of ticks it took.

const PLAYER = 10;
const CHASER = 20;
const GOAL = 30;
const VIEW = 50;
const DRAG = 0.05; // part of the speed lost per tick
const STEER = 0.25; // metres per second gained per tick: top speed 5 m/s
const HUNT = 0.13; // top speed 2.6 m/s
const JUMP = 4.5; // metres per second

rule("chase", (world) => {
  const player = world.body(PLAYER);
  const chaser = world.body(CHASER);
  if (!player || !chaser) return;

  // A finished game holds both balls still.
  if (world.outcome) {
    player.stop();
    chaser.stop();
    return;
  }
  if (world.touching(PLAYER, CHASER)) return world.report("lost", world.tick);
  if (world.touching(PLAYER, GOAL)) return world.report("won", world.tick);

  const me = world.player(1);
  const x = me.value("right") - me.value("left");
  const z = me.value("back") - me.value("forward");
  // Standing on something: touching a body that does not move, or a box.
  const standing = player.touching.some((id) => id !== CHASER);
  player.push(
    x * STEER - player.velocity.x * DRAG,
    me.pressed("jump") && standing ? JUMP : 0,
    z * STEER - player.velocity.z * DRAG,
  );

  const dx = player.position.x - chaser.position.x;
  const dz = player.position.z - chaser.position.z;
  const flat = Math.hypot(dx, dz) || 1;
  chaser.push(
    (dx / flat) * HUNT - chaser.velocity.x * DRAG,
    0,
    (dz / flat) * HUNT - chaser.velocity.z * DRAG,
  );
});

// The view stays behind and above the player.
rule("follow", (world) => {
  const player = world.body(PLAYER);
  const view = world.view(VIEW);
  if (!player || !view) return;
  const p = player.position;
  view.look({ x: p.x, y: p.y + 9, z: p.z + 10 }, p);
});
