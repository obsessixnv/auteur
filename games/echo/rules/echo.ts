const SCORE = ["low", "high", "high", "low", "high", "low", "low", "high"];

rule("echo", w => {
  const pulse = w.body(4), rail = w.body(10), band = w.body(11), bar = w.body(12);
  if (!pulse || !rail || !band || !bar || rail.shape.kind !== "box" || band.shape.kind !== "box") return;
  if (w.outcome) {
    w.button("result", w.outcome.result === "won" ? "Perfect" : "Miss",
      {x: 248, y: 145, width: 144, height: 40});
    return;
  }
  const elapsed = w.tick - w.value("intro");
  if (elapsed < 0) return;
  const period = w.value("period");
  const beat = Math.floor(elapsed / period), phase = elapsed % period;
  const note = SCORE[beat];
  if (!note) return;
  if (phase === 0) w.sound(note);

  const x = rail.position.x + rail.shape.size.x * (phase / period - 0.5);
  bar.place(x, bar.position.y, bar.position.z);
  const flash = w.value("flash");
  const target = w.body(flash < 0 ? 2 : 3);
  const offset = target ? target.position.x * Math.min(1, Math.abs(flash) / 8) : 0;
  pulse.place(offset, pulse.position.y, pulse.position.z);
  if (flash) w.set("flash", flash - Math.sign(flash));

  const hits = w.value("hits");
  const player = w.player(1);
  const left = player.pressed("left"), right = player.pressed("right");
  const distance = x - band.position.x;
  const half = band.shape.size.x / 2;
  const pressed = left || right;
  // One response per beat. Both arrows together also count as a miss.
  const due = hits === beat;
  if ((due && distance > half)
      || (pressed && (!due || distance < -half || left === right || left !== (note === "low")))) {
    w.sound("miss");
    return w.report("lost", hits);
  }
  if (!pressed) return;
  w.sound("chime");
  w.set("flash", left ? -15 : 15);
  w.set("hits", hits + 1);
  if (hits + 1 === w.value("notes")) w.report("won", hits + 1);
});
