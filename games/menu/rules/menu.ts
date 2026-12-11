// Menu: three switches and a cursor.
//
// Player 1 presses `up` or `down` to move the cursor, `on` or `off` to set
// the switch of the cursor's row, and `ok` to close the menu. Closing reports
// the outcome `done` with the number of switches that are on.
//
// The settings are values. The bodies show them.

const CURSOR = 10;
// From the top: the setting of each row, its rail and its knob.
const ROWS = [
  { setting: "sound", rail: 21, knob: 11 },
  { setting: "music", rail: 22, knob: 12 },
  { setting: "hints", rail: 23, knob: 13 },
];

rule("menu", (world) => {
  if (world.outcome) return;
  const me = world.player(1);
  const row = world.value("row");
  const to = row + Number(me.pressed("down")) - Number(me.pressed("up"));
  if (to !== row && to >= 0 && to < ROWS.length) world.set("row", to);

  const setting = ROWS[row]!.setting;
  if (me.pressed("on")) world.set(setting, 1);
  if (me.pressed("off")) world.set(setting, 0);
  if (me.pressed("ok")) {
    world.report("done", ROWS.filter((r) => world.value(r.setting) === 1).length);
  }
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
