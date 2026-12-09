// Moves body 10 with the input log, as the kernel's `driven` value does.
// Math.fround keeps every step in 32-bit floats, so the result is the same
// to the last bit.
rule("drive", (world) => {
  const ball = world.body(10);
  const input = world.input;
  if (!ball || (input.x === 0 && input.y === 0 && input.z === 0)) return;
  const scale = Math.fround(0.02);
  ball.push(
    Math.fround(input.x * scale),
    Math.fround(input.y * scale),
    Math.fround(input.z * scale),
  );
});
