// The generator supplies transferCount. Apply two fresh projections per
// tick until that many persistent marks are moving with the fabric.
rule("transfer", w => {
  const start = (w.tick - 24) * 2;
  if (start < 0 || start >= transferCount) return;
  for (let k = start; k < Math.min(start + 2, transferCount); k++) {
    const id = 19 + (k % 5) + 8 * (Math.floor(k / 5) % 4);
    const body = w.body(id)!;
    const p = motionLocal(body,motionVec(.086 * ((k * 17) % 3 - 1),.093 * ((k * 29) % 5 - 2)));
    const n = motionRotate(body.rotation, motionVec(0,0,1));
    const v = motionRotate(body.rotation, motionVec(7*Math.cos(k),4*Math.sin(k),-11));
    if (!bindImpact(w,impactBindings,id,p,n,v)) throw Error("missed contact " + k);
  }
});
