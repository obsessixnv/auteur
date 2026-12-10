// Chase: steer the player to the goal before the chaser touches it.
//
// Input: x and z steer (-1, 0 or 1 each); y = 1 jumps when on the floor.
// The game is over when the player is on the goal (won) or the chaser touches
// the player (caught). From then on these rules hold both balls still, so the
// end of the game can be read from the world: where the balls rest.

const PLAYER = 10;
const CHASER = 20;
const GOAL = 30;
const DRAG = 0.05; // part of the speed lost per tick
const STEER = 0.25; // metres per second gained per tick: top speed 5 m/s
const HUNT = 0.13; // top speed 2.6 m/s
const TOUCH = 0.4 + 0.45 + 0.03; // the two radii and a small margin

function hold(b: Body): void {
  b.push(-b.velocity.x, -b.velocity.y, -b.velocity.z);
}

rule("chase", (world) => {
  const player = world.body(PLAYER);
  const chaser = world.body(CHASER);
  const goal = world.body(GOAL);
  if (!player || !chaser || !goal) return;

  const dx = player.position.x - chaser.position.x;
  const dy = player.position.y - chaser.position.y;
  const dz = player.position.z - chaser.position.z;
  const apart = Math.hypot(dx, dy, dz);
  const caught = apart < TOUCH;
  const won =
    Math.abs(player.position.x - goal.position.x) < 0.6 &&
    Math.abs(player.position.z - goal.position.z) < 0.6 &&
    player.position.y < 0.45;
  if (caught || won) {
    hold(player);
    hold(chaser);
    return;
  }

  const { x, y, z } = world.input;
  const onFloor = player.position.y < 0.42 && Math.abs(player.velocity.y) < 0.5;
  player.push(
    x * STEER - player.velocity.x * DRAG,
    y > 0 && onFloor ? 4.5 : 0,
    z * STEER - player.velocity.z * DRAG,
  );
  const flat = Math.hypot(dx, dz) || 1;
  chaser.push(
    (dx / flat) * HUNT - chaser.velocity.x * DRAG,
    0,
    (dz / flat) * HUNT - chaser.velocity.z * DRAG,
  );
});
