rule("chimes", world => {
  const cue = world.tick;
  if (cue !== 15 && cue !== 45 && cue !== 75) return;
  if (cue !== 45) world.sound("low");
  if (cue !== 15) world.sound("high");
  world.set("plays", world.value("plays") + (cue === 75 ? 2 : 1));
  world.body(10)?.place(cue === 15 ? -1 : cue === 45 ? 1 : 0, 0, 0);
});
