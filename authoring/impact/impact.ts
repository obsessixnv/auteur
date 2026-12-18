// Copy this file beside your rules. All inputs are world-space measurements.
interface ImpactContact {
  readonly point: Vec3;
  readonly normal: Vec3;    // outward from the struck surface
  readonly direction: Vec3; // incoming motion relative to the surface
  readonly speed: number;    // metres per second
  readonly material: string;
  readonly kind?: string;
  readonly damage?: number;
  readonly tick?: number;
}

type ImpactResponse = "blood" | "water" | "chips" | "hotmetal";

interface ImpactOptions {
  /** Map an authored material to a response or disable it with null. */
  readonly materials?: { readonly [name: string]: ImpactResponse | null | undefined };
  /** Optional positional sounds, selected by block/parry, material, then response. */
  readonly sounds?: { readonly [name: string]: string | readonly string[] | undefined };
  /** Gain and ejection speed multipliers, both default to 1. */
  readonly gain?: number;
  readonly intensity?: number;
  /** Limit this call to emitImpacts. Leave room for other w.effect calls. */
  readonly limit?: number;
}

function impactResponse(hit: ImpactContact, options: ImpactOptions): ImpactResponse | undefined {
  if (hit.kind === "evade" || hit.speed <= 0) return;
  const override = options.materials?.[hit.material];
  if (override === null) return;
  if (override === "chips" || override === "water" || override === "hotmetal") return override;
  if (hit.kind === "block" || hit.kind === "parry") {
    return hit.material === "wood" ? "chips" : "hotmetal";
  }
  if (override === "blood" || hit.material === "flesh" || hit.material === "leather") {
    if (hit.kind !== undefined && hit.kind !== "hit") return;
    if (hit.damage !== undefined && hit.damage <= 0) return;
    return "blood";
  }
  switch (hit.material) {
    case "water": return "water";
    case "stone": case "wood": return "chips";
    case "metal": case "steel": case "plate": case "mail": return "hotmetal";
  }
}

function impactUnit(v: Vec3, fallback: Vec3): Vec3 {
  const size = Math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z);
  return size < 1e-8 ? fallback : { x: v.x / size, y: v.y / size, z: v.z / size };
}

/** Emit one response for one resolved contact, with no pending rule state. */
function emitImpact(w: World, hit: ImpactContact, options: ImpactOptions = {}): boolean {
  const mode = impactResponse(hit, options);
  const intensity = options.intensity ?? 1;
  if (!mode || intensity <= 0) return false;

  const n = impactUnit(hit.normal, { x: 0, y: 1, z: 0 });
  const d = impactUnit(hit.direction, n);
  const incidence = Math.min(0, d.x * n.x + d.y * n.y + d.z * n.z);
  // A cut carries liquid along the edge's path. Hard fragments rebound
  // out of the surface while retaining their tangential motion.
  const bias = mode === "blood" ? 0.12 : 0.22 - 1.72 * incidence;
  const direction = impactUnit({
    x: d.x + bias * n.x,
    y: d.y + bias * n.y + (mode === "water" ? 0.4 : 0.1),
    z: d.z + bias * n.z,
  }, n);
  const transfer = mode === "hotmetal" ? 1.15 : mode === "chips" ? 0.58 : 0.78;
  const speed = Math.min(18, Math.max(0.35, hit.speed * transfer * intensity));
  const p = hit.point;
  w.effect(mode === "blood" ? "pigment" : mode,
    { x: p.x + 0.006 * n.x, y: p.y + 0.006 * n.y, z: p.z + 0.006 * n.z },
    { x: speed * direction.x, y: speed * direction.y, z: speed * direction.z });

  const guard = hit.kind === "block" || hit.kind === "parry" ? options.sounds?.[hit.kind] : undefined;
  const cue = guard ?? options.sounds?.[hit.material] ?? options.sounds?.[mode];
  const gain = Math.min(1, (options.gain ?? 1) * Math.sqrt(Math.min(1, hit.speed / 12)));
  if (cue && gain > 0) {
    const seed = (hit.tick ?? w.tick) * 131 + Math.round(97 * p.x + 61 * p.y + 43 * p.z);
    const name = typeof cue === "string" ? cue : cue[Math.abs(seed) % cue.length];
    if (name) w.soundAt(name, p, gain);
  }
  return true;
}

/** Preserve report order and count only emitted launches against this call. */
function emitImpacts(w: World, contacts: readonly ImpactContact[], options: ImpactOptions = {}): number {
  const limit = Math.min(8, Math.floor(options.limit ?? 8));
  let count = 0;
  for (const hit of contacts) {
    if (count >= limit) break;
    if (emitImpact(w, hit, options)) count++;
  }
  return count;
}
