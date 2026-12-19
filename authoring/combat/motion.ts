// Motion · version 1 for Auteur API 2. All vectors are in world metres
// unless described as local. Time between two recorded poses is one tick.
interface MotionFrame { position: Vec3; rotation: Quat }
interface MotionPart extends MotionFrame { id: number }
interface MotionCapsule { a: Vec3; b: Vec3; radius: number }
interface MotionSegment { a: Vec3; b: Vec3 }

function motionVec(x = 0, y = 0, z = 0): Vec3 { return {x, y, z} }
function motionFinite(v: Vec3): boolean {
    return Number.isFinite(v.x) && Number.isFinite(v.y) && Number.isFinite(v.z)
}
function motionAdd(a: Vec3, b: Vec3): Vec3 {
    return {x: a.x + b.x, y: a.y + b.y, z: a.z + b.z}
}
function motionSub(a: Vec3, b: Vec3): Vec3 {
    return {x: a.x - b.x, y: a.y - b.y, z: a.z - b.z}
}
function motionMul(a: Vec3, k: number): Vec3 {
    return {x: a.x * k, y: a.y * k, z: a.z * k}
}
function motionAlong(a: Vec3, b: Vec3, k: number): Vec3 {
    return {x: a.x + b.x * k, y: a.y + b.y * k, z: a.z + b.z * k}
}
function motionDot(a: Vec3, b: Vec3): number {
    return a.x * b.x + a.y * b.y + a.z * b.z
}
function motionCross(a: Vec3, b: Vec3): Vec3 {
    return {x: a.y * b.z - a.z * b.y, y: a.z * b.x - a.x * b.z, z: a.x * b.y - a.y * b.x}
}
function motionLength(a: Vec3): number { return Math.sqrt(motionDot(a, a)) }
function motionUnit(v: Vec3, fallback: Vec3 = motionVec(1)): Vec3 {
    const length = motionLength(v)
    return length < 1e-10 ? fallback : motionMul(v, 1 / length)
}
function motionClamp(v: number, lo = 0, hi = 1): number {
    return v < lo ? lo : v > hi ? hi : v
}
function motionMix(a: number, b: number, t: number): number { return a + (b - a) * t }
function motionBlend(a: Vec3, b: Vec3, t: number): Vec3 {
    return motionAlong(a, motionSub(b, a), t)
}
function motionSmooth(t: number, start = 0, end = 1): number {
    const x = motionClamp((t - start) / (end - start))
    return x * x * (3 - 2 * x)
}
function motionQuat(x = 0, y = 0, z = 0, w = 1): Quat { return {x, y, z, w} }
function motionNormalize(q: Quat): Quat {
    const n = Math.sqrt(motionDot(q, q) + q.w * q.w)
    if (!(n > 1e-12) || !Number.isFinite(n)) throw Error("Motion requires a finite nonzero rotation")
    return motionQuat(q.x / n, q.y / n, q.z / n, q.w / n)
}
function motionInverse(q: Quat): Quat { return motionQuat(-q.x, -q.y, -q.z, q.w) }
function motionCompose(a: Quat, b: Quat): Quat {
    return motionQuat(
        a.w*b.x + a.x*b.w + a.y*b.z - a.z*b.y,
        a.w*b.y + a.y*b.w + a.z*b.x - a.x*b.z,
        a.w*b.z + a.z*b.w + a.x*b.y - a.y*b.x,
        a.w*b.w - motionDot(a, b)
    )
}
function motionRotate(q: Quat, p: Vec3): Vec3 {
    const x = 2 * (q.y * p.z - q.z * p.y)
    const y = 2 * (q.z * p.x - q.x * p.z)
    const z = 2 * (q.x * p.y - q.y * p.x)
    return motionVec(
        p.x + q.w * x + q.y * z - q.z * y,
        p.y + q.w * y + q.z * x - q.x * z,
        p.z + q.w * z + q.x * y - q.y * x
    )
}
function motionAxis(axis: Vec3, angle: number): Quat {
    const v = motionMul(motionUnit(axis), Math.sin(angle * .5))
    return motionQuat(v.x, v.y, v.z, Math.cos(angle * .5))
}
function motionLocal(frame: MotionFrame, offset: Vec3): Vec3 {
    return motionAdd(frame.position, motionRotate(frame.rotation, offset))
}
function motionFrame(position: Vec3, rotation: Quat = motionQuat()): MotionFrame {
    return {position, rotation}
}
function motionYaw(angle: number): Quat {
    // Positive yaw looks right. The neutral frame looks along negative Z.
    return motionQuat(0, -Math.sin(angle * .5), 0, Math.cos(angle * .5))
}
/** Shortest angular travel, in world radians. Resolve half-turns as in 0054. */
function motionSpin(from: Quat, to: Quat): Vec3 {
    const q = motionCompose(to, motionInverse(from))
    const n = motionLength(q)
    if (n < 1e-12) return motionVec()
    const sign = (q.w || q.x || q.y || q.z) < 0 ? -1 : 1
    return motionMul(q, sign * 2 * Math.atan2(n, Math.abs(q.w)) / n)
}
function motionSlerp(a: Quat, b: Quat, t: number): Quat {
    const spin = motionSpin(a, b)
    return motionNormalize(motionCompose(motionAxis(spin, motionLength(spin) * t), a))
}

