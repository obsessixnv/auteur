// The axle turns under a torque-limited drive. In neutral the free wheel
// sees a little drag. The brake shuts both sluices and drives toward rest.
function paddle(w:World,brake:boolean) {
  const pilot=w.player(1), rotor=w.body(12)!;
  const a=pilot.held("left"), d=pilot.held("right");
  const speed=rotor.angularVelocity.z;
  const angle=2*Math.atan2(rotor.rotation.z,rotor.rotation.w);
  const old=w.value("jet");
  const jet=brake || (a && d) ? 0 : a ? 30 : d ? -30 : old-Math.sign(old);
  if(jet*old<=0 && jet)w.sound("switch");
  if(brake && !w.value("brake"))w.sound("click");
  w.set("brake",Number(brake));
  w.set("jet",jet);
  w.set("angle",angle);
  w.set("speed",speed);
  w.motor(13,0,brake?0:jet?Math.sign(jet)*w.value("drive"):speed*.98);
  return {angle,speed,jet};
}
