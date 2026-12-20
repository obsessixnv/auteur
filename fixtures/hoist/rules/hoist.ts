// Both players hold the crate. Each contributes only their own axis.
// There is also a second set of controls for a shared keyboard.
rule("hoist", w => {
  const box = w.body(10), dock = w.body(11), bay = w.body(32);
  if (!box || !dock || !bay || box.shape.kind !== "box"
      || bay.shape.kind !== "box" || dock.shape.kind !== "box") return;
  const { x, y } = box.position;
  const vertical = w.body(30), horizontal = w.body(31);
  if (vertical) vertical.place(x, 0, vertical.position.z);
  if (horizontal) horizontal.place(0, y, horizontal.position.z);
  box.stop();
  if (w.outcome) {
    w.button("result", w.outcome.result === "won" ? "Docked" : "Load lost",
      {x: 215, y: 158, width: 210, height: 44});
    return;
  }

  const time = w.value("limit") - w.tick;
  const half = box.shape.size.x / 2;
  const fits = Math.abs(x) + half <= bay.shape.size.x / 2
    && Math.abs(y) + half <= bay.shape.size.y / 2;
  const docked = Math.abs(x - dock.position.x) + half <= dock.shape.size.x / 2
    && Math.abs(y - dock.position.y) + half <= dock.shape.size.y / 2;
  w.set("seconds", Math.ceil(time / 60));
  if (box.touching.length || !fits || time <= 0) return w.report("lost");
  if (docked) {
    w.set("docked", 1);
    return w.report("won", time);
  }

  const p = w.player(1), q = w.player(2);
  const a = p.held("grip"), b = q.held("grip") || p.held("second");
  w.set("p1", Number(a));
  w.set("p2", Number(b));
  if (!a || !b) return;
  const vx = Number(p.held("right")) - Number(p.held("left"));
  const vy = Number(q.held("up") || p.held("lift")) - Number(q.held("down") || p.held("lower"));
  box.push(vx * w.value("speed"), vy * w.value("speed"), 0);
});