/** Closest pair on finite segments, including points and parallel overlaps. */
function motionClosest(first: MotionSegment, second: MotionSegment): MotionSegment {
    const u = motionSub(first.b, first.a), v = motionSub(second.b, second.a)
    const w = motionSub(first.a, second.a)
    const uu = motionDot(u, u), vv = motionDot(v, v)
    const uv = motionDot(u, v), uw = motionDot(u, w), vw = motionDot(v, w)
    const cross = motionCross(u, v)
    const det = motionDot(cross, cross)
    let s = 0, t = 0
    if (det > uu * vv * 1e-15) {
        s = motionClamp(motionDot(motionCross(v, w), cross) / det)
    }
    if (vv > 1e-24) t = motionClamp((uv * s + vw) / vv)
    if (uu > 1e-24) s = motionClamp((uv * t - uw) / uu)
    return {a: motionAlong(first.a, u, s), b: motionAlong(second.a, v, t)}
}

interface MotionWall {
    half: Vec3
    frame: MotionFrame
    path?: MotionPath
    offset?: Vec3
}
function motionWallClosest(edge: MotionSegment, wall: MotionWall): MotionSegment {
    // In the box frame, squared distance to the clamped point is a
    // quadratic between successive crossings of the six face planes.
    const inv = motionInverse(wall.frame.rotation)
    const p = motionRotate(inv, motionSub(edge.a, wall.frame.position))
    const d = motionRotate(inv, motionSub(edge.b, edge.a))
    const h = wall.half, cuts = [0, 1]
    const axes: (keyof Vec3)[] = ["x", "y", "z"]
    for (const axis of axes) {
        if (Math.abs(d[axis]) < 1e-12) continue
        for (const side of [-1, 1]) {
            const t = (side * h[axis] - p[axis]) / d[axis]
            if (t > 0 && t < 1) cuts.push(t)
        }
    }
    cuts.sort((a, b) => a - b)
    let best = Infinity, at = 0
    for (let i = 1; i < cuts.length; ++i) {
        const lo = cuts[i-1], hi = cuts[i], mid = (lo + hi) * .5
        let dd = 0, pd = 0, pp = 0
        for (const axis of axes) {
            const m = p[axis] + mid * d[axis]
            if (Math.abs(m) <= h[axis]) continue
            const a = p[axis] - (m < 0 ? -h[axis] : h[axis])
            dd += d[axis] * d[axis]
            pd += a * d[axis]
            pp += a * a
        }
        const t = dd > 1e-24 ? motionClamp(-pd / dd, lo, hi) : lo
        const squared = pp + t * (2 * pd + t * dd)
        if (squared < best) { best = squared; at = t }
    }
    const a = motionAlong(p, d, at)
    const b = motionVec(motionClamp(a.x, -h.x, h.x), motionClamp(a.y, -h.y, h.y),
                        motionClamp(a.z, -h.z, h.z))
    return {a: motionLocal(wall.frame, a), b: motionLocal(wall.frame, b)}
}

interface MotionPath {
    from: MotionFrame
    linear: Vec3
    angular: Vec3
    angle: number
    reach: number
}
interface MotionSweep extends MotionPath { shape: MotionCapsule }
type MotionTarget = MotionSweep | MotionWall

