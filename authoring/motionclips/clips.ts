// Motion clips · version 1 for Auteur API 2. Requires motion version 1.
// Read-only performance data, sampled on the caller's clock. Parent indices
// precede their children. A parent of -1 denotes a scene root.
interface ClipNode extends MotionFrame { name: string; parent: number }
interface ClipRig { nodes: readonly ClipNode[] }
interface ClipCurve {
    curve: "STEP" | "LINEAR" | "CUBICSPLINE"
    times: readonly number[]
    values: readonly number[]
}
interface ClipTrack extends ClipNode {
    translation?: ClipCurve
    orientation?: ClipCurve
}
interface MotionClip extends ClipRig {
    name: string
    duration: number
    nodes: readonly ClipTrack[]
}
interface ClipPose extends ClipRig {
    local: readonly MotionFrame[]
    world: readonly MotionFrame[]
}
interface ClipDestination extends ClipNode {
    /** Name of the corresponding source node. Null keeps the local bind. */
    source?: string | null
    /** Multiplier for local translation relative to bind. Default 1 for
     * roots and 0 for children. Keep 0 on links of a fixed-length chain. */
    offsetScale?: number
}
interface ClipTarget extends ClipRig { nodes: readonly ClipDestination[] }
type ClipKey = string | number

function clipIndex(rig: ClipRig, key: ClipKey): number {
    const i = typeof key === "string" ? rig.nodes.findIndex(n => n.name === key) : key
    if (!Number.isSafeInteger(i) || i < 0 || i >= rig.nodes.length)
        throw Error("Missing clip node " + key)
    return i
}
function clipSocket(parent: MotionFrame, offset: MotionFrame): MotionFrame {
    return motionFrame(motionLocal(parent,offset.position),
        motionNormalize(motionCompose(parent.rotation,offset.rotation)))
}
/** Parent frame needed to place a local socket exactly at a world target. */
function clipMount(target: MotionFrame, offset: MotionFrame): MotionFrame {
    const q = motionCompose(target.rotation,motionInverse(offset.rotation))
    return motionFrame(motionSub(target.position,motionRotate(q,offset.position)),q)
}
function clipRelative(parent: MotionFrame, child: MotionFrame): MotionFrame {
    const q = motionInverse(parent.rotation)
    return motionFrame(motionRotate(q,motionSub(child.position,parent.position)),
        motionNormalize(motionCompose(q,child.rotation)))
}
function clipAssemble(rig: ClipRig, local: readonly MotionFrame[]): ClipPose {
    if (rig.nodes.length !== local.length) throw Error("Clip pose size differs from rig")
    const world: MotionFrame[] = []
    for (let i=0; i<local.length; ++i) {
        const node = rig.nodes[i], parent = node.parent
        if (!Number.isSafeInteger(parent) || parent < -1 || parent >= i)
            throw Error("Clip parent must precede " + node.name)
        world.push(parent < 0 ? local[i] : clipSocket(world[parent],local[i]))
    }
    return {nodes:rig.nodes,local,world}
}
function clipBind(rig: ClipRig): ClipPose { return clipAssemble(rig,rig.nodes) }
function clipPlace(pose: ClipPose, origin: MotionFrame): ClipPose {
    return clipAssemble(pose,pose.local.map((p,i) =>
        pose.nodes[i].parent < 0 ? clipSocket(origin,p) : p))
}

/** STEP holds through the last key at or before seconds. LINEAR rotations
 * follow the shortest arc. Cubic tangents are derivatives per second, in
 * the signed components authored in glTF. Normalize after evaluation. */
