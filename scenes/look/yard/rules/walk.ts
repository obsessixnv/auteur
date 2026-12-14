/// <reference path="../../../body/helm/steer.ts" />

// Stagger the first swing without changing cadence, drive limits or input.
// The A1 planner keeps a separate rolling history for each player's feet.
rule("walk", w => {
  const stage = {...w};
  for (let player = 1; player <= 4; player++) {
    const delay = w.value("p" + player + "_delay");
    steer({...stage, tick: w.tick - delay}, player, 100 * (player - 1), true);
  }
});
