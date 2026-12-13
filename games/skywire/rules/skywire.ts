// The masts carry the spacing information. Each action moves exactly one stop.
const AMBER_MAST = 2;
const BLUE_MAST = 3;
const AMBER_PIN = 10;
const BLUE_PIN = 11;
const WIRE = 100;
const BEAD_COUNT = 23;
const RING = 200;
const GEM_COUNT = 8;
const CHECK = 304;
const CROSS = 306;

function movePilot(world: World, player: number, last: number, limit: number): number {
  const pilot = world.player(player);
  const keys = world.player(1);
  const up = pilot.pressed("up") || (player === 2 && keys.pressed("blueup"));
  const down = pilot.pressed("down") || (player === 2 && keys.pressed("bluedown"));
  const delta = (up ? 1 : 0) - (down ? 1 : 0);
  return Math.max(-limit, Math.min(limit, last + delta));
}

function showMark(world: World, first: number, visible: boolean): void {
  for (let i = 0; i < 2; i++) {
    const stroke = world.body(first + i);
    if (!stroke) return;
    const p = stroke.position;
    // Keep the crossing strokes on distinct depth planes.
    const backstage = first === CHECK ? -2.1 : -2.8;
    stroke.place(p.x, p.y, (visible ? 0 : backstage) - i * 0.35);
  }
}

rule("skywire", (world) => {
  if (world.outcome) return;
  const left = world.body(AMBER_MAST);
  const right = world.body(BLUE_MAST);
  const a = world.body(AMBER_PIN);
  const b = world.body(BLUE_PIN);
  if (!left || !right || !a || !b || left.shape.kind !== "box") return;

  const limit = (world.value("stops") - 1) / 2;
  const pitch = left.shape.size.y / (2 * limit);
  const amber = movePilot(world, 1, world.value("amber"), limit);
  const blue = movePilot(world, 2, world.value("blue"), limit);
  world.set("amber", amber);
  world.set("blue", blue);

  const x0 = left.position.x;
  const span = right.position.x - x0;
  const y0 = left.position.y + amber * pitch;
  const y1 = right.position.y + blue * pitch;
  a.place(x0, y0, a.position.z);
  b.place(x0 + span, y1, b.position.z);
  for (let i = 0; i < BEAD_COUNT; i++) {
    const bead = world.body(WIRE + i);
    if (!bead) return;
    const p = bead.position;
    const fraction = (p.x - x0) / span;
    bead.place(p.x, y0 + (y1 - y0) * fraction, p.z);
  }

  // Include input on the last tick of a beat, before testing the cable.
  let caught = world.value("caught");
  let x = world.value("x" + (caught + 1));
  let y = world.value("y" + (caught + 1));
  const period = world.value("period");
  const remaining = period - (world.tick % period) - 1;
  const height = y0 + (y1 - y0) * ((x - x0) / span);
  const aligned = Math.abs(height - y) <= world.value("margin");
  const finalBeat = caught + 1 === world.value("beats");
  showMark(world, CHECK, aligned && (remaining > 0 || finalBeat));
  showMark(world, CROSS, !aligned && remaining === 0);
  if (remaining === 0) {
    world.set("seconds", 0);
    if (!aligned) {
      world.set("miss", 1);
      return world.report("lost", caught);
    }
    caught += 1;
    world.set("caught", caught);
    if (caught === world.value("beats")) return world.report("won", caught);
    x = world.value("x" + (caught + 1));
    y = world.value("y" + (caught + 1));
  }
  world.set("seconds", Math.ceil((remaining || period) / 60));

  const orbit = world.value("orbit");
  for (let i = 0; i < GEM_COUNT; i++) {
    const gem = world.body(RING + i);
    if (!gem) return;
    const angle = 2 * Math.PI * i / GEM_COUNT;
    gem.place(x + orbit * Math.cos(angle), y + orbit * Math.sin(angle), gem.position.z);
  }
});
