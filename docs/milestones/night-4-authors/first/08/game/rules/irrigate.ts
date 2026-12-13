// Compass points are clockwise from north. An elbow n joins n to n+1.
const DX = [0, 1, 0, -1];
const DY = [1, 0, -1, 0];

function selectPipe(w: World, cursor: number): void {
  const tile = w.body(700 + cursor);
  const marker = w.body(721);
  if (!tile || !marker) return;
  marker.place(tile.position.x, tile.position.y, marker.position.z);
  w.set("cursor", cursor);
}

// The two arms share an outline, a brass collar and a water channel.
function paint(w: World, index: number, bend: number, turned: boolean, wet: boolean): void {
  const tile = w.body(700 + index);
  if (!tile) return;
  const scale = w.value("scale");
  const arm = w.value("arm_reach");
  const cuff = w.value("cuff_reach");
  const channel = w.value("channel_reach");
  const offsets = [arm, arm, cuff, channel, channel];
  for (let layer = turned ? 0 : 4; layer < 5; layer++) {
    for (let j = 0; j < 2; j++) {
      const part = w.body(1000 + index * 10 + layer * 2 + j);
      if (!part) continue;
      const side = (bend + j) % 4;
      const z = layer === 4 ? (wet ? 5 : -40) / scale : part.position.z;
      const delta = offsets[layer] / scale;
      part.place(tile.position.x + DX[side] * delta, tile.position.y + DY[side] * delta, z);
      const angle = side % 2 * Math.PI / 4;
      part.turn(0, 0, Math.sin(angle), Math.cos(angle));
    }
  }
}

function pour(w: World, changed: number, angle: number): boolean {
  const cols = w.value("columns");
  const rows = w.value("rows");
  const scale = w.value("scale");
  const pitch = w.value("pitch") / scale;
  const first = w.body(700);
  if (!first) return false;
  const wet: boolean[] = [];
  let x = 0;
  let y = 0;
  let heading = 1;
  let count = 0;
  // Only accept a connection if the next elbow has a port facing the stream.
  while (x >= 0 && y >= 0 && x < cols && y < rows) {
    const index = x + y * cols;
    if (wet[index]) break;
    const incoming = (heading + 2) % 4;
    const a = index === changed ? angle : w.value("pipe_" + index);
    const b = (a + 1) % 4;
    if (incoming !== a && incoming !== b) break;
    heading = incoming === a ? b : a;
    wet[index] = true;
    count++;
    x += DX[heading];
    y -= DY[heading];
  }
  for (let i = 0; i < cols * rows; i++) {
    paint(w, i, i === changed ? angle : w.value("pipe_" + i), i === changed, !!wet[i]);
  }
  w.set("wet", count);
  const success = x === cols && y === rows - 1;
  const px = first.position.x + pitch * (x - DX[heading] / 2);
  const py = first.position.y - pitch * (y + DY[heading] / 2);
  w.set("head_x", px);
  w.set("head_y", py);
  w.set("heading", heading);
  droplet(w, px, py, success);
  return success;
}

function droplet(w: World, x: number, y: number, hide: boolean): void {
  const scale = w.value("scale");
  w.body(790)?.place(x, y, (hide ? -40 : 7) / scale);
  w.body(791)?.place(x - 2 / scale, y + 2 / scale, (hide ? -40 : 11) / scale);
}

function bloom(w: World): void {
  const scale = w.value("scale");
  for (let id = 751; id <= 753; id++) w.remove(id);
  for (let id = 760; id <= 768; id++) {
    const petal = w.body(id);
    if (petal) petal.place(petal.position.x, petal.position.y, (id === 768 ? 9 : 3) / scale);
  }
  // Show the rescued blossom and the whole completed route even on a late win.
  for (let id = 780; id <= 781; id++) {
    const pool = w.body(id);
    if (pool) pool.place(pool.position.x, pool.position.y, (-1 + 0.2 * (id - 780)) / scale);
  }
  const outlet = w.body(770);
  if (outlet) outlet.place(outlet.position.x, outlet.position.y, 3 / scale);
}

function endBanner(w: World, won: boolean): void {
  w.button("result", won ? "IN BLOOM!   THE GARDEN IS SAVED" : "FLOODED!   TIME RAN OUT", {
    x: 19, y: 310, width: 602, height: 38
  });
}

rule("water", w => {
  if (w.outcome) {
    endBanner(w, w.outcome.result === "won");
    return;
  }
  const p = w.player(1);
  const cols = w.value("columns");
  const rows = w.value("rows");
  let col = w.value("cursor") % cols;
  let row = Math.floor(w.value("cursor") / cols);
  if (p.pressed("right")) col++;
  if (p.pressed("left")) col--;
  if (p.pressed("down")) row++;
  if (p.pressed("up")) row--;
  col = (col + cols) % cols;
  row = (row + rows) % rows;
  let turn = p.pressed("turn") ? 1 : p.pressed("back") ? -1 : 0;
  if (p.held("pointer_inside") && p.held("pointer_click")) {
    const cx = Math.round((p.value("pointer_x") - w.value("origin_x")) / w.value("pitch"));
    const cy = Math.round((p.value("pointer_y") - w.value("origin_y")) / w.value("pitch"));
    if (cx >= 0 && cx < cols && cy >= 0 && cy < rows) {
      col = cx;
      row = cy;
      turn = 1;
    }
  }
  const cursor = row * cols + col;
  if (cursor !== w.value("cursor")) selectPipe(w, cursor);

  if (turn) {
    const name = "pipe_" + cursor;
    const bend = (w.value(name) + 4 + turn) % 4;
    w.set(name, bend);
    w.set("turns", w.value("turns") + 1);
    if (pour(w, cursor, bend)) {
      bloom(w);
      endBanner(w, true);
      w.report("won", 100 - w.value("flood"));
      return;
    }
  } else {
    const front = w.value("heading");
    const pulse = 3 * Math.sin(w.tick * Math.PI / 30) / w.value("scale");
    droplet(w, w.value("head_x") + DX[front] * pulse, w.value("head_y") + DY[front] * pulse, false);
  }
  if (!turn && w.value("turns") === 0) return;
  const elapsed = w.value("elapsed") + 1;
  const fraction = Math.min(1, elapsed / w.value("limit"));
  w.set("elapsed", elapsed);
  w.set("flood", Math.floor(fraction * 100));
  const danger = w.body(779);
  const line = w.body(781);
  const pool = w.body(780);
  if (danger && line && pool && pool.shape.kind === "box") {
    const y = w.value("flood_floor") * (1 - fraction) + danger.position.y * fraction;
    line.place(line.position.x, y, line.position.z);
    pool.place(pool.position.x, y - pool.shape.size.y / 2, pool.position.z);
  }
  if (fraction === 1) {
    endBanner(w, false);
    w.report("lost");
  }
});
