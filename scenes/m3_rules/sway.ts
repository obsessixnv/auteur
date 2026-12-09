// A wind that turns and swells, on the top box of each stack. It uses the
// math functions on purpose: they must give the same bits on every machine.
rule("sway", (world) => {
  const angle = world.tick * 0.05;
  const gust = Math.pow(Math.sin(angle * 0.3), 2) * Math.exp(-0.001 * world.tick);
  for (const id of [119, 139, 159, 179, 199]) {
    const box = world.body(id);
    if (box && box.position.y > 1) {
      box.push(Math.cos(angle) * gust * 0.05, 0, Math.sin(angle) * gust * 0.05);
    }
  }
});