function motionPath(from: MotionFrame, to: MotionFrame, reach: number): MotionPath {
    const rotation = motionNormalize(from.rotation)
    const angular = motionSpin(rotation, motionNormalize(to.rotation))
    return {from: motionFrame(from.position, rotation), linear: motionSub(to.position, from.position),
            angular, angle: motionLength(angular), reach}
}

/** Describe the path of a local capsule from one picture to the next. */
function motionSweep(shape: MotionCapsule, from: MotionFrame, to = from): MotionSweep {
    if (!(shape.radius >= 0) || !Number.isFinite(shape.radius) || !motionFinite(shape.a)
        || !motionFinite(shape.b) || !motionFinite(from.position) || !motionFinite(to.position))
        throw Error("Expected a finite motion capsule and path")
    return {shape,...motionPath(from,to,Math.max(motionLength(shape.a),motionLength(shape.b)))}
}

/** Centred box poses. If supplied, offset is pivot to centre in local metres.
 * Interpolate the pivot so a hinged door swings along its true arc. */
function motionBox(half: Vec3, from: MotionFrame, to: MotionFrame, offset?: Vec3): MotionWall {
    if (!motionFinite(half) || Math.min(half.x,half.y,half.z)<=0 ||
        !motionFinite(from.position) || !motionFinite(to.position) || offset && !motionFinite(offset))
        throw Error("Expected positive box half extents and a finite motion path")
    const pivot = (f: MotionFrame) => {
        const q = motionNormalize(f.rotation)
        return motionFrame(offset ? motionSub(f.position,motionRotate(q,offset)) : f.position,q)
    }
    const span = offset ? motionVec(Math.abs(offset.x)+half.x,Math.abs(offset.y)+half.y,
                                   Math.abs(offset.z)+half.z) : half
    return {half,frame:motionFrame(from.position,motionNormalize(from.rotation)),offset,
            path:motionPath(pivot(from),pivot(to),motionLength(span))}
}

/** Use the dimensions of a world collider. A goal describes the new centre. */
function motionObstacle(body: Body, to?: MotionFrame, offset?: Vec3): MotionTarget {
    const shape = body.shape
    const frame = motionFrame(body.position, motionNormalize(body.rotation))
    if (shape.kind === "box") {
        const half = motionMul(shape.size,.5)
        return to ? motionBox(half,frame,to,offset) : {frame,half}
    }
    if (offset) throw Error("Only box colliders accept an offset pivot")
    const h = shape.kind === "capsule" ? shape.length * .5 : 0
    return motionSweep({a: motionVec(0, -h), b: motionVec(0, h), radius: shape.radius}, frame,to)
}
function motionAt(path: MotionPath, t: number): MotionFrame {
    const q = t && path.angle ? motionCompose(motionAxis(path.angular, t * path.angle),
                                                  path.from.rotation) : path.from.rotation
    return motionFrame(motionAlong(path.from.position,path.linear,t),q)
}
function motionBoxAt(box: MotionWall, t: number): MotionFrame {
    if (!t || !box.path) return box.frame
    const f = motionAt(box.path,t)
    return box.offset ? motionFrame(motionLocal(f,box.offset),f.rotation) : f
}
function motionSample(path: MotionSweep, t: number): MotionSegment {
    const frame = motionAt(path,t)
    return {a: motionLocal(frame, path.shape.a), b: motionLocal(frame, path.shape.b)}
}
function motionPointSpeed(path: MotionPath, t: number, point: Vec3): Vec3 {
    const p = motionAlong(path.from.position, path.linear, t)
    return motionMul(motionAdd(path.linear, motionCross(path.angular, motionSub(point, p))), 60)
}
interface MotionContact {
    /** First time of contact within this tick, 0 to 1. */
    time: number
    /** Target surface point and outward normal in world space. */
    point: Vec3
    normal: Vec3
    /** Relative velocity direction and speed at the contact, in m/s. */
    direction: Vec3
    speed: number
    /** Distance between the two surfaces in metres. Negative means overlap. */
    separation: number
}
interface MotionSample {
    time: number
    edge: MotionSegment
    body?: MotionSegment
    pair: MotionSegment
    gap: number
}
function motionWitness(edge: MotionSweep, target: MotionTarget, t: number): MotionSample {
    const a = motionSample(edge, t)
    const body = "shape" in target ? motionSample(target, t) : undefined
    const pair = "shape" in target ? motionClosest(a, body!) :
        motionWallClosest(a,target.path ? {frame:motionBoxAt(target,t),half:target.half} : target)
    const gap = motionLength(motionSub(pair.a, pair.b)) - edge.shape.radius
                - ("shape" in target ? target.shape.radius : 0)
    return {time: t, edge: a, body, pair, gap}
}
function motionClearance(s: MotionSample, n: Vec3, radius: number, target: MotionTarget): number {
    const near = Math.min(motionDot(s.edge.a, n), motionDot(s.edge.b, n))
    if (s.body) return near - Math.max(motionDot(s.body.a, n), motionDot(s.body.b, n)) - radius
    const box = target as MotionWall
    const frame = motionBoxAt(box,s.time)
    const d = motionRotate(motionInverse(frame.rotation), n)
    const support = Math.abs(d.x)*box.half.x + Math.abs(d.y)*box.half.y + Math.abs(d.z)*box.half.z
    return near - motionDot(frame.position, n) - support - radius
}

