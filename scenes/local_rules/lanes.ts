// This runs only on the host. A result needs physical progress in both lanes.
rule("cross", world => {
  const one = world.body(11);
  const two = world.body(12);
  if (!one || !two) return;
  if (one.position.x >= 0) one.stop();
  if (two.position.x <= 0) two.stop();
  if (!world.outcome && one.position.x >= 0 && two.position.x <= 0) {
    world.report("won", 2);
  }
});
