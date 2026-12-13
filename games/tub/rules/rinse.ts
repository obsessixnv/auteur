/// <reference path="../../shared/party.ts" />
// Four quadrants, each with a side jet and an end jet. Water follows
// the valve settings throughout the quadrant. Bubbles can change owners.
rule("tub", w => {
  const t = party(w, "TUB CLUB", "LEFT WASHES ACROSS / RIGHT WASHES DOWN OR UP",
    "SQUEAKY CLEAN!", "THE BATH IS TAKING OVER");
  // Buoyancy offsets gravity. The four operators carry their own weight.
  for (let i = 0; i < 4; i++) {
    const bubble = w.body(10+i);
    if (!bubble) continue;
    // Gravity accumulates over substeps. A whole tick of buoyancy
    // at its start would carry the foam up the screen in the menu.
    const holding = w.value("start") < 0;
    const rise = w.value(holding ? "resting" : "buoyancy");
    bubble.push(0,rise - (holding || t === 0 ? bubble.velocity.y : 0),0);
  }
  if (t < 0) return;
  for (let p=1;p<=w.value("crew");p++)
    operate(w,p,action(w,p,"left"),action(w,p,"right"));
  const rest = w.value("time") - t;
  const drain = w.body(20);
  if (!drain || drain.shape.kind !== "ball") throw new Error("Missing plughole");
  let left = 0;
  const used = [0,0,0,0];
  for (let i = 0; i < 4; i++) {
    const blob = w.body(10 + i);
    if (!blob) continue;
    const {x,y} = blob.position;
    if (Math.hypot(x,y) < drain.shape.radius) {
      w.remove(blob.id);
      continue;
    }
    left++;
    const zone = y >= 0 ? (x < 0 ? 0 : 1) : (x < 0 ? 3 : 2);
    const p = owner(w,zone);
    const across = action(w,p,"left") && reaches(w,p,false);
    const along = action(w,p,"right") && reaches(w,p,true);
    if (across || along) used[p-1]++;
    const drag = w.value("drag"), power = w.value("jet");
    blob.push((across ? -Math.sign(x) * power : 0) - blob.velocity.x * drag,
      (along ? -Math.sign(y) * power : 0) - blob.velocity.y * drag, -blob.velocity.z);
  }
  for (let i = 0; i < 4; i++) {
    const p = owner(w,i);
    panel(w,"pump" + i,"P" + p + (used[p-1] ? " ON" : ""),
      i === 0 || i === 3 ? 32 : 534, i < 2 ? 77 : 184, 74);
  }
  w.set("washed",4-left);
  panel(w,"foam","FOAM LEFT " + left,226,8,208);
  panel(w,"time",Math.ceil(rest/60) + " SEC",442,8,190);
  if (left === 0) w.report("won", rest);
  else if (rest <= 0) w.report("lost",4-left);
});
