// Copy beside motion.ts and the table emitted by the stain_bindings example.
// The mesh is consulted only at contact. Every later pose uses the same
// material point, even when the original joint is no longer near the stain.
interface ImpactBinding {
  readonly parts: readonly number[];
  /** Still pose these joints, but transfer their own contacts to fixed gear. */
  readonly mounted?: readonly number[];
  readonly centres: readonly (readonly number[])[];
  readonly blocks: readonly {
    readonly spheres: readonly number[];
    readonly groups: readonly {
      readonly spheres: readonly number[];
      readonly triangles: string;
    }[];
  }[];
}

interface ImpactProjection {
  readonly distance: number;
  readonly front: boolean;
  readonly point: Vec3;
  readonly velocity: Vec3;
}

function impactTriple(a: readonly number[], i = 0): Vec3 {
  return motionVec(a[i], a[i+1], a[i+2]);
}

// Bound each group by the union of the transformed joint spheres' boxes.
// All weighted blends fall inside this convex box, up to weight rounding.
function impactInReach(poses: number[][], spheres: readonly number[], p: Vec3, span: Vec3): boolean {
  let x = Infinity, y = Infinity, z = Infinity, u = -Infinity, v = -Infinity, w = -Infinity;
  for (let i = 0; i < spheres.length; i += 5) {
    const m = poses[spheres[i]];
    const px = spheres[i+1], py = spheres[i+2], pz = spheres[i+3];
    const a = m[0]*px + m[1]*py + m[2]*pz + m[3];
    const b = m[4]*px + m[5]*py + m[6]*pz + m[7];
    const c = m[8]*px + m[9]*py + m[10]*pz + m[11];
    const r = spheres[i+4] + .00002 * (1 + Math.max(Math.abs(a), Math.abs(b), Math.abs(c)));
    x = Math.min(x, a-r); y = Math.min(y, b-r); z = Math.min(z, c-r);
    u = Math.max(u, a+r); v = Math.max(v, b+r); w = Math.max(w, c+r);
  }
  return x <= p.x+span.x && y <= p.y+span.y && z <= p.z+span.z &&
         u >= p.x-span.x && v >= p.y-span.y && w >= p.z-span.z;
}

function impactPoseVertex(vertex: number[], poses: number[][]): Vec3 {
  const px = vertex[0], py = vertex[1], pz = vertex[2];
  let x = 0, y = 0, z = 0;
  for (let i = 3; i < vertex.length; i += 2) {
    const m = poses[vertex[i]], weight = vertex[i+1];
    x += (m[0]*px + m[1]*py + m[2]*pz + m[3]) * weight;
    y += (m[4]*px + m[5]*py + m[6]*pz + m[7]) * weight;
    z += (m[8]*px + m[9]*py + m[10]*pz + m[11]) * weight;
  }
  return motionVec(x,y,z);
}

function impactCandidates(binding: ImpactBinding, poses: number[][], point: Vec3, span: Vec3) {
  const near: string[] = [];
  for (const block of binding.blocks) {
    if (!impactInReach(poses,block.spheres,point,span)) continue;
    for (const group of block.groups) {
      if (impactInReach(poses,group.spheres,point,span)) near.push(group.triangles);
    }
  }
  return near;
}

// Pull tangential motion back through both edges, including any shear.
// Preserve the speed and angle of incidence for the deposit footprint.
function impactPull(a: Vec3, b: Vec3, c: Vec3, ab: Vec3, ac: Vec3,
                    velocity: Vec3, u: number, v: number): { point: Vec3, velocity: Vec3 } {
  const x = motionSub(b,a), y = motionSub(c,a);
  const n = motionUnit(motionCross(ab,ac));
  const rest = motionUnit(motionCross(x,y));
  const along = motionDot(velocity, motionCross(ac,n));
  const across = motionDot(velocity, motionCross(n,ab));
  const local = motionAlong(motionMul(x,along), y,across);
  const normalSpeed = motionDot(velocity,n);
  const slip = motionLength(motionAlong(velocity,n,-normalSpeed));
  const tangent = motionUnit(local, motionUnit(x));
  return {
    point: motionAlong(motionAlong(a,x,u),y,v),
    velocity: motionAlong(motionMul(tangent,slip),rest,-Math.max(.00001,Math.abs(normalSpeed))),
  };
}