/** Continuous collision of two moving rigid capsules, or a capsule and a moving box.
 * Interpolate translations linearly and orientations by their shortest arcs.
 * A contact may be up to 0.1 mm clear on a tangent. */
function motionImpact(edge: MotionSweep, target: MotionTarget): MotionContact | undefined {
    const other = "shape" in target ? target : target.path
    const skin = "shape" in target ? target.shape.radius : 0
    const radius = edge.shape.radius + skin
    const rate = motionLength(other ? motionSub(edge.linear, other.linear) : edge.linear)
                 + edge.angle * edge.reach + (other ? other.angle * other.reach : 0)
    const bend = (edge.angle ** 2 * edge.reach + (other ? other.angle ** 2 * other.reach : 0)) / 8
    const start = motionWitness(edge, target, 0)
    if (start.gap > rate + 1e-9) return undefined

    function earliest(a: MotionSample, b: MotionSample): MotionSample | undefined {
        if (a.gap <= 1e-9) return a
        const dt = b.time - a.time
        // Lipschitz bound for the distance between two moving segments.
        if (a.gap + b.gap > rate * dt + 1e-9) return undefined
        // Any separating plane at either endpoint excludes the whole
        // interval if both chords clear it by more than their maximal
        // deflection. |p''| <= angular speed squared times pivot radius.
        const margin = bend * dt * dt + 1e-9
        if (a.gap > margin) {
            const n = motionUnit(motionSub(a.pair.a, a.pair.b))
            if (motionClearance(b, n, radius, target) > margin) return undefined
        }
        if (b.gap > margin) {
            const n = motionUnit(motionSub(b.pair.a, b.pair.b))
            if (motionClearance(a, n, radius, target) > margin) return undefined
        }
        if (rate * dt <= .000099 || dt <= 1e-12) return a.gap < b.gap ? a : b
        const mid = motionWitness(edge, target, (a.time + b.time) / 2)
        return earliest(a, mid) ?? earliest(mid, b)
    }
    const hit = start.gap <= 1e-9 ? start : earliest(start, motionWitness(edge, target, 1))
    if (!hit) return undefined
    const {time, pair} = hit
    const n0 = motionSub(pair.a, pair.b)
    const v0 = motionPointSpeed(edge, time, pair.a)
    const relative = other ? motionSub(v0, motionPointSpeed(other, time, pair.b)) : v0
    const normal = motionUnit(n0, motionUnit(motionMul(relative, -1)))
    const point = motionAlong(pair.b, normal, skin)
    const velocity = other ? motionSub(motionPointSpeed(edge, time, point),
                           motionPointSpeed(other, time, point)) : motionPointSpeed(edge, time, point)
    return {time, point, normal, direction: motionUnit(velocity, motionMul(normal, -1)),
            speed: motionLength(velocity), separation: hit.gap}
}

/** A sampled support point and its outward normal, in world space. */
interface MotionSurface { point: Vec3; normal: Vec3 }
type MotionGround = (near: Vec3) => MotionSurface | undefined
function motionFloor(w: World, near: Vec3, step = .32, ignore?: readonly number[]): MotionSurface | undefined {
    const ray = w.raycast(motionAdd(near, motionVec(0, step)), motionSub(near, motionVec(0, step)), ignore)
    return ray && ray.normal.y > .55 ? ray : undefined
}

