// Pose the written meshes with recorded pivots and look for daylight at the joints.
//
//   node fit.mjs job.json
//
// The job names glTF files with their pivots, recorded poses and probes. A
// probe is a small ball at a joint. Rays from every side must meet the front
// of some surface before they reach the ball. Any that do not are reported
// with their picture and direction, so a failure can be rendered and seen.
import {readFileSync} from "node:fs"

const job = JSON.parse(readFileSync(process.argv[2], "utf8"))
const {sqrt, min, max, abs, cos, sin, PI} = Math

function accessor(doc, bytes, index) {
    const a = doc.accessors[index], view = doc.bufferViews[a.bufferView]
    const width = {SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16}[a.type]
    const offset = bytes.byteOffset + (view.byteOffset || 0) + (a.byteOffset || 0)
    const Kind = {5126: Float32Array, 5123: Uint16Array, 5125: Uint32Array}[a.componentType]
    const copy = bytes.buffer.slice(offset, offset + a.count*width*Kind.BYTES_PER_ELEMENT)
    return new Kind(copy)
}
function load(mesh) {
    const doc = JSON.parse(readFileSync(mesh.file, "utf8"))
    const bytes = Buffer.from(doc.buffers[0].uri.split(",")[1], "base64")
    const prim = doc.meshes[0].primitives[0]
    const out = {...mesh, p: accessor(doc, bytes, prim.attributes.POSITION), index: accessor(doc, bytes, prim.indices)}
    if (mesh.bones) {
        out.joints = accessor(doc, bytes, prim.attributes.JOINTS_0)
        out.weights = accessor(doc, bytes, prim.attributes.WEIGHTS_0)
        const root = doc.nodes[0].translation
        out.centres = doc.skins[0].joints.map(k => k ? doc.nodes[k].translation.map((v, i) => v + root[i]) : root)
    }
    return out
}
const meshes = job.meshes.map(load)
let total = 0
for (const m of meshes) { m.first = total; total += m.index.length/3 }
const P = new Float64Array(9*total)

function turn(q, x, y, z) {
    const [qx, qy, qz, qw] = q
    const tx = 2*(qy*z - qz*y), ty = 2*(qz*x - qx*z), tz = 2*(qx*y - qy*x)
    return [x + qw*tx + qy*tz - qz*ty, y + qw*ty + qz*tx - qx*tz, z + qw*tz + qx*ty - qy*tx]
}
function place(pose) {
    for (const m of meshes) {
        const count = m.p.length/3, w = new Float64Array(3*count), s = m.scale
        if (m.bones) {
            const frames = m.bones.map(id => pose[id])
            for (let v = 0; v < count; ++v) {
                let x = 0, y = 0, z = 0
                for (let k = 0; k < 4; ++k) {
                    const share = m.weights[4*v + k]
                    if (!share) continue
                    const j = m.joints[4*v + k], f = frames[j], c = m.centres[j]
                    const r = turn(f.slice(3), (m.p[3*v] - c[0])*s, (m.p[3*v+1] - c[1])*s, (m.p[3*v+2] - c[2])*s)
                    x += share*(f[0] + r[0]); y += share*(f[1] + r[1]); z += share*(f[2] + r[2])
                }
                w[3*v] = x; w[3*v+1] = y; w[3*v+2] = z
            }
        } else {
            const f = pose[m.owner]
            for (let v = 0; v < count; ++v) {
                const r = turn(f.slice(3), m.p[3*v]*s, m.p[3*v+1]*s, m.p[3*v+2]*s)
                w[3*v] = f[0] + r[0]; w[3*v+1] = f[1] + r[1]; w[3*v+2] = f[2] + r[2]
            }
        }
        for (let t = 0; t < m.index.length; ++t) {
            const v = m.index[t], o = 9*m.first + 3*t
            P[o] = w[3*v]; P[o+1] = w[3*v+1]; P[o+2] = w[3*v+2]
        }
    }
}

// A median-split tree over the triangles of one picture.
const order = new Uint32Array(total), centre = new Float64Array(3*total)
let nodes
function build() {
    for (let t = 0; t < total; ++t) {
        order[t] = t
        for (let a = 0; a < 3; ++a) centre[3*t + a] = (P[9*t + a] + P[9*t + 3 + a] + P[9*t + 6 + a])/3
    }
    nodes = []
    const split = (lo, hi) => {
        const box = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity]
        for (let k = lo; k < hi; ++k) for (let c = 0; c < 9; ++c) {
            const v = P[9*order[k] + c], a = c % 3
            if (v < box[a]) box[a] = v
            if (v > box[a + 3]) box[a + 3] = v
        }
        const id = nodes.length
        nodes.push({box, lo, hi, left: -1, right: -1})
        if (hi - lo > 8) {
            let axis = 0
            for (let a = 1; a < 3; ++a) if (box[a + 3] - box[a] > box[axis + 3] - box[axis]) axis = a
            const part = Array.from(order.subarray(lo, hi)).sort((x, y) => centre[3*x + axis] - centre[3*y + axis])
            order.set(part, lo)
            const mid = (lo + hi) >> 1
            nodes[id].left = split(lo, mid)
            nodes[id].right = split(mid, hi)
        }
        return id
    }
    split(0, total)
}
/** Whether a ray meets the front of any triangle before the limit. With either set, the
 *  nearest triangle of any facing instead, or -1. */
