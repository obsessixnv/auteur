// The basket slides in front of the falling pieces. Each centre crosses
// the rim once. Every moving piece except the basket must be accounted for.
const BASKET = 1;
const BACK = 2;

rule("sort", w => {
  const basket = w.body(BASKET), back = w.body(BACK);
  if (!basket || !back || basket.shape.kind !== "box" || back.shape.kind !== "box") return;
  if (w.outcome) {
    w.button("result", w.outcome.result === "won" ? "Harvest complete" : "Too many husks",
      {x: 188, y: 126, width: 264, height: 40});
    w.button("counts", w.value("fruit") + " gold   " + w.value("husks") + " blue",
      {x: 188, y: 179, width: 264, height: 40});
    return;
  }
  const p = w.player(1);
  const direction = Number(p.held("right")) - Number(p.held("left"));
  const half = basket.shape.size.x / 2;
  const edge = back.shape.size.x / 2 - half;
  const x = Math.max(-edge, Math.min(edge, basket.position.x + w.value("step") * direction));
  basket.place(x, basket.position.y, basket.position.z);
  const rim = basket.position.y + basket.shape.size.y / 2;

  let remaining = 0, sorted = 0;
  let fruit = w.value("fruit"), husks = w.value("husks");
  for (const piece of w.bodies) {
    if (!piece.moves || piece.id === BASKET) continue;
    if (piece.position.y > rim) {
      remaining++;
      continue;
    }
    if (Math.abs(piece.position.x - x) <= half) {
      if (piece.shape.kind === "ball") fruit++;
      else husks++;
    }
    w.remove(piece.id);
    sorted++;
  }
  if (sorted === 0) return;
  const score = fruit - 2 * husks;
  w.set("fruit", fruit);
  w.set("husks", husks);
  w.set("sorted", w.value("sorted") + sorted);
  w.set("score", score);
  if (remaining === 0) w.report(score >= w.value("target") ? "won" : "lost", score);
});
