/// <reference path="../../shared/party.ts" />
// Four quadrants, each with a side jet and an end jet. Water follows
// the valve settings throughout the quadrant. Bubbles can change owners.
function swapped(level: number, bath: number, p: number) {
  // At first the whole team swaps together. In the last set two
  // different crews trade their pairs of hoses on each refill.
  if (level === 1) return false;
  if (level === 2) return bath % 2 === 0;
  return ([5,10,3,12,9,6,15,0][bath] & (1 << (p-1))) !== 0;
}
rule("tub", w => {
  const level = w.value("level");
  const bath = w.value("bath");
  const total = [1,3,8][level-1];
  const refill = w.value("refill");
  const t = party(w, "TUB CLUB", level === 1 ?
    "LEFT WASHES ACROSS / RIGHT WASHES DOWN OR UP" :
    "ARROW WASHES ACROSS / OTHER KEY WASHES UP OR DOWN",
    "SQUEAKY CLEAN!", "THE BATH IS TAKING OVER",
    ["ONE BATH", "THREE BATHS / SWAP HOSES", "EIGHT BATHS / MIXED HOSES"][level-1]);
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
  const rest = (level === 1 ? w.value("time") : level === 2 ? 1100 : 2100) - t;
  if (rest <= 0 && level > 1) return finish(w,false,w.value("washed"));
  if (refill >= 0) {
    if (t >= refill) {
      for (let i=0;i<4;i++) {
        w.add({id: 10+i, moves: true, shape: {kind:"ball", radius:w.value("foam")},
          position: {x: (i===0 || i===3 ? -1 : 1)*w.value("spawn_x"),
            y: (i<2 ? 1 : -1)*w.value("spawn_y"), z:0}});
      }
      w.set("refill",-1);
      w.sound("change");
    }
  }
  const drain = w.body(20);
  if (!drain || drain.shape.kind !== "ball") throw new Error("Missing plughole");
  let left = 0;
  const used = [0,0,0,0];
  for (let i = 0; i < 4; i++) {
    const blob = w.body(10 + i);
    if (!blob) continue;
    const {x,y} = blob.position;
    if (Math.hypot(x,y) < drain.shape.radius) {
      w.sound(i % 2 === 0 ? "left" : "right");
      w.remove(blob.id);
      continue;
    }
    left++;
    const zone = y >= 0 ? (x < 0 ? 0 : 1) : (x < 0 ? 3 : 2);
    const p = owner(w,zone);
    const swap = swapped(level,bath,p);
    const a = action(w,p,"left") && reaches(w,p,false);
    const b = action(w,p,"right") && reaches(w,p,true);
    const across = swap ? b && !a : a && !b;
    const along = swap ? a && !b : b && !a;
    if (across || along) used[p-1]++;
    const drag = w.value("drag"), power = w.value("jet");
    blob.push((across ? -Math.sign(x) * power : 0) - blob.velocity.x * drag,
      (along ? -Math.sign(y) * power : 0) - blob.velocity.y * drag, -blob.velocity.z);
  }
  for (let i = 0; i < 4; i++) {
    const p = owner(w,i);
    const key = swapped(level,bath,p) ? " >" : " <";
    panel(w,"pump" + i,"P" + p + key + (used[p-1] ? "!" : ""),
      i === 0 || i === 3 ? 32 : 534, i < 2 ? 77 : 184, 74);
  }
  panel(w,"foam",(bath+1) + "/" + total + (refill >= 0 ? "  REFILL" : "  FOAM " + left),226,8,208);
  panel(w,"time",Math.ceil(rest/60) + " SEC",442,8,190);
  if (refill >= 0) return;
  w.set("washed",4*bath+4-left);
  if (left === 0) {
    if (bath+1 === total) return finish(w,true,rest);
    w.set("bath",bath+1);
    w.set("refill",t + 80);
  } else if (rest <= 0) finish(w,false,4*bath+4-left);
});