/** Project along the reported outward normal. The first face, including a
 * back face, occludes all later layers. An ambiguous over-budget query fails
 * as a whole. A contact never searches a different receiver. */
function projectImpact(binding: ImpactBinding, point: Vec3, normal: Vec3, velocity: Vec3,
                       at: (part: number) => MotionFrame | undefined,
                       reach = .09): ImpactProjection | undefined {
  if (!(reach > 0 && reach <= .09) || !motionFinite(point) || !motionFinite(normal) ||
      !motionFinite(velocity) || motionLength(normal) < 1e-8 || motionLength(velocity) < 1e-8 ||
      !Number.isFinite(motionLength(normal)) ||
      !Number.isFinite(Math.fround(motionDot(velocity,velocity)))) return;
  // Reuse a row-major 3x4 joint transform for every affected sphere
  // and vertex. The offset includes its inverse bind translation.
  const poses: number[][] = [];
  for (let i = 0; i < binding.parts.length; i++) {
    const body = at(binding.parts[i]);
    if (!body || !motionFinite(body.position)) return;
    const rotation = motionNormalize(body.rotation);
    const pivot = motionRotate(rotation, impactTriple(binding.centres[i]));
    const p = motionSub(body.position,pivot);
    const {x,y,z,w} = rotation;
    poses.push([1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), p.x,
                2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w), p.y,
                2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y), p.z]);
  }
  const dir = motionMul(motionUnit(normal),-1);
  const origin = motionAlong(point,dir,-reach);
  const span = motionMul(motionVec(Math.abs(dir.x), Math.abs(dir.y), Math.abs(dir.z)),reach);
  let best: ImpactProjection | undefined;
  let tested = 0;
  for (const triangles of impactCandidates(binding,poses,point,span)) {
    const [vertices, indices]: [number[][], number[]] = JSON.parse(triangles);
    tested += indices.length / 3;
    if (tested > 4096) return;
    const corners = vertices.map(vertex => impactPoseVertex(vertex,poses));
    for (let k = 0; k < indices.length; k += 3) {
      const i = indices[k], j = indices[k+1], l = indices[k+2];
      const a = corners[i], ab = motionSub(corners[j],a), ac = motionSub(corners[l],a);
      const h = motionCross(dir,ac), det = motionDot(ab,h);
      if (Math.abs(det) < 1e-12) continue;
      const rel = motionSub(origin,a), u = motionDot(rel,h) / det;
      if (u < -1e-7 || u > 1.0000001) continue;
      const q = motionCross(rel,ab), v = motionDot(dir,q) / det;
      if (v < -1e-7 || u+v > 1.0000001) continue;
      const distance = motionDot(ac,q) / det;
      if (distance < -1e-7 || distance > 2*reach+1e-7) continue;
      const front = det > 0;
      if (best && (distance > best.distance ||
          (distance === best.distance && (!front || best.front)))) continue;
      const material = impactPull(impactTriple(vertices[i]), impactTriple(vertices[j]),
                                  impactTriple(vertices[l]), ab, ac, velocity, u, v);
      best = {distance, front, point: material.point, velocity: material.velocity};
    }
  }
  if (best?.front) return best;
}

/** Returns true for an emitted surface mark, false for a miss, or undefined
 * for a body outside the table so the ordinary rigid path can handle it. */
function bindImpact(w: World, bindings: readonly ImpactBinding[], id: number, point: Vec3,
                    normal: Vec3, velocity: Vec3,
                    pose: (id: number) => MotionFrame | undefined = id => w.body(id),
                    reach = .09): boolean | undefined {
  const binding = bindings.find(b => b.parts.includes(id));
  if (!binding || binding.mounted?.includes(id)) return;
  const hit = projectImpact(binding,point,normal,velocity,pose,reach);
  if (!hit) return false;
  const centre = impactTriple(binding.centres[binding.parts.indexOf(id)]);
  w.stain(id, motionSub(hit.point,centre), hit.velocity);
  return true;
}
