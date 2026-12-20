// The depth of each tile stores its state. Behind the recess is dark.
// In front is lit. The intersection flips exactly once.
rule("crossfade", w => {
  if (w.outcome) {
    w.button("result", w.outcome.result === "won" ? "All lit" : "No moves",
      {x: 240, y: 318, width: 160, height: 36});
    return;
  }
  const p = w.player(1);
  if (!p.held("pointer_click") && !p.pressed("pointer_down")) return;
  const camera = w.view(50);
  if (!camera) return;
  const pieces = w.bodies.filter(b => b.moves);
  // Project a pointer ray onto the front face of each visible square.
  const scale = Math.tan(camera.fov * Math.PI / 360) / 180;
  const tile = pieces.find(b => {
    if (b.shape.kind !== "box") return false;
    const {x, y, z} = b.position, size = b.shape.size;
    const depth = camera.position.z - Math.max(0, z) - size.z / 2;
    const u = (p.value("pointer_x") - 320) * depth * scale;
    const v = (180 - p.value("pointer_y")) * depth * scale;
    return Math.abs(x - u) <= size.x / 2 && Math.abs(y - v) <= size.y / 2;
  });
  if (!tile) return;
  let lit = 0;
  for (const piece of pieces) {
    const { x, y, z } = piece.position;
    const flip = x === tile.position.x || y === tile.position.y;
    if (flip) piece.place(x, y, -z);
    if ((flip ? -z : z) > 0) ++lit;
  }
  const moves = w.value("moves") + 1;
  w.set("moves", moves);
  w.set("lit", lit);
  if (lit === pieces.length) w.report("won", moves);
  else if (moves === w.value("limit")) w.report("lost", lit);
});