function motionCarrier(target: MotionTarget): MotionPath | undefined {
    const path = "shape" in target ? target : target.path
    return path && (path.angle || path.linear.x || path.linear.y || path.linear.z) ? path : undefined
}

/** Rebase a moving target on a subinterval. A zero-length interval
 * freezes it at the supplied time for later spacing corrections. */
function motionWindow(target: MotionTarget, start: number, end=1): MotionTarget {
    if ((!start && end===1) || !motionCarrier(target)) return target
    if ("shape" in target)
        return motionSweep(target.shape,motionAt(target,start),motionAt(target,end))
    const pose = motionBoxAt(target,start)
    if (start===end) return {half:target.half,frame:pose}
    return motionBox(target.half,pose,motionBoxAt(target,end),target.offset)
}

type MotionPush = (index: number, contact: MotionContact, velocity: Vec3) => void

/** Sweep an upright capsule and slide along the walls. A moving barrier
 * contributes only its inward travel after contact. Floor height remains
 * a separate query. The callback sees target velocity in metres per second. */
function motionSlide(start: Vec3, goal: Vec3, height: number, radius: number,
                     walls: readonly MotionTarget[], push?: MotionPush): Vec3 {
    if (!walls.length) return goal
    let turns = 1
    for (const w of walls) {
        const path = motionCarrier(w)
        if (path) turns = Math.max(turns,Math.ceil(path.angle/.065))
    }
    if (turns===1) return motionSlip(start,goal,height,radius,walls,push)
    // The impact query covers the full arc. Split only the response to a
    // large turn, so the separating normal can change as a leaf swings.
    let position = start
    const step = motionMul(motionSub(goal,start),1/turns)
    for (let i=0;i<turns;++i) {
        const part = walls.map(w=>motionWindow(w,i/turns,(i+1)/turns))
        position = motionSlip(position,motionAdd(position,step),height,radius,part,
            push && ((index,hit,v)=>push(index,{...hit,time:(hit.time+i)/turns,
                speed:hit.speed*turns},motionMul(v,turns))))
    }
    return position
}

function motionSlip(start: Vec3, goal: Vec3, height: number, radius: number,
                    walls: readonly MotionTarget[], push?: MotionPush): Vec3 {
    const cap = {a: motionVec(0, radius), b: motionVec(0, height - radius), radius}
    let at = start, left = motionSub(goal, start), elapsed = 0
    for (let pass = 0; pass < 4; ++pass) {
        const path = motionSweep(cap, motionFrame(at), motionFrame(motionAdd(at, left)))
        let touch: MotionContact | undefined
        let index = 0
        for (let i=0;i<walls.length;++i) {
            const wall = motionWindow(walls[i],elapsed)
            const hit = motionImpact(path,wall)
            if (!hit || Math.abs(hit.normal.y) > .72 ||
                hit.separation > -.0001 && (motionCarrier(wall) ?
                    hit.speed*motionDot(hit.direction,hit.normal)>=0 : motionDot(hit.normal,left)>=0))
                continue
            if (!touch || hit.time < touch.time) { touch = hit; index = i }
        }
        if (!touch) return motionAdd(at, left)
        const normal = motionUnit(motionVec(touch.normal.x, 0, touch.normal.z))
        at = motionAlong(at, left, touch.time)
        at = motionAlong(at, normal, .0003 + Math.max(0, -touch.separation))
        left = motionMul(left, 1 - touch.time)
        const time = elapsed+(1-elapsed)*touch.time
        const carrier = motionCarrier(walls[index])
        let advance = 0
        if (carrier && elapsed<1) {
            const now = motionAt(carrier,time)
            const local = motionRotate(motionInverse(now.rotation),motionSub(touch.point,now.position))
            const end = motionLocal(motionAt(carrier,1),local)
            advance = Math.max(0,motionDot(normal,motionSub(end,touch.point)))
            if (push) push(index,{...touch,time,speed:touch.speed/(1-elapsed)},
                           motionPointSpeed(carrier,time,touch.point))
        }
        elapsed = time
        left = motionAlong(left, normal, Math.max(0, advance-motionDot(left, normal)))
    }
    return at
}

