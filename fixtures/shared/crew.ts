// Four real station operators. The keys request shoulder, elbow and
// waist torques. Read the resulting reach before a lever can engage.
function crewBase(p: number) {
  return 1000*p;
}
function operate(w: World, p: number, left: boolean, right: boolean) {
  const base = crewBase(p);
  const key = "hands"+p;
  const mask = Number(left)+2*Number(right);
  if (mask === w.value(key)) return;
  w.set(key,mask);
  w.motor(base+40,0.24*(Number(left)-Number(right)));
  for (let i=0;i<2;i++) {
    const active = i ? right : left;
    w.motor(base+53+10*i,active ? -1.05 : 0);
    w.motor(base+54+10*i,active ? -0.84 : 0);
  }
}
function reaches(w: World, p: number, right: boolean) {
  const base = crewBase(p);
  const chest = w.body(base+10)!;
  const hand = w.body(base+(right ? 34 : 24))!;
  return hand.position.z - chest.position.z > 0.075;
}
function leans(w: World, p: number) {
  const base = crewBase(p);
  const dx = w.body(base+10)!.position.x-w.body(base+12)!.position.x;
  return dx > 0.014 ? 1 : dx < -0.014 ? -1 : 0;
}
