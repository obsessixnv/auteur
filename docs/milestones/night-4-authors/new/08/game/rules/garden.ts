// Beds are stored row by row. Each auction opens a more connected site.
const auction = [0, 2, 6, 8, 1, 3, 5, 7, 4];
const gardenNames = ["poppy", "iris"];
const amounts = ["zero", "one", "two", "three"];

// Credit one component, with no row wrapping or diagonal links.
function largest(beds: number[], owner: number): number {
  const seen: boolean[] = [];
  let best = 0;
  for (let root = 0; root < beds.length; root++) {
    if (beds[root] !== owner || seen[root]) continue;
    const pending = [root];
    let count = 0;
    while (pending.length > 0) {
      const i = pending.pop()!;
      if (seen[i] || beds[i] !== owner) continue;
      seen[i] = true;
      count++;
      if (i % 3 > 0) pending.push(i - 1);
      if (i % 3 < 2) pending.push(i + 1);
      if (i >= 3) pending.push(i - 3);
      if (i < 6) pending.push(i + 3);
    }
    best = Math.max(count, best);
  }
  return best;
}

// Hidden art is stored one rack to the right of the playfield.
function show(w: World, id: number, visible: boolean) {
  const piece = w.body(id)!;
  const pos = piece.position;
  const offset = w.value("park");
  const inView = pos.x < offset / 2;
  if (visible !== inView) piece.place(pos.x + (visible ? -offset : offset), pos.y, pos.z);
}

function drawGarden(w: World, beds: number[], plot: number) {
  for (let i = 0; i < beds.length; i++) {
    const base = 1000 + 20 * i;
    const crop = beds[i];
    w.set("bed" + i, crop);
    show(w, base + 1, auction[plot - 1] === i);
    for (const n of [3, 4, 5, 7]) show(w, base + n, crop === 1);
    for (let n = 8; n < 13; n++) show(w, base + n, crop === 2);
    for (let n = 13; n < 16; n++) show(w, base + n, crop === 3);
    for (let side = 0; side < 2; side++) {
      const ours = crop === side + 1;
      if (i % 3 < 2) show(w, base + 16 + side, ours && beds[i + 1] === crop);
      if (i < 6) show(w, base + 18 + side, ours && beds[i + 3] === crop);
    }
  }
}

function tray(w: World, side: number, stock: number, bid: number, last: number, first: boolean) {
  const name = gardenNames[side];
  const base = (side + 1) * 100;
  w.set(name + "_seeds", stock);
  w.set(name + "_last", last);
  w.set(name + "_sealed", bid);
  show(w, base + 11, bid < 0);
  show(w, base + 12, bid >= 0);
  show(w, base + 15, first);
  show(w, base + 16, first);
  for (let i = 0; i < w.value("budget"); i++) show(w, base + 30 + i, i < stock);
  for (let i = 1; i < amounts.length; i++) {
    show(w, base + 70 + i, i > stock);
    show(w, base + 80 + i, i > stock);
  }
}

function readBid(w: World, side: number, stock: number): number {
  const name = gardenNames[side];
  const locked = w.value(name + "_sealed");
  if (locked >= 0) return locked;
  if (stock === 0) return 0;
  const local = w.player(1);
  const own = w.player(side + 1);
  // A single keyboard has separate hands. In a hosted game only the
  // second input stream may commit Iris's seeds.
  for (let n = 0; n < amounts.length && n <= stock; n++) {
    const key = name + "_" + amounts[n];
    if (own.pressed(key) || (side === 1 && local.value("session_players") < 2 && local.pressed(key))) return n;
  }
  return -1;
}

function resultButton(w: World, won: boolean): boolean {
  return w.button("replant", (won ? "P1" : "P2") + " WON / AGAIN",
    {x: 227, y: 8, width: 186, height: 36});
}

rule("auction", w => {
  const end = w.outcome;
  if (end && (end.result === "won" || end.result === "lost")) {
    if (resultButton(w, end.result === "won") || w.player(1).pressed("rematch")) {
      w.set("plot", 1);
      drawGarden(w, [0,0,0,0,0,0,0,0,0], 1);
      for (let side = 0; side < 2; side++) {
        w.set(gardenNames[side] + "_patch", 0);
        tray(w, side, w.value("budget"), -1, 0, true);
      }
      w.report("playing");
    }
    return;
  }

  const plot = w.value("plot");
  const left = w.value("poppy_seeds");
  const right = w.value("iris_seeds");
  const a = readBid(w, 0, left);
  const b = readBid(w, 1, right);
  // Neither tray spends or displays the new amount until both bids are sealed.
  if (a < 0 || b < 0) {
    if (a >= 0 && w.value("poppy_sealed") < 0) tray(w, 0, left, a, w.value("poppy_last"), plot === 1);
    if (b >= 0 && w.value("iris_sealed") < 0) tray(w, 1, right, b, w.value("iris_last"), plot === 1);
    return;
  }

  const beds: number[] = [];
  for (let i = 0; i < auction.length; i++) beds.push(w.value("bed" + i));
  beds[auction[plot - 1]] = a === b ? 3 : (a > b ? 1 : 2);
  const seedsA = left - a;
  const seedsB = right - b;
  const finished = plot === auction.length || (seedsA === 0 && seedsB === 0);
  // When neither tray has seeds, any remaining auctions would tie at zero.
  if (finished) {
    for (let i = plot; i < auction.length; i++) beds[auction[i]] = 3;
  }
  const scoreA = largest(beds, 1);
  const scoreB = largest(beds, 2);
  w.set("poppy_patch", scoreA);
  w.set("iris_patch", scoreB);
  w.set("plot", finished ? auction.length : plot + 1);
  drawGarden(w, beds, finished ? 0 : plot + 1);
  tray(w, 0, seedsA, seedsA === 0 || finished ? 0 : -1, a, false);
  tray(w, 1, seedsB, seedsB === 0 || finished ? 0 : -1, b, false);
  if (finished) {
    const won = scoreA > scoreB;
    resultButton(w, won);
    w.report(won ? "won" : "lost", scoreA);
  }
});
