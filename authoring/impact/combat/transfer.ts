// Optional bridge for motion.ts, combat.ts and impact.ts. Call once after
// resolving the pose. The earlier picture is still available via w.body.
interface TransferOptions extends ImpactOptions {
  /** Choose which rigid surfaces receive contact pigment. Default both. */
  readonly transfer?: "zone" | "weapon" | "both";
}

function transferContact(w: World, actor: CombatFrame, hit: CombatContact,
                         weapon: boolean, speed: number): void {
  const id = weapon ? hit.weapon : hit.zone;
  const before = w.body(id);
  if (!before) throw Error("Missing transfer body " + id);
  // Frozen actors keep the last rendered pose. Fresh actors start at the
  // new pose, without sweeping from the previous spawn point.
  const end = actor.parts.find(p => p.id === id) ?? before;
  const start = actor.fresh ? end : before;
  const position = motionBlend(start.position, end.position, hit.time);
  const rotation = motionSlerp(motionNormalize(start.rotation), motionNormalize(end.rotation), hit.time);
  const inverse = motionInverse(rotation);
  const contact = weapon ? motionAlong(hit.point, hit.normal, hit.separation) : hit.point;
  const point = motionRotate(inverse, motionSub(contact, position));
  const incoming = motionMul(hit.direction, weapon ? -speed : speed);
  w.stain(id, point, motionRotate(inverse, incoming));
}

/** Emit all primary responses first, then transfer pigment with the remaining budget. */
function emitCombatImpacts(w: World, result: CombatResult, options: TransferOptions = {}): number {
  let count = emitImpacts(w, result.contacts, options);
  const limit = Math.min(8, Math.floor(options.limit ?? 8));
  const intensity = options.intensity ?? 1;
  if (count >= limit || intensity <= 0) return count;
  for (const hit of result.contacts) {
    if (impactResponse(hit, options) !== "blood") continue;
    const speed = Math.min(18, Math.max(0.35, hit.speed * intensity));
    for (const weapon of [false, true]) {
      if (count >= limit) return count;
      if (options.transfer === (weapon ? "zone" : "weapon")) continue;
      const owner = result.actors.find(f => f.actor.id === (weapon ? hit.attacker : hit.target));
      if (!owner) continue;
      transferContact(w, owner, hit, weapon, speed);
      count++;
    }
  }
  return count;
}
