// Positions are measured along the two rows of roof ledges. The view looks
// straight along -Z. Scale the pieces at their own depths to keep them aligned.
function slide(w: World, id: number, x: number, y: number) {
  const b = w.body(id);
  if (!b) return;
  const z = b.position.z;
  const k = (1 - z / w.value("eye")) / w.value("scale");
  b.place((x - w.value("half_width")) * k, (w.value("half_height") - y) * k, z);
}

const catParts = [
  [-11, -9], [-14, -16], [-18, -19], [-6, -3], [5, -3],
  [-2, -10], [-9, -12], [-3, -13], [-9, -16], [4, -14],
  [0, -29], [12, -29], [6, -23], [5, -28], [2, -23], [11, -23],
  [8, -18], [9, -20]
];

function pose(w: World, id: number, row: number, from: number, to: number, phase: number) {
  const leap = Math.sin(Math.PI * phase);
  const progress = from + (to - from) * (1 - Math.cos(Math.PI * phase)) / 2;
  const x = w.value("origin") + progress * w.value("step");
  const y = row - leap * w.value("hop") * (to - from > 1 ? 1 : 0.58);
  const stride = 4 * leap * Math.sin(Math.PI * phase * 3);
  const flick = Math.sin(phase * Math.PI * 2) * 3;
  for (let i = 0; i < catParts.length; i++) {
    let dx = catParts[i][0];
    let dy = catParts[i][1];
    if (i === 3) dx += stride;
    if (i === 4) dx -= stride;
    if (i === 8) { dx -= 4 * leap; dy -= flick; }
    if (i < 3) { dy += flick * i / 2; dx -= 2 * leap; }
    if (i >= 10) dx += leap * 2;
    slide(w, id + i, x + dx, y + dy);
  }
  if (id === 100) {
    for (let i = 0; i < 3; i++) {
      const streak = (to - from > w.value("sprint")) && phase < 1;
      slide(w, 34 + i, streak ? x - 25 - i * 5 : 900, y - 25 + i * 8);
    }
  }
  return progress;
}

function hud(w: World, energy: number, wind: number) {
  for (let i = 0; i < w.value("max_energy"); i++) {
    slide(w, 30 + i, i < energy ? 544 + i * 28 : 900, 287);
  }
  slide(w, 33, wind === 0 ? 239 : 900, 287);
}

function opening(w: World) {
  const energy = w.value("start_energy");
  const wind = w.value("period") - 1;
  w.set("turn", 1);
  w.set("gust_in", wind);
  w.set("energy", energy);
  w.set("rival_step", w.value("sprint"));
  w.set("gain", 0);
  w.set("frame", 0);
  w.set("you", 0);
  w.set("rival", 0);
  w.set("from_you", 0);
  w.set("from_rival", 0);
  pose(w, 100, w.value("front"), 0, 0, 1);
  pose(w, 200, w.value("back"), 0, 0, 1);
  hud(w, energy, wind);
  w.report("playing");
}

function finish(w: World, won: boolean) {
  const line = won ? "YOU WON! " : w.value("you") === w.value("rival") ?
    "TIE! RIVAL WINS " : "YOU LOST! ";
  return w.button("replay", line + w.value("you") + " TO " + w.value("rival") +
    "    ENTER / RACE AGAIN", {x: 12, y: 310, width: 616, height: 40});
}

rule("race", w => {
  const p = w.player(1);
  const result = w.outcome && w.outcome.result;
  if (result === "won" || result === "lost") {
    if (finish(w, result === "won") || p.pressed("replay")) opening(w);
    return;
  }

  const goal = w.value("finish");
  const you = w.value("you");
  const rival = w.value("rival");
  const wind = w.value("gust_in");
  const energy = w.value("energy");
  const frame = w.value("frame");
  const duration = w.value("flight");
  const distance = w.value("sprint") + (wind === 0 ? w.value("bonus") : 0);
  const done = you >= goal || rival >= goal;

  // Allow another press even during a leap. Begin the next animation from
  // the current spot so a quick sequence still counts exactly one turn each.
  let visibleYou = you;
  let visibleRival = rival;
  if (frame > 0) {
    const phase = 1 - (frame - 1) / duration;
    visibleYou = pose(w, 100, w.value("front"), w.value("from_you"), you, phase);
    visibleRival = pose(w, 200, w.value("back"), w.value("from_rival"), rival, phase);
    w.set("frame", frame - 1);
    if (frame === 1) {
      const winner = w.body(you >= goal && rival < goal ? 105 : 205);
      if (done && winner) {
        w.effect("sparks", winner.position);
      } else {
        const feet = w.body(103);
        if (feet) w.effect("dust", feet.position);
      }
    }
  }

  if (done) {
    if (frame <= 1) {
      const won = you >= goal && rival < goal;
      w.report(won ? "won" : "lost", you);
      finish(w, won);
    }
    return;
  }
  const run = w.button("sprint", energy > 0 ?
    "S  SPRINT +" + distance + "  -1 ENERGY" : "EMPTY!  RECOVER FIRST", {x:12, y:310, width:303, height:40});
  const rest = w.button("recover", "R RECOVER +" + w.value("recover") + "  +" + w.value("refill") + " ENERGY",
    {x:325, y:310, width:303, height:40});
  const recover = rest || p.pressed("recover");
  if (!recover && (!(run || p.pressed("sprint")) || energy < 1)) return;

  const gain = recover ? w.value("recover") : distance;
  const nextEnergy = recover ? Math.min(w.value("max_energy"), energy + w.value("refill")) : energy - 1;
  const nextYou = Math.min(goal, you + gain);
  const nextRival = Math.min(goal, rival + w.value("rival_step"));
  const ending = nextRival === goal || nextYou === goal;
  const nextWind = ending ? wind : (wind > 0 ? wind - 1 : w.value("period") - 1);

  w.set("from_you", visibleYou);
  w.set("from_rival", visibleRival);
  w.set("you", nextYou);
  w.set("gain", nextYou - you);
  w.set("rival", nextRival);
  w.set("frame", duration);
  w.set("energy", nextEnergy);
  w.set("gust_in", nextWind);
  w.set("turn", w.value("turn") + (ending ? 0 : 1));
  w.set("rival_step", ending ? 0 : Math.min(goal - nextRival, w.value("sprint") - (nextWind === 0 ? 1 : 0)));
  hud(w, nextEnergy, nextWind);
  if (!recover && wind === 0) {
    const scarf = w.body(108);
    if (scarf) w.effect("sparks", scarf.position, {x:-1,y:0.2,z:0});
  }
});
