// Hanging cloth for a dressed actor. Written into a project's rules by
// `authoring.wardrobe dress --sway`. Each pivot sits on its parent and points
// along a damped pendulum that trails the parent's motion. State lives in
// world values named ws<ID>_*, so replay, restore and forks repeat it.
type WardrobeSwing = {id: number, parent: number, anchor: number[], length: number, down: number[],
    keep: number[] | null, stiffness: number, damping: number, limit: number, level: number}
const wardrobeSwings: readonly WardrobeSwing[] = WARDROBE_SWINGS

function wardrobeTurn(q: Quat, v: number[]): number[] {
    const tx = 2*(q.y*v[2] - q.z*v[1]), ty = 2*(q.z*v[0] - q.x*v[2]), tz = 2*(q.x*v[1] - q.y*v[0])
    return [v[0] + q.w*tx + q.y*tz - q.z*ty, v[1] + q.w*ty + q.z*tx - q.x*tz, v[2] + q.w*tz + q.x*ty - q.y*tx]
}
function wardrobeUnit(v: number[], fallback: number[]): number[] {
    const n = Math.hypot(v[0], v[1], v[2])
    return n > 1e-9 ? [v[0]/n, v[1]/n, v[2]/n] : fallback
}
/** The shortest turn that takes unit a to unit b, as x y z w. */
function wardrobeArc(a: number[], b: number[]): number[] {
    const d = a[0]*b[0] + a[1]*b[1] + a[2]*b[2]
    if (d < -.999999) {
        const side = wardrobeUnit(Math.abs(a[0]) < .9 ? [0, -a[2], a[1]] : [-a[2], 0, a[0]], [1, 0, 0])
        return [side[0], side[1], side[2], 0]
    }
    const q = [a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0], 1 + d]
    const n = Math.hypot(q[0], q[1], q[2], q[3])
    return [q[0]/n, q[1]/n, q[2]/n, q[3]/n]
}
function wardrobeMul(a: number[], b: Quat): number[] {
    return [a[3]*b.x + a[0]*b.w + a[1]*b.z - a[2]*b.y, a[3]*b.y - a[0]*b.z + a[1]*b.w + a[2]*b.x,
            a[3]*b.z + a[0]*b.y - a[1]*b.x + a[2]*b.w, a[3]*b.w - a[0]*b.x - a[1]*b.y - a[2]*b.z]
}

rule("wardrobe sway", w => {
    const dt = 1/60
    for (const s of wardrobeSwings) {
        const parent = w.body(s.parent), pivot = w.body(s.id)
        if (!parent || !pivot) continue
        const key = `ws${s.id}_`, q = parent.rotation
        const offset = wardrobeTurn(q, s.anchor)
        const at = [parent.position.x + offset[0], parent.position.y + offset[1], parent.position.z + offset[2]]
        const local = wardrobeTurn(q, s.down)
        const rest = wardrobeUnit([local[0]*(1 - s.level), local[1]*(1 - s.level) - s.level, local[2]*(1 - s.level)], local)
        let p: number[], v: number[], before: number[]
        if (w.value(key + "on") === 1) {
            p = [w.value(key + "px"), w.value(key + "py"), w.value(key + "pz")]
            v = [w.value(key + "vx"), w.value(key + "vy"), w.value(key + "vz")]
            before = [w.value(key + "ax"), w.value(key + "ay"), w.value(key + "az")]
        } else {
            p = [at[0] + rest[0]*s.length, at[1] + rest[1]*s.length, at[2] + rest[2]*s.length]
            v = [0, 0, 0]
            before = at
        }
        // The parent's pose is one tick old when this runs. Lead it by its last step,
        // unless that step was a jump such as a respawn.
        let step = [at[0] - before[0], at[1] - before[1], at[2] - before[2]]
        if (Math.hypot(step[0], step[1], step[2]) > .25) {
            step = [0, 0, 0]
            p = [at[0] + rest[0]*s.length, at[1] + rest[1]*s.length, at[2] + rest[2]*s.length]
            v = [0, 0, 0]
        }
        const lead = [at[0] + step[0], at[1] + step[1], at[2] + step[2]]
        for (let k = 0; k < 3; ++k) {
            const goal = lead[k] + rest[k]*s.length
            v[k] += (s.stiffness*(goal - p[k]) - s.damping*v[k])*dt
            p[k] += v[k]*dt
        }
        let d = wardrobeUnit([p[0] - lead[0], p[1] - lead[1], p[2] - lead[2]], rest)
        if (s.keep) {
            // Cloth lies on the body. It may lift away from it and may not pass through.
            const out = wardrobeTurn(q, s.keep)
            const have = d[0]*out[0] + d[1]*out[1] + d[2]*out[2], least = rest[0]*out[0] + rest[1]*out[1] + rest[2]*out[2]
            if (have < least) d = wardrobeUnit([d[0] + (least - have)*out[0], d[1] + (least - have)*out[1],
                                                d[2] + (least - have)*out[2]], rest)
        }
        const cosine = Math.min(1, d[0]*rest[0] + d[1]*rest[1] + d[2]*rest[2])
        if (cosine < Math.cos(s.limit)) {
            // Hold the swing at its limit, on the arc from rest toward where it wanted to go.
            const across = wardrobeUnit([d[0] - cosine*rest[0], d[1] - cosine*rest[1], d[2] - cosine*rest[2]], rest)
            const c = Math.cos(s.limit), n = Math.sin(s.limit)
            d = [c*rest[0] + n*across[0], c*rest[1] + n*across[1], c*rest[2] + n*across[2]]
        }
        const tip = [lead[0] + d[0]*s.length, lead[1] + d[1]*s.length, lead[2] + d[2]*s.length]
        for (let k = 0; k < 3; ++k) {
            // What the constraints took away is lost speed, not stored energy.
            v[k] += (tip[k] - p[k])/dt*.5
            p[k] = tip[k]
        }
        const along = v[0]*d[0] + v[1]*d[1] + v[2]*d[2]
        for (let k = 0; k < 3; ++k) v[k] -= along*d[k]
        const turn = wardrobeMul(wardrobeArc(local, d), q)
        pivot.place(lead[0], lead[1], lead[2])
        pivot.turn(turn[0], turn[1], turn[2], turn[3])
        w.set(key + "on", 1)
        w.set(key + "px", p[0]); w.set(key + "py", p[1]); w.set(key + "pz", p[2])
        w.set(key + "vx", v[0]); w.set(key + "vy", v[1]); w.set(key + "vz", v[2])
        w.set(key + "ax", at[0]); w.set(key + "ay", at[1]); w.set(key + "az", at[2])
    }
})
