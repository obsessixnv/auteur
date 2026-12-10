// Topple: one shot.
//
// The first input record that arrives while the ball rests on the tee is the
// shot: the ball leaves with a velocity of a tenth of the input, in metres per
// second. After the ball has left the tee, input does nothing.

const BALL = 10;

rule("shot", (world) => {
  const ball = world.body(BALL);
  if (!ball) return;
  const { x, y, z } = world.input;
  if (x === 0 && y === 0 && z === 0) return;
  const p = ball.position;
  const v = ball.velocity;
  const onTee = Math.hypot(p.x, p.y - 0.3, p.z) < 0.05 && Math.hypot(v.x, v.y, v.z) < 0.05;
  if (onTee) ball.push(x / 10, y / 10, z / 10);
});
