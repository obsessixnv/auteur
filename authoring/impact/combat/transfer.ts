// Optional bridge for motion.ts, combat.ts and impact.ts. Call once after
// resolving the pose. The earlier picture is still available via w.body.
interface TransferOptions extends ImpactOptions {
  /** Choose which surfaces receive contact pigment. Default both. */
  readonly transfer?: "zone" | "weapon" | "both";
  /** Optional weighted-surface query. Undefined selects the rigid path. */
  readonly bind?: (w: World, id: number, point: Vec3, normal: Vec3, velocity: Vec3,
                   pose: (id: number) => MotionFrame | undefined) => boolean | undefined;
}

function transferContact(w: World, actor: CombatFrame, hit: CombatContact,
                         weapon: boolean, speed: number, bind?: TransferOptions["bind"]): boolean {
  const id = weapon ? hit.weapon : hit.zone;
  // Frozen actors keep the last rendered pose. Fresh actors start at the
  // new pose, without sweeping from the previous spawn point.
  const pose = (part: number): MotionFrame | undefined => {
    const before = w.body(part);
    if (!before) return;
    const end = actor.parts.find(p => p.id === part) ?? before;
    const start = actor.fresh ? end : before;
    return {
      position: motionBlend(start.position, end.position, hit.time),
      rotation: motionSlerp(motionNormalize(start.rotation), motionNormalize(end.rotation), hit.time),
    };
  };
  const contact = weapon ? motionAlong(hit.point, hit.normal, hit.separation) : hit.point;
  const incoming = motionMul(hit.direction, weapon ? -speed : speed);
  if (bind) {
    const normal = weapon ? motionMul(hit.normal, -1) : hit.normal;
    const bound = bind(w,id,contact,normal,incoming,pose);
    if (bound !== undefined) return bound;
  }
  const frame = pose(id);
  if (!frame) throw Error("Missing transfer body " + id);
  const inverse = motionInverse(frame.rotation);
  const point = motionRotate(inverse, motionSub(contact, frame.position));
  w.stain(id, point, motionRotate(inverse, incoming));
  return true;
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
      if (transferContact(w, owner, hit, weapon, speed, options.bind)) count++;
    }
  }
  return count;
}
