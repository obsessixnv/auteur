// The waist hinge corrects the measured roll against gravity. The other
// joints hold their neutral angles under the limits in the world.
rule("brace", w => {
  const chest = w.body(10);
  if (!chest) throw new Error("no torso");
  const q = chest.rotation;
  const roll = 2 * (q.w * q.z - q.x * q.y);
  w.motor(40, Math.max(-0.15, Math.min(0.15, -0.2 * roll)));
});