function clipValue(track: ClipCurve, seconds: number, width: number): number[] {
    const times = track.times, v = track.values, curve = track.curve
    let low = 0, high = times.length
    while (low < high) {
        const mid = Math.floor((low+high)/2)
        if (times[mid] <= seconds) low = mid+1
        else high = mid
    }
    const i = Math.max(0,low-1), cubic = curve === "CUBICSPLINE"
    const a = (cubic ? 3*i+1 : i)*width, b = a + (cubic ? 3 : 1)*width
    if (curve === "STEP" || seconds <= times[i] || low === times.length)
        return v.slice(a,a+width)
    const span = times[low]-times[i]
    const t = (seconds-times[i])/span
    if (curve === "LINEAR" && width === 4) {
        const q = (k: number) => motionQuat(v[k],v[k+1],v[k+2],v[k+3])
        const r = motionSlerp(q(a),q(b),t)
        return [r.x,r.y,r.z,r.w]
    }
    const result: number[] = []
    const mix = cubic ? t*t*(3-2*t) : t
    const leave = span*t*(1-t)*(1-t), arrive = span*t*t*(t-1)
    for (let j=0; j<width; ++j) {
        let x = motionMix(v[a+j],v[b+j],mix)
        if (cubic) x += leave * v[a+width+j] + arrive * v[b-width+j]
        result.push(x)
    }
    return result
}
function clipSample(clip: MotionClip, seconds: number): ClipPose {
    if (!Number.isFinite(seconds)) throw Error("Clip time must be finite")
    const local = clip.nodes.map(node => {
        let p = node.position, q = node.rotation
        if (node.translation) {
            const v = clipValue(node.translation,seconds,3)
            p = motionVec(v[0],v[1],v[2])
        }
        if (node.orientation) {
            const a = clipValue(node.orientation,seconds,4)
            q = motionNormalize(motionQuat(a[0],a[1],a[2],a[3]))
        }
        return motionFrame(p,q)
    })
    return clipAssemble(clip,local)
}
/** Match the timeline's first and last sample convention. A sequence of N
 * time intervals has N+1 pictures including the starting pose. */
function clipAt(clip: MotionClip, picture: number, count: number): ClipPose {
    if (!Number.isSafeInteger(count) || count < 2) throw Error("A clip needs at least two pictures")
    return clipSample(clip, clip.duration * motionClamp(picture/(count-1)))
}
/** Compute this once at export. Each entry is displacement from picture 0
 * along the supplied axis in source space. Keep the signed return motion. */
function clipTravel(clip: MotionClip, root: ClipKey, intervals: number,
                    axis: Vec3 = motionVec(0,0,-1)): number[] {
    const length = motionLength(axis)
    if (!Number.isSafeInteger(intervals) || intervals < 1 ||
        !Number.isFinite(length) || length < 1e-8) throw Error("Invalid clip travel request")
    const joint = clipIndex(clip,root), direction = motionUnit(axis)
    const start = clipSample(clip,0).world[joint].position
    const distances = [0]
    for (let i=1; i<=intervals; ++i) {
        const p = clipAt(clip,i,intervals+1).world[joint].position
        distances.push(motionDot(motionSub(p,start),direction))
    }
    return distances
}

/** Match a reference performance to a new bind. Transfer each joint's
 * rotation relative to its world bind, then reconstruct local rotations.
 * Destination offsets keep the target link lengths. Basis converts the
 * source's facing convention into the target frame. */
function clipRetarget(pose: ClipPose, target: ClipTarget, basis = motionQuat()): ClipPose {
    const from = clipBind(pose), into = clipBind(target)
    const lookup = new Map<string,number>()
    for (let i=0; i<from.nodes.length; ++i) lookup.set(from.nodes[i].name,i)
    if (lookup.size !== from.nodes.length ||
        new Set(target.nodes.map(node => node.name)).size !== target.nodes.length)
        throw Error("Duplicate clip node name")
    const local: MotionFrame[] = [], world: MotionFrame[] = []
    const change = motionNormalize(basis), undo = motionInverse(change)
    for (let i=0; i<target.nodes.length; ++i) {
        const node = target.nodes[i], parent = node.parent
        const base = parent < 0 ? undefined : world[parent]
        const scale = node.offsetScale ?? (parent < 0 ? 1 : 0)
        if (!Number.isFinite(scale)) throw Error("Expected a finite offset scale")
        let p = node.position, q = node.rotation
        if (node.source !== null) {
            const name = node.source ?? node.name, j = lookup.get(name)
            if (j === undefined) throw Error("Missing clip source " + name)
            const rotation = motionCompose(pose.world[j].rotation,motionInverse(from.world[j].rotation))
            const delta = motionCompose(change,motionCompose(rotation,undo))
            const desired = motionCompose(delta,into.world[i].rotation)
            q = motionNormalize(base ? motionCompose(motionInverse(base.rotation),desired) : desired)
            if (scale) {
                const f = from.nodes[j].parent, d = motionSub(pose.local[j].position,from.local[j].position)
                const original = f < 0 ? d : motionRotate(from.world[f].rotation,d)
                const shift = motionRotate(change,original)
                const offset = parent < 0 ? shift : motionRotate(motionInverse(into.world[parent].rotation),shift)
                p = motionAlong(p,offset,scale)
            }
        }
        const frame = motionFrame(p,q)
        local.push(frame)
        world.push(base ? clipSocket(base,frame) : frame)
    }
    return {nodes:target.nodes,local,world}
}
/** Blend in local space so a bent chain does not shorten. Mask entries
 * scale this layer per joint, including zero for an untouched branch. */
