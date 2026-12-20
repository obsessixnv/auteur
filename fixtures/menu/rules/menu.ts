// Click a switch, type a profile name, then click Done. Or use the arrows,
// on / off and ok. The knobs and the outcome read the same settings.

const CURSOR = 10;
// From the top: the setting of each row, its rail and its knob.
const ROWS = [
  { setting: "sound", rail: 21, knob: 11 },
  { setting: "music", rail: 22, knob: 12 },
  { setting: "hints", rail: 23, knob: 13 },
];

rule("menu", (world) => {
  const me = world.player(1);
  const closed = world.outcome !== undefined;
  const row = world.value("row");
  const field = closed ? undefined : world.textField("profile", "Name", { x: 148, y: 306, width: 218, height: 32 });
  if (field?.changed) world.set("letters", [...field.text].length);
  const keys = !closed && !field?.focused && !field?.submitted;
  const to = row + Number(me.pressed("down")) - Number(me.pressed("up"));
  if (keys && to !== row && to >= 0 && to < ROWS.length) world.set("row", to);

  let count = 0;
  ROWS.forEach((r, n) => {
    const y = 93 + 67 * n;
    const was = world.value(r.setting);
    const caption = r.setting + (was ? "  ON" : " OFF");
    const button = world.button(r.setting, caption, { x: 192, y, width: 134, height: 40 });
    // The switches beside the buttons accept the same primary press.
    const px = me.value("pointer_x"), py = me.value("pointer_y");
    const switchHit = (me.held("pointer_click") || me.pressed("pointer_down"))
      && px >= 335 && px < 476 && py >= y && py < y + 40;
    let now = was;
    if (!closed && (button || switchHit)) {
      world.set("row", n);
      now = 1 - was;
    } else if (keys && n === row) {
      if (me.pressed("on")) now = 1;
      if (me.pressed("off")) now = 0;
    }
    if (now !== was) world.set(r.setting, now);
    count += now;
  });
  const done = world.button("done", closed ? "Saved " + count : "Done", {
    x: closed ? 244 : 376, y: 306, width: closed ? 152 : 116, height: 32
  });
  if (!closed && (done || (keys && me.pressed("ok")))) world.report("done", count);
});

// Each piece is put where its value says: the knob at the left end of its
// rail when the setting is off and at the right end when it is on, the cursor
// beside the row it is on.
rule("show", (world) => {
  const cursor = world.body(CURSOR);
  ROWS.forEach((r, n) => {
    const rail = world.body(r.rail);
    const knob = world.body(r.knob);
    if (!rail || !knob || rail.shape.kind !== "box") return;
    const half = rail.shape.size.x / 2;
    const end = world.value(r.setting) === 1 ? half : -half;
    const x = rail.position.x + end;
    if (knob.position.x !== x) knob.place(x, rail.position.y, knob.position.z);
    if (cursor && world.value("row") === n && cursor.position.y !== rail.position.y) {
      cursor.place(cursor.position.x, rail.position.y, cursor.position.z);
    }
  });
});