function blocked(ox, oy, oz, dx, dy, dz, limit, either = false) {
    let nearest = -1
    const stack = [0], ix = 1/dx, iy = 1/dy, iz = 1/dz
    while (stack.length) {
        const n = nodes[stack.pop()], b = n.box
        let t0 = (b[0] - ox)*ix, t1 = (b[3] - ox)*ix
        let lo = min(t0, t1), hi = max(t0, t1)
        t0 = (b[1] - oy)*iy; t1 = (b[4] - oy)*iy
        lo = max(lo, min(t0, t1)); hi = min(hi, max(t0, t1))
        t0 = (b[2] - oz)*iz; t1 = (b[5] - oz)*iz
        lo = max(lo, min(t0, t1)); hi = min(hi, max(t0, t1))
        if (hi < max(lo, 0) || lo > limit) continue
        if (n.left >= 0) { stack.push(n.left, n.right); continue }
        for (let k = n.lo; k < n.hi; ++k) {
            const o = 9*order[k]
            const ax = P[o], ay = P[o+1], az = P[o+2]
            const e1x = P[o+3] - ax, e1y = P[o+4] - ay, e1z = P[o+5] - az
            const e2x = P[o+6] - ax, e2y = P[o+7] - ay, e2z = P[o+8] - az
            const px = dy*e2z - dz*e2y, py = dz*e2x - dx*e2z, pz = dx*e2y - dy*e2x
            const det = e1x*px + e1y*py + e1z*pz
            if (either ? abs(det) < 1e-14 : det < 1e-14) continue     // seen from behind, or edge on
            const sx = ox - ax, sy = oy - ay, sz = oz - az
            const u = (sx*px + sy*py + sz*pz)/det
            if (u < 0 || u > 1) continue
            const qx = sy*e1z - sz*e1y, qy = sz*e1x - sx*e1z, qz = sx*e1y - sy*e1x
            const v = (dx*qx + dy*qy + dz*qz)/det
            if (v < 0 || u + v > 1) continue
            const t = (e2x*qx + e2y*qy + e2z*qz)/det
            if (t > 0 && t < limit) {
                if (!either) return true
                limit = t
                nearest = order[k]
            }
        }
    }
    return either ? nearest : false
}
const owner = triangle => meshes.findLast(m => m.first <= triangle).file.replace(/^.*\/|\.gltf$/g, "")

const dirs = []
for (let i = 0; i < job.rays; ++i) {
    const y = 1 - 2*(i + .5)/job.rays, r = sqrt(1 - y*y), a = i*2.399963229728653
    dirs.push([r*cos(a) || 1e-9, y || 1e-9, r*sin(a) || 1e-9])
}
const worst = {}, open = [], views = {}
let cast = 0
for (const {tick, pose} of job.poses) {
    place(pose)
    build()
    for (const probe of job.probes) {
        const f = pose[probe.body]
        const r = turn(f.slice(3), ...probe.offset)
        const c = [f[0] + r[0], f[1] + r[1], f[2] + r[2]]
        let count = 0
        for (const d of dirs) {
            ++cast
            const ox = c[0] + d[0]*job.reach, oy = c[1] + d[1]*job.reach, oz = c[2] + d[2]*job.reach
            if (blocked(ox, oy, oz, -d[0], -d[1], -d[2], job.reach - probe.radius)) continue
            ++count
            // Where the viewer stands in the frame of the joint: right, up and behind are positive.
            const q = f.slice(3), l = turn([-q[0], -q[1], -q[2], q[3]], d[0], d[1], d[2])
            const height = l[1] > .57 ? "above" : l[1] < -.57 ? "below" : "level"
            const side = abs(l[0]) > abs(l[2]) ? (l[0] > 0 ? "right" : "left") : (l[2] > 0 ? "behind" : "front")
            const struck = blocked(ox, oy, oz, -d[0], -d[1], -d[2], job.reach - probe.radius, true)
            const key = `${height} ${side}${struck >= 0 ? `, inside of ${owner(struck)}` : ""}`
            const tally = views[probe.name] ?? (views[probe.name] = {})
            tally[key] = (tally[key] ?? 0) + 1
            if (open.length < 400) open.push({tick, probe: probe.name, from: d.map(v => +v.toFixed(3)),
                                              local: l.map(v => +v.toFixed(3)), world: d[1] < -.57 ? "below" : "level"})
        }
        const w = worst[probe.name] ?? (worst[probe.name] = {open: 0, tick, pictures: 0})
        if (count) w.pictures += 1
        if (count > w.open) { w.open = count; w.tick = tick }
    }
}
process.stdout.write(JSON.stringify({rays: cast, triangles: total, worst, views, open}))