function clipBlend(a: ClipPose, b: ClipPose, weight: number,
                   mask?: readonly number[]): ClipPose {
    if (a.nodes.length !== b.nodes.length || mask && mask.length !== a.nodes.length)
        throw Error("Clip layers need the same rig and mask length")
    if (!Number.isFinite(weight)) throw Error("Clip weight must be finite")
    if (mask) for (const w of mask)
        if (!Number.isFinite(w)) throw Error("Clip mask must be finite")
    const local = a.local.map((base,i) => {
        if (a.nodes[i].parent !== b.nodes[i].parent || a.nodes[i].name !== b.nodes[i].name)
            throw Error("Mismatched clip layers at joint " + i)
        const t = motionClamp(weight*(mask ? mask[i] : 1)), next = b.local[i]
        return motionFrame(motionBlend(base.position,next.position,t),
                           motionSlerp(base.rotation,next.rotation,t))
    })
    return clipAssemble(a,local)
}

function clipAim(before: Vec3, after: Vec3, guide: Vec3): Quat {
    const a = motionUnit(before), b = motionUnit(after), axis = motionCross(a,b)
    const cos = motionDot(a,b)
    if (cos < -.9999999999) {
        const sin = motionLength(axis)
        if (sin >= 1e-10) return motionAxis(axis,Math.atan2(sin,cos))
        const fallback = motionCross(a, Math.abs(a.x) < .8 ? motionVec(1) : motionVec(0,1))
        const pole = motionUnit(motionCross(a,guide),motionUnit(fallback))
        return motionAxis(pole,Math.PI)
    }
    return motionNormalize(motionQuat(axis.x,axis.y,axis.z,1+cos))
}
/** Solve the end joint and its two immediate parents, keeping the twist
 * from the sampled pose and moving all descendants with their parents.
 * Reach is bounded. Compare the returned end position to goal for error. */
function clipReach(pose: ClipPose, end: ClipKey, goal: MotionFrame,
                   guide?: Vec3, bend = .03): ClipPose {
    const i = clipIndex(pose,end), h = pose.nodes[i].parent
    if (h < 0 || pose.nodes[h].parent < 0) throw Error("Expected a two-link chain for " + end)
    const j = pose.nodes[h].parent, parent = pose.nodes[j].parent
    const upper = pose.world[j], lower = pose.world[h], tip = pose.world[i]
    const a = motionSub(lower.position,upper.position), b = motionSub(tip.position,lower.position)
    const pole = guide ?? a
    const chain = motionHinge(upper.position,goal.position,pole,motionLength(a),motionLength(b),bend)
    const up = motionCompose(clipAim(a,motionSub(chain.joint,upper.position),pole),upper.rotation)
    const down = motionCompose(clipAim(b,motionSub(chain.end,chain.joint),pole),lower.rotation)
    const local = [...pose.local]
    const set = (k: number, p: Quat, q: Quat) => {
        local[k] = motionFrame(local[k].position,motionNormalize(motionCompose(motionInverse(p),q)))
    }
    set(j,parent < 0 ? motionQuat() : pose.world[parent].rotation,up)
    set(h,up,down)
    set(i,down,goal.rotation)
    return clipAssemble(pose,local)
}
