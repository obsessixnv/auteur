// The two buckets are reversible until the player picks the day's crop.
const trees = ["apple", "pear", "plum"];
const keys = ["A", "S", "D"];

function moveFruit(w: World, id: number, picked: boolean, rise: number) {
  const fruit = w.body(id)!;
  const leaf = w.body(id + 30)!;
  const x = picked ? w.value("fruit_x" + id) : w.value("park");
  const y = w.value("fruit_y" + id) + rise;
  const z = fruit.position.z;
  const top = fruit.shape.kind === "box" ? 0 : fruit.shape.radius +
    (fruit.shape.kind === "capsule" ? fruit.shape.length / 2 : 0);
  fruit.place(x, y, z);
  leaf.place(x + top * 0.3, y + top, z);
}

function showWater(w: World, tree: number, selected: boolean) {
  for (let j = 0; j < 3; j++) {
    const id = 160 + tree * 100 + j;
    const drop = w.body(id)!;
    const offset = (w.tick / 42 + j / 3) % 1;
    const x = selected ? w.value("drop_x" + id) + w.value("sway") * Math.sin(6.283 * offset) : w.value("park");
    const y = w.value("drop_y" + id) + w.value("pour_height") * (0.5 - offset);
    drop.place(x, y, drop.position.z);
  }
}

function restart(w: World) {
  w.set("day", 1);
  w.set("fruit", 0);
  w.set("water", w.value("capacity"));
  w.set("picked_at", w.tick - w.value("ripe_ticks"));
  for (let i = 0; i < trees.length; i++) {
    const tree = trees[i];
    for (let j = 0; j < w.value(tree); j++) moveFruit(w, 100 + i * 100 + j, false, 0);
    w.set(tree, 0);
    w.set(tree + "_new", 0);
    w.set(tree + "_selected", 0);
    w.set(tree + "_yield", 1);
    showWater(w, i, false);
  }
  w.report("playing");
}

rule("orchard", w => {
  const player = w.player(1);
  const finished = w.outcome && w.outcome.result !== "playing";
  const age = w.tick - w.value("picked_at");
  if (age <= w.value("ripe_ticks")) {
    const t = age / w.value("ripe_ticks");
    for (let i = 0; i < trees.length; i++) {
      const tree = trees[i];
      for (let j = w.value(tree) - w.value(tree + "_new"); j < w.value(tree); j++) {
        moveFruit(w, 100 + 100 * i + j, true, w.value("sway") * 7 * Math.sin(Math.PI * t));
      }
    }
  }

  if (finished) {
    const result = w.outcome!.result === "won" ? "ORDER FILLED!" : "ORDER SHORT!";
    w.button("result", result + "  MARKET CLOSED", {x: 18, y: 278, width: 399, height: 36});
    const play = w.button("replay", "R  PLAY AGAIN", {x: 432, y: 278, width: 190, height: 36});
    if (play || player.pressed("replay")) restart(w);
    return;
  }

  let water = w.value("water");
  const selected: boolean[] = [];
  for (let i = 0; i < trees.length; i++) {
    const tree = trees[i];
    let choice = w.value(tree + "_selected") === 1;
    const text = !choice && !w.value("water") ? "NO WATER" :
      keys[i] + "  " + (choice ? "UNDO" : "WATER") + " +" + w.value(tree + "_yield");
    const clicked = w.button(tree, text, {x: 26 + 200 * i, y: 278, width: 188, height: 35});
    if (clicked || player.pressed(tree)) {
      if (choice || water > 0) {
        choice = !choice;
        water += choice ? -1 : 1;
      }
    }
    selected.push(choice);
  }
  const commit = w.button("pick", water ? "CHOOSE TWO" : "SPACE  PICK", {x: 432, y: 320, width: 182, height: 32});
  if (water || !(commit || player.pressed("pick"))) {
    if (water !== w.value("water")) w.set("water", water);
    for (let i = 0; i < trees.length; i++) {
      const field = trees[i] + "_selected";
      if (Number(selected[i]) !== w.value(field)) w.set(field, Number(selected[i]));
      if (selected[i] || w.value(field)) showWater(w, i, selected[i]);
    }
    return;
  }

  let full = true;
  let total = 0;
  const last = w.value("day") === w.value("days");
  for (let i = 0; i < trees.length; i++) {
    const tree = trees[i];
    const gain = selected[i] ? w.value(tree + "_yield") : 0;
    const count = w.value(tree) + gain;
    full = full && count >= w.value("order");
    total += count;
    for (let j = w.value(tree); j < count; j++) {
      moveFruit(w, 100 + 100 * i + j, true, 0);
    }
    if (gain) {
      const fruit = w.body(100 + 100 * i + count - 1)!;
      const id = fruit.id;
      w.effect("sparks", {x:w.value("fruit_x" + id), y:w.value("fruit_y" + id), z:fruit.position.z});
    }
    showWater(w, i, false);
    w.set(tree, count);
    w.set(tree + "_new", gain);
    w.set(tree + "_selected", 0);
    w.set(tree + "_yield", gain ? w.value("streak") : 1);
  }
  w.set("picked_at", w.tick);
  w.set("fruit", total);
  w.set("water", last ? 0 : w.value("capacity"));
  if (last) w.report(full ? "won" : "lost", total);
  else w.set("day", w.value("day") + 1);
});
