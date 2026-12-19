// Independent analytic controls. Three differently translated pivots
// stretch and shear the face. The local hit is still (.2,.3,0).
function checkClothProjection() {
  const triangle = [[0,0,0,0,1],[1,0,0,1,1],[0,1,0,2,1]];
  const group = {spheres:[0,0,0,0,0, 1,1,0,0,0, 2,0,1,0,0],
                 triangles:JSON.stringify([triangle,[0,1,2]])};
  const sheet = (groups: (typeof group)[]) => ({
    parts:[0,1,2],centres:[[0,0,0],[0,0,0],[0,0,0]],blocks:[{spheres:group.spheres,groups}],
  });
  const cloth = sheet([group]);
  const poses = [motionVec(.1,.15,.25),motionVec(.3,.8,.2),motionVec(-.1,.2,-.08)];
  const at = (i: number) => motionFrame(poses[i]);
  const a = poses[0], ab = motionSub(motionAdd(poses[1],motionVec(1)),a);
  const ac = motionSub(motionAdd(poses[2],motionVec(0,1)),a);
  const p = motionAlong(motionAlong(a,ab,.2),ac,.3);
  const n = motionUnit(motionCross(ab,ac));
  const v = motionAlong(motionMul(motionUnit(ab),6),n,-7);
  const hit = projectImpact(cloth,p,n,v,at);
  if (!hit || motionLength(motionSub(hit.point,motionVec(.2,.3))) > 1e-6 ||
      motionLength(motionSub(hit.velocity,motionVec(6,0,-7))) > 1e-6)
    throw Error("incorrect bind point or tangential slip");
  if (projectImpact(cloth,p,n,v,i => i === 1 ? undefined : at(i)) ||
      projectImpact(cloth,p,n,motionVec(),at) ||
      projectImpact(cloth,p,n,motionVec(0,0,1e100),at))
    throw Error("invalid contact");

  // The nearer panel faces away. A projection must stop there even if
  // the exposed face immediately behind it was tested first.
  const occluder = {...group, triangles:JSON.stringify([
    triangle.map(row => [row[0],row[1],.001,row[3],1]),[0,2,1]])};
  const origin = motionVec(.2,.3), axis = motionVec(0,0,1);
  const rest = () => motionFrame(motionVec());
  if (projectImpact(sheet([group,occluder]),origin,axis,v,rest))
    throw Error("projection crossed thin panel");
  const many = {...group, triangles:JSON.stringify([triangle,Array(32).fill([0,1,2]).flat()])};
  if (projectImpact(sheet(Array(129).fill(many)),origin,axis,v,rest))
    throw Error("partial over-budget projection");
}

// The wind rule moves 48 pivots. These contacts use only their displayed
// poses. They have no knowledge of the triangles' eventual destinations.
rule("dye", w => {
  if (w.tick === 0) checkClothProjection();
  if (w.tick === 36 || w.tick === 68) {
    const first = w.tick === 36, id = first ? 29 : 38;
    const pivot = w.body(id)!;
    const n = motionRotate(pivot.rotation, motionVec(0,0,1));
    const v = motionRotate(pivot.rotation, motionVec(-7,1.5,-11));
    const p = motionLocal(pivot, first ? motionVec(-.03,.12) : motionVec(.03,.10));
    if (!bindImpact(w,impactBindings,id,p,n,v)) throw Error("missed moving silk");
    if (bindImpact(w,impactBindings,id,p,motionMul(n,-1),v) !== false ||
        bindImpact(w,impactBindings,id,motionAlong(p,n,.3),n,v) !== false ||
        bindImpact(w,impactBindings,id,p,n,v,undefined,.1) !== false ||
        bindImpact(w,impactBindings,2,p,n,v) !== undefined)
      throw Error("bad projection passed");
  }
  if (w.tick === 93) w.set("mark",1);
});
