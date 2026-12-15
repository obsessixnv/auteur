function box(x: number, y: number, width: number) {
  return {x, y, width, height:24};
}

function service(w: World, clock: number, stars: number, burns: number, score: number, blocks?: number) {
  const need = w.value("need") - stars;
  const goal = need > 0 ? "NEED "+need+(need === 1 ? " STAR" : " STARS")
    : need === 0 ? "GOAL MET" : -need+(need === -1 ? " BONUS STAR" : " BONUS STARS");
  // An order ends when the star lands, even if the chef misses it.
  const served = Math.max(0, 1 + Math.floor((clock - firstStar)/interval));
  const left = orders.length - served;
  const counter = blocks === undefined
    ? left+(left === 1 ? " STAR LEFT  " : " STARS LEFT  ")+score+" PTS"
    : stars+(stars === 1 ? " STAR   " : " STARS   ")+blocks+(blocks === 1 ? " BLOCK" : " BLOCKS");
  w.button("left", goal, box(12, 7, 174));
  w.button("title", counter, box(193, 7, 276));
  w.button("right", "BURNS "+burns+"/"+w.value("limit"), box(476, 7, 152));
}

function result(w: World, won: boolean, score: number, burns: number) {
  const title = won ? "STARS SERVED" : burns >= w.value("limit") ? "KITCHEN ON FIRE" : "NOT ENOUGH STARS";
  w.button("result", title+"   "+score+" POINTS", box(114, 60, 412));
  w.button("leave", "ESC TO CLOSE", box(206, 321, 228));
}

function hint(message: number, covered: boolean, need: number) {
  if (message === 1) {
    if (need < 0) return "BONUS STAR  +10";
    if (need === 0) return "GOAL MET   EXTRA STARS WORTH 10 EACH";
    return "STAR CAUGHT  +10     A D MOVE";
  }
  if (message === 2) return covered ? "BLOCK  +5   RELEASE SPACE FOR STAR" : "BLOCK  +5   READY TO CATCH";
  if (message === 3) return "BURN   HOLD SPACE FOR PEPPERS";
  if (message === 4) return "MISSED STAR   TAP A OR D TO MOVE";
  if (message === 5) return "LID BLOCKED STAR   RELEASE SPACE";
  if (message === 6) return covered ? "DODGED   RELEASE SPACE FOR STAR" : "DODGED PEPPER   SAFE TO CATCH";
  return covered ? "COVERED   RELEASE SPACE TO CATCH STARS" : "DODGE OR HOLD SPACE TO BLOCK   R RESET";
}

rule("main", w => {
  const p = w.player(1);
  let stars = w.value("stars"), burns = w.value("burns"), blocks = w.value("blocks");
  if (w.outcome) {
    service(w, w.value("clock"), stars, burns, w.outcome.score, blocks);
    result(w, w.outcome.result === "won", w.outcome.score, burns);
    return;
  }
  if (w.tick === 0) w.music("counter", .46);
  const clock = w.value("clock") + 1;
  if (clock === 0) {
    const pulse = .085*Math.sin(w.tick*.065);
    const unit = w.value("spacing");
    w.body(20)!.place(-unit, .68+pulse, .1);
    w.body(21)!.place(unit, .68-pulse, .1);
    if (!p.pressed("open")) {
      w.button("star_goal", "CATCH "+w.value("need")+" OF "+orders.length, box(126, 194, 193));
      w.button("pepper_goal", "DODGE OR BLOCK", box(324, 194, 190));
      w.button("keys", "TAP A D TO MOVE   HOLD SPACE FOR LID", box(45, 321, 550));
      return;
    }
    w.body(3)!.place(0, 10, 0);
    w.set("opened", 1);
    w.sound("open");
  } else if (p.pressed("reset")) {
    w.set("again", 1);
    return;
  }
  w.set("clock", clock);
  const x = moveTray(w, .272);
  const chef = w.body(10)!;
  const covered = p.held("lid");
  w.body(11)!.place(x, covered ? chef.position.y : 10, .06);

  // The actual tray centre can still be between lanes when the food lands.
  const half = chef.shape.kind === "box" ? chef.shape.size.x/2 : 0;
  let message = w.value("message"), ttl = Math.max(0, w.value("ttl")-1);
  for (const spicy of [false,true]) {
    const hit = falling(w, clock, spicy);
    if (!hit) continue;
    const inside = Math.abs(hit.x-x) <= half;
    ttl = 32;
    if (spicy && !inside) {
      message = 6;
    } else if (spicy && covered) {
      blocks++;
      message = 2;
      w.sound("shield");
      w.effect("sparks", hit);
    } else if (spicy) {
      burns++;
      message = 3;
      w.sound("burn");
      w.effect("dust", hit);
    } else if (inside && !covered) {
      stars++;
      message = 1;
      w.sound("star");
      w.effect("sparks", hit);
    } else {
      message = inside ? 5 : 4;
      w.sound("miss");
    }
  }
  w.set("stars", stars);
  w.set("burns", burns);
  w.set("blocks", blocks);
  w.set("message", message);
  w.set("ttl", ttl);
  const points = stars*10 + blocks*5;
  const closed = burns >= w.value("limit") || clock === firstStar + interval*(orders.length-1);
  service(w, clock, stars, burns, points, closed ? blocks : undefined);
  if (closed) {
    const won = stars >= w.value("need") && burns < w.value("limit");
    w.report(won ? "won" : "lost", points);
    w.sound(won ? "served" : "closed");
    result(w, won, points, burns);
    return;
  }
  w.button("hint", hint(ttl ? message : 0, covered, w.value("need") - stars), box(40, 321, 560));
});