/** Pose local +Y along a limb with twist specified by a world right vector. */
function motionAlign(yAxis: Vec3, right: Vec3): Quat {
    const y = motionUnit(yAxis, motionVec(0, 1))
    const guide = Math.abs(y.z) > .85 ? motionVec(0, 1) : motionVec(0, 0, 1)
    const z = motionUnit(motionCross(right, y), motionUnit(motionCross(guide, y)))
    const x = motionCross(y, z)
    // Select the longest quaternion component to stay stable at a half turn.
    const d = x.x + y.y + z.z
    if (d > 0) return motionNormalize(motionQuat(y.z-z.y, z.x-x.z, x.y-y.x, 1+d))
    if (x.x >= y.y && x.x >= z.z)
        return motionNormalize(motionQuat(1+x.x-y.y-z.z, y.x+x.y, z.x+x.z, y.z-z.y))
    if (y.y >= z.z) return motionNormalize(motionQuat(x.y+y.x, 1+y.y-x.x-z.z, z.y+y.z, z.x-x.z))
    return motionNormalize(motionQuat(x.z+z.x, y.z+z.y, 1+z.z-x.x-y.y, x.y-y.x))
}

interface MotionChain {
    /** Actual hinge and reached endpoint. Compare end with the request to measure shortfall. */
    joint: Vec3
    end: Vec3
}
/** Two-bone IK. Pole is a bend direction, not a point. Preserve both lengths
 * even if the request is unreachable or lies on the bend guide. */
function motionHinge(start: Vec3, target: Vec3, pole: Vec3,
                     upper: number, lower: number, bend = .03): MotionChain {
    if (!(upper > 0 && lower > 0 && bend >= 0 && bend < Math.PI))
        throw Error("Invalid two-bone lengths or minimum bend")
    const v = motionSub(target, start)
    const direction = motionUnit(v, motionVec(0, -1))
    const span = Math.sqrt(upper*upper + lower*lower + 2*upper*lower*Math.cos(bend))
    const reach = motionClamp(motionLength(v), Math.max(1e-10, Math.abs(upper - lower)), span)
    const along = (upper * upper - lower * lower + reach * reach) / (2 * reach)
    const offset = Math.sqrt(Math.max(0, upper * upper - along * along))
    const normal = motionAlong(pole, direction, -motionDot(pole, direction))
    const fallback = motionCross(direction, Math.abs(direction.x) < .8 ? motionVec(1) : motionVec(0, 1))
    return {joint: motionAlong(motionAlong(start, direction, along),
                               motionUnit(normal, motionUnit(fallback)), offset),
            end: motionAlong(start, direction, reach)}
}

/** Cumulative share of a committed advance, also sampled by the foot planner. */
function motionAdvance(move: {kind: string; windup: number; active: number}, tick: number): number {
    const evade = move.kind === "evade"
    return motionSmooth(tick, evade ? 0 : move.windup * .48,
                        move.windup + move.active * (evade ? 1 : .55))
}

interface MotionTravel {
    /** Forward metres. For an evade, along the wish direction at launch. */
    advance?: number
    /** Alternative authored displacement. Start at zero and provide one
     * cumulative forward distance in metres at the end of each tick. */
    travel?: readonly number[]
}
type MotionTimedTravel = MotionTravel & {kind: string; windup: number; active: number}

/** Sample root travel for movement and for the next predicted heel plant.
 * Negative increments allow an authored weight shift or withdrawal. */
function motionTravel(move: MotionTimedTravel, tick: number): number {
    const path = move.travel
    if (!path) return (move.advance ?? 0) * motionAdvance(move,tick)
    const at = motionClamp(tick, 0, path.length-1)
    const i = Math.floor(at)
    return i+1 === path.length ? path[i] : motionMix(path[i],path[i+1],at-i)
}

function motionTravelDelta(move: MotionTimedTravel, from: number, to: number): number {
    if (move.travel) return motionTravel(move,to) - motionTravel(move,from)
    return (move.advance ?? 0) * (motionAdvance(move,to)-motionAdvance(move,from))
}
function motionValidTravel(move: MotionTimedTravel & {recovery: number}): boolean {
    const path = move.travel
    if (path === undefined) return move.advance === undefined || Number.isFinite(move.advance)
    if (move.advance !== undefined || !Array.isArray(path) || path[0] !== 0 ||
        path.length !== 1 + move.windup + move.active + move.recovery) return false
    let last = 0
    for (const distance of path) {
        if (!Number.isFinite(distance) || !Number.isFinite(distance-last)) return false
        last = distance
    }
    return true
}
