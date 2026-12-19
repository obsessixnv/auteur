// Paint one wardrobe atlas from charted rest surfaces. Colour, tangent
// normals and packed occlusion / roughness / metalness leave as three PNGs.
// Every length is in metres. Nothing here uses the clock or a random source.
import { readFileSync, writeFileSync } from "node:fs"
import { deflateSync } from "node:zlib"

const job = JSON.parse(readFileSync(process.argv[2], "utf8"))
const N = job.size
const {sin, cos, abs, min, max, sqrt, floor, round, PI, pow, exp, atan2, hypot} = Math
const TAU = 2*PI
const clip = x => x < 0 ? 0 : x > 1 ? 1 : x
const mix = (a, b, t) => a + (b - a)*t
const step = (x, a, b) => { const t = clip((x - a)/(b - a)); return t*t*(3 - 2*t) }
const fract = x => x - floor(x)
const lin = c => { c /= 255; return c <= .04045 ? c/12.92 : pow((c + .055)/1.055, 2.4) }
const enc = c => { c = clip(c); return 255*(c <= .0031308 ? 12.92*c : 1.055*pow(c, 1/2.4) - .055) }
const rgb = c => [lin(c[0]), lin(c[1]), lin(c[2])]

// ---------------------------------------------------------------- noise
function hash(i, j, k, s) {
    let h = Math.imul(i, 0x9e3779b1) ^ Math.imul(j, 0x85ebca77) ^ Math.imul(k, 0xc2b2ae3d) ^ Math.imul(s, 0x27d4eb2f)
    h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d)
    h = Math.imul(h ^ (h >>> 12), 0x297a2d39)
    return ((h ^ (h >>> 15)) >>> 0)/4294967296
}
/** Smooth value noise from -1 to 1. */
function noise3(x, y, z, s) {
    const i = floor(x), j = floor(y), k = floor(z)
    let u = x - i, v = y - j, w = z - k
    u = u*u*(3 - 2*u); v = v*v*(3 - 2*v); w = w*w*(3 - 2*w)
    const a = mix(mix(hash(i, j, k, s), hash(i+1, j, k, s), u), mix(hash(i, j+1, k, s), hash(i+1, j+1, k, s), u), v)
    const b = mix(mix(hash(i, j, k+1, s), hash(i+1, j, k+1, s), u), mix(hash(i, j+1, k+1, s), hash(i+1, j+1, k+1, s), u), v)
    return 2*mix(a, b, w) - 1
}
function fbm3(x, y, z, s, octaves) {
    let sum = 0, amp = .5, f = 1
    for (let o = 0; o < octaves; ++o) {
        sum += amp*noise3(x*f, y*f, z*f, s + 17*o)
        amp *= .5; f *= 2.03
    }
    return sum
}
/** Value noise on a lattice that repeats after px cells along x. */
function noise2(x, y, s, px) {
    const i = floor(x), j = floor(y)
    let u = x - i, v = y - j
    u = u*u*(3 - 2*u); v = v*v*(3 - 2*v)
    const w = px ? (n => ((n % px) + px) % px) : (n => n)
    return 2*mix(mix(hash(w(i), j, 7, s), hash(w(i+1), j, 7, s), u),
                 mix(hash(w(i), j+1, 7, s), hash(w(i+1), j+1, 7, s), u), v) - 1
}
/** Distances to the nearest and second feature point, in cells. */
const cell = {f1: 0, f2: 0, id: 0}
function worley2(x, y, s, px) {
    const i = floor(x), j = floor(y)
    let f1 = 9, f2 = 9, id = 0
    for (let b = -1; b <= 1; ++b) for (let a = -1; a <= 1; ++a) {
        let ci = i + a
        const cj = j + b
        const wi = px ? ((ci % px) + px) % px : ci
        const dx = ci + hash(wi, cj, 1, s) - x, dy = cj + hash(wi, cj, 2, s) - y
        const d = dx*dx + dy*dy
        if (d < f1) { f2 = f1; f1 = d; id = hash(wi, cj, 3, s) } else if (d < f2) f2 = d
    }
    cell.f1 = sqrt(f1); cell.f2 = sqrt(f2); cell.id = id
    return cell
}

// ---------------------------------------------------------------- occlusion
function loadScene(file) {
    const raw = readFileSync(file)
    const t = new Float32Array(raw.buffer, raw.byteOffset, raw.byteLength/4)
    const count = t.length/9
    const order = new Uint32Array(count), cx = new Float32Array(count*3)
    for (let i = 0; i < count; ++i) {
        order[i] = i
        for (let a = 0; a < 3; ++a) cx[3*i+a] = (t[9*i+a] + t[9*i+3+a] + t[9*i+6+a])/3
    }
    const nodes = []          // [minx,miny,minz,maxx,maxy,maxz,left|first,right|-count]
    function build(lo, hi) {
        const b = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity]
        const c = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity]
        for (let n = lo; n < hi; ++n) {
            const i = order[n]
            for (let a = 0; a < 3; ++a) {
                for (let v = 0; v < 3; ++v) {
                    const p = t[9*i+3*v+a]
                    if (p < b[a]) b[a] = p
                    if (p > b[3+a]) b[3+a] = p
                }
                const m = cx[3*i+a]
                if (m < c[a]) c[a] = m
                if (m > c[3+a]) c[3+a] = m
            }
        }
        const at = nodes.length
        nodes.push(b)
        if (hi - lo <= 4) { b.push(lo, lo - hi); return at }
        let axis = 0
        if (c[4]-c[1] > c[3]-c[0]) axis = 1
        if (c[5]-c[2] > c[3+axis]-c[axis]) axis = 2
        const mid = (c[axis] + c[3+axis])/2
        let i = lo, j = hi - 1
        while (i <= j) {
            if (cx[3*order[i]+axis] < mid) ++i
            else { const s = order[i]; order[i] = order[j]; order[j] = s; --j }
        }
        if (i === lo || i === hi) i = (lo + hi) >> 1
        const left = build(lo, i), right = build(i, hi)
        b.push(left, right)
        return at
    }
    if (count) build(0, count)
    const flat = new Float32Array(nodes.length*6), link = new Int32Array(nodes.length*2)
    nodes.forEach((n, i) => { flat.set(n.slice(0, 6), 6*i); link[2*i] = n[6]; link[2*i+1] = n[7] })
    return {t, order, flat, link, count}
}
const stack = new Int32Array(128)
/** Distance to the first surface along a unit ray, or reach if clear. */
function cast(scene, ox, oy, oz, dx, dy, dz, reach) {
    if (!scene.count) return reach
    const {t, order, flat, link} = scene
    const ix = 1/dx, iy = 1/dy, iz = 1/dz
    let best = reach, top = 0
    stack[top++] = 0
    while (top) {
        const n = stack[--top], o = 6*n
        let t0 = (flat[o] - ox)*ix, t1 = (flat[o+3] - ox)*ix
        let lo = min(t0, t1), hi = max(t0, t1)
        t0 = (flat[o+1] - oy)*iy; t1 = (flat[o+4] - oy)*iy
        lo = max(lo, min(t0, t1)); hi = min(hi, max(t0, t1))
        t0 = (flat[o+2] - oz)*iz; t1 = (flat[o+5] - oz)*iz
        lo = max(lo, min(t0, t1)); hi = min(hi, max(t0, t1))
        if (hi < 0 || lo > hi || lo > best) continue
        const a = link[2*n], b = link[2*n+1]
        if (b >= 0) { stack[top++] = a; stack[top++] = b; continue }
        for (let k = a; k < a - b; ++k) {
            const i = 9*order[k]
            const ax = t[i], ay = t[i+1], az = t[i+2]
            const e1x = t[i+3]-ax, e1y = t[i+4]-ay, e1z = t[i+5]-az
            const e2x = t[i+6]-ax, e2y = t[i+7]-ay, e2z = t[i+8]-az
            const px = dy*e2z - dz*e2y, py = dz*e2x - dx*e2z, pz = dx*e2y - dy*e2x
            const det = e1x*px + e1y*py + e1z*pz
            if (det > -1e-12 && det < 1e-12) continue
            const inv = 1/det, sx = ox-ax, sy = oy-ay, sz = oz-az
            const u = (sx*px + sy*py + sz*pz)*inv
            if (u < 0 || u > 1) continue
            const qx = sy*e1z - sz*e1y, qy = sz*e1x - sx*e1z, qz = sx*e1y - sy*e1x
            const v = (dx*qx + dy*qy + dz*qz)*inv
            if (v < 0 || u + v > 1) continue
            const d = (e2x*qx + e2y*qy + e2z*qz)*inv
            if (d > 1e-5 && d < best) best = d
        }
    }
    return best
}
const scenes = (job.occluders || []).map(loadScene)
const RAYS = job.rays || 24, REACH = job.reach || .2, BIAS = job.bias ?? .007
// A fixed cosine-weighted set, turned by a per-point angle.
const dome = []
for (let i = 0; i < RAYS; ++i) {
    const r = sqrt((i + .5)/RAYS), a = i*2.399963229728653
    dome.push([r*cos(a), r*sin(a), sqrt(max(0, 1 - r*r))])
}
function occlusion(chart) {
    const {cols, rows} = chart, scene = scenes[chart.scene]
    // Shade in the spread pose when one is supplied.
    const p = chart.q || chart.p, n = chart.m || chart.n
    const out = new Float32Array(cols*rows).fill(1)
    if (!scene || !scene.count) return out
    for (let k = 0; k < cols*rows; ++k) {
        let nx = n[3*k], ny = n[3*k+1], nz = n[3*k+2]
        // Build a tangent frame and turn it by a hashed angle.
        let tx, ty, tz
        if (abs(nx) < .8) { tx = 0; ty = -nz; tz = ny } else { tx = nz; ty = 0; tz = -nx }
        const tl = hypot(tx, ty, tz); tx /= tl; ty /= tl; tz /= tl
        const bx = ny*tz - nz*ty, by = nz*tx - nx*tz, bz = nx*ty - ny*tx
        const turn = TAU*hash(k, chart.id, 5, job.seed), c = cos(turn), s = sin(turn)
        // Start clear of whatever lies directly on the surface: a strap or a
        // lapped plate would otherwise print a hard black patch.
        const ox = p[3*k] + nx*BIAS, oy = p[3*k+1] + ny*BIAS, oz = p[3*k+2] + nz*BIAS
        let shade = 0
        for (const d of dome) {
            const lx = d[0]*c - d[1]*s, ly = d[0]*s + d[1]*c
            const dx = lx*tx + ly*bx + d[2]*nx, dy = lx*ty + ly*by + d[2]*ny, dz = lx*tz + ly*bz + d[2]*nz
            const hit = cast(scene, ox, oy, oz, dx || 1e-9, dy || 1e-9, dz || 1e-9, REACH)
            if (hit < REACH) { const f = 1 - hit/REACH; shade += f*f*(3 - 2*f) }
        }
        out[k] = 1 - shade/RAYS
    }
    // The ray set is small. Average each sample with its neighbours.
    const smooth = new Float32Array(cols*rows)
    for (let j = 0; j < rows; ++j) for (let i = 0; i < cols; ++i) {
        let sum = 0, weight = 0
        for (let dj = -1; dj <= 1; ++dj) for (let di = -1; di <= 1; ++di) {
            const jj = j + dj
            let ii = i + di
            if (jj < 0 || jj >= rows) continue
            if (ii < 0 || ii >= cols) { if (!chart.wrap) continue; ii = (ii + cols - 1) % (cols - 1) }
            const w = (di ? 1 : 2)*(dj ? 1 : 2)
            sum += w*out[jj*cols + ii]; weight += w
        }
        smooth[j*cols + i] = sum/weight
    }
    return smooth
}
function curvature(chart) {
    const {cols, rows, p, n, wrap} = chart
    const out = new Float32Array(cols*rows)
    for (let j = 0; j < rows; ++j) for (let i = 0; i < cols; ++i) {
        const k = j*cols + i
        let sum = 0, count = 0
        for (const [a, b] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
            let ii = i + a
            const jj = j + b
            if (wrap) { if (ii < 0) ii = cols - 2; if (ii >= cols) ii = 1 }
            if (ii < 0 || ii >= cols || jj < 0 || jj >= rows) continue
            const m = jj*cols + ii
            const dx = p[3*m]-p[3*k], dy = p[3*m+1]-p[3*k+1], dz = p[3*m+2]-p[3*k+2]
            const dd = dx*dx + dy*dy + dz*dz
            if (dd < 1e-10) continue
            sum += ((n[3*m]-n[3*k])*dx + (n[3*m+1]-n[3*k+1])*dy + (n[3*m+2]-n[3*k+2])*dz)/dd
            ++count
        }
        out[k] = count ? sum/count : 0
    }
    return out
}

// ---------------------------------------------------------------- texel state
// Inputs of the current texel.
let X = 0, Y = 0, U = 0, V = 0, PX = 0, PY = 0, PZ = 0, NY = 0, AO = 1, CV = 0, EDGE = 1, TEX = .001
let CW = 1, CH = 1, WRAP = false, SEED = 0
// Outputs.
let R = 0, G = 0, B = 0, H = 0, RO = .5, ME = 0, OC = 1, AUX = 0

function grainOf(scale) { return hash(floor(X/TEX), floor(Y/TEX), scale, SEED) - .5 }
/** Repeat count for a pattern of the given pitch across a closed chart. */
function period(pitch) { return WRAP ? max(1, round(CW/pitch)) : 0 }
function fit(pitch) { return WRAP ? CW/max(1, round(CW/pitch)) : pitch }
/** Sparse straight scratches in chart space. Returns 0 to 1. */
function scratches(density, lean, seed) {
    let best = 0
    for (let layer = 0; layer < 2; ++layer) {
        const size = layer ? .013 : .031
        const gx = X/size, gy = Y/size, ci = floor(gx), cj = floor(gy)
        for (let b = -1; b <= 1; ++b) for (let a = -1; a <= 1; ++a) {
            const i = ci + a, j = cj + b
            if (hash(i, j, 11 + layer, seed) > density) continue
            const ox = i + hash(i, j, 12, seed), oy = j + hash(i, j, 13, seed)
            const angle = lean + (hash(i, j, 14, seed) - .5)*(hash(i, j, 18, seed) < .25 ? 3 : .7)
            const dx = cos(angle), dy = sin(angle)
            const half = .25 + .9*hash(i, j, 15, seed)**2
            const rx = gx - ox, ry = gy - oy
            const t = rx*dx + ry*dy
            if (abs(t) > half) continue
            const d = abs(rx*dy - ry*dx)*size
            const width = max(.55*TEX, .00012 + .00022*hash(i, j, 16, seed))
            const v = clip(1 - d/width)*clip(4*(1 - abs(t)/half))*(.4 + .6*hash(i, j, 17, seed))
            if (v > best) best = v
        }
    }
    return best
}
function tone(c, k) { R = c[0]*k; G = c[1]*k; B = c[2]*k }
function toward(c, t) { R = mix(R, c[0], t); G = mix(G, c[1], t); B = mix(B, c[2], t) }

// ---------------------------------------------------------------- materials
const materials = {
    /** Forged plate: planished, optionally coated, worn bright at the edges
     * and corroded where water sits. */
    metal(m) {
        const tint = m.tint, s = SEED
        const m1 = fbm3(PX*9, PY*9, PZ*9, s + 1, 3), m2 = fbm3(PX*37, PY*37, PZ*37, s + 2, 3)
        const m3 = fbm3(PX*160, PY*160, PZ*160, s + 3, 2), g = grainOf(1)
        const hammer = m.hammer ?? 7e-5
        H = hammer*(.62*noise3(PX*105, PY*105, PZ*105, s + 4) + .38*noise3(PX*52, PY*52, PZ*52, s + 5))
        const edge = 1 - step(EDGE, .0006, .0045 + .003*m2)
        const convex = clip(CV/70 - .1)
        const cavity = clip(1.25*(1 - AO) + clip(-CV/90))
        const wearAmt = m.wear ?? .5
        let wear = clip((edge*1.2 + convex*1.1 + .55*m2 + .3*m3 - .25)*(.35 + 1.3*wearAmt) - 1.3*cavity)
        const sc = scratches(.1 + .55*wearAmt, m.lean ?? 1.1, s + 6)*(m.scratch ?? 1)
        tone(tint, 1 + .09*m2 + .05*m3 + .05*g)
        RO = (m.rough ?? .36) + .09*m2 + .07*m3 + .1*g
        ME = 1
        if (m.coat) {
            // Oil black, bluing or paint survives in the hollows.
            const c = m.coat, thin = clip(wear*1.7 + sc*1.2 + .25*m1 - (c.hold ?? .1))
            const keep = 1 - step(thin, .25, .6)
            toward(c.colour, keep)
            R *= 1 + .12*m2*keep; G *= 1 + .12*m2*keep; B *= 1 + .12*m2*keep
            RO = mix(RO - .08, (c.rough ?? .5) + .1*m2 + .08*g, keep)
            ME = mix(1, c.metal ?? .6, keep)
            H += 1.2e-5*keep
        } else {
            // A grey film of old oil and oxide lies wherever nothing rubs.
            const film = clip(.45 + .7*m1 + .45*m2 + .9*cavity - 1.5*wear - .6*sc)*(m.film ?? .5)
            toward(m.filmColour ?? FILM, film*.62)
            RO += .17*film - .1*wear
            const bright = 1 + .16*wear + .2*sc
            R *= bright; G *= bright; B *= bright
        }
        H -= 1.6e-5*sc
        RO -= .08*sc
        const p = m.patina
        if (p && p.amount > 0) {
            // Streaks run with gravity on standing faces.
            const streak = noise3(PX*210, PY*7, PZ*210, s + 7)*clip(1 - abs(NY)*1.6)
            const speck = noise3(PX*420, PY*420, PZ*420, s + 8)
            let field = (p.amount*1.5 - 1.02) + .42*m1 + .6*m2 + .36*m3 + .34*speck + 1.0*cavity
                        + .3*streak - .7*wear - .6*sc
            const rust = step(field, 0, .46)
            const deep = step(field, .42, .95)
            toward(p.bloom, rust*(.55 + .25*m3))
            toward(p.deep, deep*.85)
            RO = mix(RO, (p.rough ?? .88) + .08*g, rust)
            ME = mix(ME, p.metal ?? .05, rust*(.75 + .25*deep))
            H += rust*(2.2e-5 + 1.8e-5*speck) + 2e-5*deep
            OC *= 1 - .12*rust
        }
        // Old oil and dust settle in the hollows and under laps.
        const grime = clip(cavity*1.1 + .2*m2 - .25)*(m.grime ?? .7)
        toward(m.dirt ?? DIRT, grime*.55)
        RO = mix(RO, .62, grime*.6)
        ME = mix(ME, .3, grime*.6)
        OC *= 1 - .25*grime
        AUX = wear
    },
    /** Vegetable-tanned hide with pores, flex creases, scuffs and slicked edges. */
    leather(m) {
        const s = SEED
        const m1 = fbm3(PX*8, PY*8, PZ*8, s + 1, 3), m2 = fbm3(PX*41, PY*41, PZ*41, s + 2, 3), g = grainOf(2)
        const size = max(m.grain ?? .0016, 3.4*TEX)
        const px = period(size)
        const c = worley2(X/(px ? CW/px : size), Y/size, s + 3, px)
        const furrow = 1 - step(c.f2 - c.f1, 0, .22)
        const fade = clip((size - 2.2*TEX)/(1.4*TEX))
        const crease = abs(fbm3(PX*34, PY*90, PZ*34, s + 4, 3))
        const fold = (1 - step(crease, 0, .09))*(m.crease ?? .6)
        const edge = 1 - step(EDGE, .0004, .0026)
        const convex = clip(CV/60)
        const cavity = clip(1.2*(1 - AO) + clip(-CV/80))
        const wearAmt = m.wear ?? .5
        const scuff = clip((convex*1.2 + .7*m2 + .5*fbm3(PX*120, PY*120, PZ*120, s + 5, 2) - .5)*(.4 + 1.5*wearAmt) - cavity)
        const sc = scratches(.05 + .3*wearAmt, m.lean ?? .4, s + 6)
        tone(m.colour, 1 + .2*m1 + .14*m2 + .1*g - .16*c.id*fade)
        H = -4.5e-5*furrow*fade - 1.4e-4*fold + 5e-5*m2 + 1.5e-5*g
        R *= 1 - .3*furrow*fade - .3*fold; G *= 1 - .32*furrow*fade - .32*fold; B *= 1 - .34*furrow*fade - .34*fold
        RO = (m.rough ?? .56) + .1*m2 + .1*g + .1*furrow*fade
        ME = 0
        // Raw fibre shows where the finish has rubbed through.
        toward(m.raw ?? RAW, clip(scuff*.75 + sc*.85))
        RO += .2*scuff + .12*sc
        H -= 2e-5*sc
        // A slicked, darker edge.
        const k = 1 - .45*edge
        R *= k; G *= k; B *= k
        RO -= .12*edge
        const grime = clip(cavity*1.2 + .25*m1 - .15)*(m.grime ?? .7)
        toward(m.dirt ?? DIRT, grime*.7)
        RO = mix(RO, .5, grime*.5)
        OC *= 1 - .28*grime - .2*fold
        AUX = scuff
    },
    /** Woven cloth. The threads keep a pitch the atlas can resolve. */
    cloth(m) {
        const s = SEED
        const m1 = fbm3(PX*6, PY*6, PZ*6, s + 1, 3), m2 = fbm3(PX*33, PY*33, PZ*33, s + 2, 3), g = grainOf(3)
        const pitch = max(m.pitch ?? .0014, 3.3*TEX)
        const pu = fit(pitch)
        const tx = X/pu, ty = Y/pitch
        const i = floor(tx), j = floor(ty), fx = tx - i, fy = ty - j
        const px = period(pitch)
        const wi = px ? ((i % px) + px) % px : i
        let over
        if (m.weave === "twill") over = (((i - j) % 4) + 4) % 4 < 2
        else if (m.weave === "herringbone") over = ((((floor(i/8) & 1) ? i + j : i - j) % 4) + 4) % 4 < 2
        else if (m.weave === "basket") over = ((floor(i/2) + floor(j/2)) & 1) === 0
        else over = ((i + j) & 1) === 0
        // The upper thread arches over the crossing and is round across.
        const a = over ? sin(PI*fy)*sqrt(max(0, 1 - (2*fx - 1)**2)) : sin(PI*fx)*sqrt(max(0, 1 - (2*fy - 1)**2))
        const slub = over ? hash(wi, 3, 21, s) + .5*noise2(ty*.13, wi*7.1, s + 9, 0)
                          : hash(5, j, 22, s) + .5*noise2(tx*.13, j*7.1, s + 10, 0)
        const relief = m.relief ?? 1
        const wrinkle = fbm3(PX*55, PY*24, PZ*55, s + 4, 3)
        H = relief*pitch*.16*(a - .5) + 2.2e-4*wrinkle*(m.wrinkle ?? .5) + 2e-5*g
        const base = over ? m.colour : (m.weft ?? m.colour)
        const fuzz = m.fuzz ?? .3
        tone(base, (1 + .17*m1 + .1*m2 + .16*(slub - .75) + (.1 + .25*fuzz)*g)*(.74 + .26*a))
        RO = (m.rough ?? .86) + .08*g
        ME = 0
        const cavity = clip(1.1*(1 - AO))
        const convex = clip(CV/50)
        // Sun and handling bleach the ridges.
        const fadeAmt = m.fade ?? .3
        const fade = clip((convex*.9 + .5*max(0, NY) + .6*m1 + .3*m2 - .35)*fadeAmt*1.6)
        const grey = (R + G + B)/3
        toward([mix(grey, 1, .22), mix(grey, 1, .2), mix(grey, 1, .16)], fade*.5)
        if (m.mud) {
            const level = m.mud.level ?? .3, depth = m.mud.depth ?? .25
            const wet = clip((level - PY)/depth + .45*m1 + .35*m2 + .2*g)
            const cover = step(wet, .25, .8)*(m.mud.amount ?? 1)
            toward(m.mud.colour ?? MUD, cover*.82)
            H = mix(H, 4e-5*m2 + 3e-5*g, cover*.6)
            RO = mix(RO, .78, cover*.6)
        }
        const grime = clip(cavity*1.1 + .3*m1 - .2)*(m.grime ?? .6)
        toward(m.dirt ?? DIRT, grime*.55)
        if (m.damp) {
            // Rain soaks up from the hem and lies on whatever faces the sky.
            const d = m.damp
            const soak = step((d.level - (d.edge ? Y : PY))/(d.depth ?? .12) + .45*m1 + .3*m2, .15, .9)*(d.amount ?? 1)
            const sky = step(NY*1.3 + .35*m2, .45, 1.)*(d.sky ?? .5)
            const wet = clip(max(soak, sky))
            R *= 1 - .44*wet; G *= 1 - .42*wet; B *= 1 - .36*wet
            RO = mix(RO, d.rough ?? .5, wet*.8)
            H *= 1 - .35*wet
        }
        const edge = 1 - step(EDGE, .0005, .004 + .003*m2)
        // Frayed selvedge: paler, rougher threads.
        R *= 1 + .12*edge; G *= 1 + .1*edge; B *= 1 + .08*edge
        OC *= (1 - .22*grime)*(.82 + .18*a)
        AUX = fade
    },
    /** Padded cloth stitched in channels. */
    quilt(m) {
        const across = m.across === "v"
        const cw = m.channel ?? .034
        const pitch = across ? cw : fit(cw)
        const c = (across ? Y : X)/pitch
        const f = c - floor(c)
        const puff = pow(sin(PI*f), .55)
        const seam = 1 - step(min(f, 1 - f)*pitch, 0, .0028)
        materials.cloth(m)
        const along = (across ? X : Y)
        const st = fract(along/(m.stitch ?? .0055))
        const dash = seam*step(st, .12, .3)*(1 - step(st, .7, .88))
        H += (m.puff ?? .0035)*(puff - 1) - 3e-4*seam + 2.2e-4*dash
        const k = 1 - .38*seam + .1*(puff - .5)
        R *= k; G *= k; B *= k
        toward(m.thread ?? THREAD, dash*.8)
        OC *= 1 - .5*seam*(1 - dash)
    },
    /** Riveted rings, four in one. Open links stay dark under any light. */
    mail(m) {
        const s = SEED
        const pitch = max(m.pitch ?? .0088, 7*TEX)
        const pu = fit(pitch), rowh = pitch*.56
        const x = X/pu, y = Y/rowh
        const base = floor(y)
        let wire = 0, shade = 0
        for (let line = base - 1; line <= base + 1; ++line) {
            const dy = (y - line - .5)*.62
            const odd = line & 1
            const dx = fract(x + .5*odd) - .5 + .2*dy*(odd ? 1 : -1)
            const d = abs(sqrt(dx*dx + dy*dy) - .39)
            const w = sqrt(clip(1 - (d/.115)**2))*(.8 + .36*dy)
            if (w > wire) { wire = w; shade = dy }
        }
        const m1 = fbm3(PX*8, PY*8, PZ*8, s + 1, 3), m2 = fbm3(PX*45, PY*45, PZ*45, s + 2, 2), g = grainOf(4)
        const lit = step(wire, .05, .5)
        tone(m.tint, (1 + .12*m2 + .1*g)*(.5 + .6*wire))
        toward(m.under ?? UNDER, 1 - lit)
        H = .0011*wire + 2e-5*g
        RO = mix(.85, (m.rough ?? .42) + .1*g + .1*m2, lit)
        ME = lit
        OC *= .3 + .7*wire
        const p = m.patina
        if (p && p.amount > 0) {
            const rust = step((p.amount*1.5 - 1) + .9*m1 + .5*m2 + .8*(1 - AO) - .3*wire, 0, .35)*lit
            toward(p.bloom, rust*.7)
            RO = mix(RO, .85, rust)
            ME = mix(ME, .1, rust)
        }
        AUX = wire
    },
    /** Sawn boards running along v, with open joints. */
    wood(m) {
        const s = SEED
        const board = m.board ?? .085
        const bx = X/board, bi = floor(bx), bf = bx - bi
        const shift = hash(bi, 4, 31, s)
        const ring = fbm3(X*190 + 9*shift, Y*7 + 40*shift, bi*3.7, s + 1, 4)
        const pore = noise3(X*900, Y*38, bi, s + 2)
        const g = grainOf(5)
        const line = abs(fract(ring*3.1 + .25*pore) - .5)*2
        tone(m.colour, (1 + .16*(shift - .5))*(.7 + .34*line + .08*pore + .08*g))
        const gap = 1 - step(min(bf, 1 - bf)*board, 0, .0013)
        H = 6e-5*line + 2.5e-5*pore - 6e-4*gap
        RO = (m.rough ?? .7) + .1*g - .08*line
        ME = 0
        const k = 1 - .7*gap
        R *= k; G *= k; B *= k
        OC *= 1 - .6*gap
        const grime = clip(1.2*(1 - AO) + .3*fbm3(PX*12, PY*12, PZ*12, s + 3, 2))*(m.grime ?? .5)
        toward(m.dirt ?? DIRT, grime*.5)
        AUX = 0
    },
    /** Paint over a ground. The ground shows where the coat has chipped. */
    paint(m) {
        const s = SEED
        materials[m.ground.name](m.ground)
        const m1 = fbm3(PX*11, PY*11, PZ*11, s + 41, 3), m2 = fbm3(PX*52, PY*52, PZ*52, s + 42, 3)
        const m3 = fbm3(PX*230, PY*230, PZ*230, s + 43, 2)
        const edge = 1 - step(EDGE, .001, .012 + .01*m2)
        const convex = clip(CV/40)
        const chipAmt = m.chip ?? .4
        const field = (chipAmt*1.5 - 1.2) + .7*m1 + .55*m2 + .3*m3 + 1.2*edge + .9*convex
        const chip = step(field, 0, .1)
        const brush = noise3(X*1400*(m.across ? 0.02 : 1), Y*1400*(m.across ? 1 : .02), 0, s + 44)
        const keep = 1 - chip
        const g = grainOf(6)
        const craze = 1 - step(abs(fbm3(X*70, Y*70, 3, s + 45, 3)), 0, .02)
        R = mix(R, m.colour[0]*(1 + .1*brush + .12*m2 + .05*g), keep)
        G = mix(G, m.colour[1]*(1 + .1*brush + .12*m2 + .05*g), keep)
        B = mix(B, m.colour[2]*(1 + .1*brush + .12*m2 + .05*g), keep)
        H = mix(H, H*.25 + 1.1e-4 + 1.4e-5*brush, keep) - 5e-5*craze*keep
        RO = mix(RO, (m.rough ?? .52) + .08*m2 + .05*g, keep)
        ME = mix(ME, 0, keep)
        const dark = 1 - .35*craze*keep
        R *= dark; G *= dark; B *= dark
        // Weather: dirt in the hollows and beside the rim, and rain marks running down.
        const soil = m.soil ?? .5
        const runs = clip(.6*noise2(X*210, Y*5, s + 46, 0) + .5*noise2(X*55, Y*3, s + 47, 0) - .25)
        const dirty = clip(1.1*(1 - AO) + .8*(1 - step(EDGE, .004, .04)) + .45*m1 + .5*runs - .3)*soil
        toward(m.dirt ?? DIRT, dirty*.5)
        RO = mix(RO, .8, dirty*.5)
        AUX = chip
    },
    /** A plain substance with a little life: horn, bone, wax, cord, skin. */
    plain(m) {
        const s = SEED
        const m1 = fbm3(PX*10, PY*10, PZ*10, s + 1, 3), m2 = fbm3(PX*60, PY*60, PZ*60, s + 2, 3), g = grainOf(7)
        const v = m.vary ?? .15
        const turn = m.twist ? (X + Y*(m.lay ?? 1.1))/fit(m.twist) : 0
        // A roll twisted from two cloths shows them turn about.
        tone(m.second && (floor(turn) & 1) ? m.second : m.colour, 1 + v*m1 + v*.7*m2 + v*.4*g)
        H = (m.bump ?? 3e-5)*(m2 + .5*g)
        if (m.twist) {
            // Laid cord: strands spiral around the length of the chart.
            const t = fract(turn)
            const strand = sin(PI*t)
            H += m.twist*.22*(strand - .6)
            const k = .62 + .45*strand
            R *= k; G *= k; B *= k
            OC *= .7 + .3*strand
        }
        RO = (m.rough ?? .6) + .08*m2 + .06*g
        ME = m.metal ?? 0
        const cavity = clip(1.2*(1 - AO))
        const grime = clip(cavity + .25*m1 - .2)*(m.grime ?? .5)
        toward(m.dirt ?? DIRT, grime*.6)
        OC *= 1 - .2*grime
        AUX = 0
    }
}
const DIRT = rgb([33, 27, 21]), RAW = rgb([146, 112, 78]), MUD = rgb([58, 47, 36])
const THREAD = rgb([150, 138, 112]), UNDER = rgb([26, 23, 21]), FILM = rgb([92, 90, 88])

function prepare(m) {
    // Convert colours once. Nested records are materials or coats.
    const out = {...m}
    for (const [k, v] of Object.entries(m)) {
        if (Array.isArray(v) && v.length === 3 && typeof v[0] === "number") out[k] = rgb(v)
        else if (v && typeof v === "object" && !Array.isArray(v)) out[k] = prepare(v)
    }
    return out
}

// ---------------------------------------------------------------- atlas
const stride = 3*N + 1
const colour = Buffer.alloc(stride*N), normal = Buffer.alloc(stride*N), finish = Buffer.alloc(stride*N)
for (let j = 0; j < N; ++j) for (let i = 0; i < N; ++i) {
    const o = j*stride + 1 + 3*i
    colour[o] = colour[o+1] = colour[o+2] = 40
    normal[o] = normal[o+1] = 128; normal[o+2] = 255
    finish[o] = 255; finish[o+1] = 200; finish[o+2] = 0
}

function paintChart(chart, index) {
    const [rx, ry, w, h] = chart.rect
    const {cols, rows, us, vs, p, n} = chart
    chart.id = index
    const ao = occlusion(chart), cv = curvature(chart)
    const m = prepare(chart.material)
    if (!materials[m.name]) throw Error("Unknown material " + m.name)
    const zones = (chart.zones || []).map(prepare)
    const W = w + 2, Hh = h + 2, count = W*Hh
    const fr = new Float32Array(count), fg = new Float32Array(count), fb = new Float32Array(count)
    const fh = new Float32Array(count), fro = new Float32Array(count), fme = new Float32Array(count)
    const foc = new Float32Array(count), fax = new Float32Array(count)
    const scaleU = new Float32Array(count), scaleV = new Float32Array(count)
    CW = chart.w; CH = chart.h; WRAP = !!chart.wrap
    SEED = (job.seed + 977*(chart.salt ?? index)) | 0
    const free = chart.free || ""
    const f0 = free.includes("u0"), f1 = free.includes("u1"), g0 = free.includes("v0"), g1 = free.includes("v1")
    // Column and row lookups into the rest grid.
    function locate(axis, count, t) {
        let k = count - 2
        while (k > 0 && t < axis[k]) --k
        const span = axis[k+1] - axis[k]
        return [k, span > 0 ? clip((t - axis[k])/span) : 0]
    }
    const ci = new Int32Array(W), cf = new Float32Array(W)
    for (let i = 0; i < W; ++i) {
        let u = w > 1 ? (i - 1)/(w - 1) : .5
        if (chart.wrap) u = fract(u + 1) ; else u = clip(u)
        if (chart.wrap && i === w) u = 1
        const [k, f] = locate(us, cols, u)
        ci[i] = k; cf[i] = f
    }
    for (let j = 0; j < Hh; ++j) {
        const vraw = h > 1 ? (j - 1)/(h - 1) : .5
        const [rj, rf] = locate(vs, rows, clip(vraw))
        for (let i = 0; i < W; ++i) {
            const uraw = w > 1 ? (i - 1)/(w - 1) : .5
            const a = rj*cols + ci[i], b = a + 1, c = a + cols, d = c + 1
            const f = cf[i], wa = (1-f)*(1-rf), wb = f*(1-rf), wc = (1-f)*rf, wd = f*rf
            PX = wa*p[3*a] + wb*p[3*b] + wc*p[3*c] + wd*p[3*d]
            PY = wa*p[3*a+1] + wb*p[3*b+1] + wc*p[3*c+1] + wd*p[3*d+1]
            PZ = wa*p[3*a+2] + wb*p[3*b+2] + wc*p[3*c+2] + wd*p[3*d+2]
            NY = wa*n[3*a+1] + wb*n[3*b+1] + wc*n[3*c+1] + wd*n[3*d+1]
            AO = wa*ao[a] + wb*ao[b] + wc*ao[c] + wd*ao[d]
            CV = wa*cv[a] + wb*cv[b] + wc*cv[c] + wd*cv[d]
            U = uraw; V = vraw
            X = uraw*chart.w; Y = vraw*chart.h
            // Local metres per texel on each axis, for slopes.
            const su = hypot(p[3*b]-p[3*a], p[3*b+1]-p[3*a+1], p[3*b+2]-p[3*a+2])/max(1e-6, (us[ci[i]+1]-us[ci[i]])*(w-1))
            const sv = hypot(p[3*c]-p[3*a], p[3*c+1]-p[3*a+1], p[3*c+2]-p[3*a+2])/max(1e-6, (vs[rj+1]-vs[rj])*(h-1))
            TEX = max(1e-5, .5*(chart.w/max(1, w - 1) + chart.h/max(1, h - 1)))
            EDGE = 1
            if (f0) EDGE = min(EDGE, X)
            if (f1) EDGE = min(EDGE, chart.w - X)
            if (g0) EDGE = min(EDGE, Y)
            if (g1) EDGE = min(EDGE, chart.h - Y)
            R = G = B = .2; H = 0; RO = .5; ME = 0; AUX = 0
            OC = mix(1, AO, job.shade ?? .9)
            let use = m, lift = 0, lip = 0
            for (const z of zones) {
                const d = min(X - z.x0, z.x1 - X, Y - z.y0, z.y1 - Y)
                if (d < 0) { if (z.h && d > -.0012) lip = max(lip, 1 + d/.0012); continue }
                use = z.material; lift = (z.h ?? 0)*step(d, 0, z.soft ?? .0005); lip = 0
                if (z.inset) EDGE = min(EDGE, d)
            }
            materials[use.name](use)
            H += lift
            OC *= 1 - .4*lip
            const o = j*W + i
            fr[o] = R; fg[o] = G; fb[o] = B; fh[o] = H; fro[o] = RO; fme[o] = ME; foc[o] = OC; fax[o] = AUX
            scaleU[o] = max(su, 2e-5); scaleV[o] = max(sv, 2e-5)
        }
    }
    const layer = {W, Hh, w, h, fr, fg, fb, fh, fro, fme, foc, fax, chart,
                   tx: chart.w/max(1, w - 1), ty: chart.h/max(1, h - 1)}
    for (const feature of chart.features || []) {
        const fn = features[feature.k]
        if (!fn) throw Error("Unknown feature " + feature.k)
        fn(layer, prepare(feature))
    }
    for (let j = 1; j <= h; ++j) for (let i = 1; i <= w; ++i) {
        const o = j*W + i
        const sx = (fh[o-1] - fh[o+1])/(2*scaleU[o]), sy = (fh[o+W] - fh[o-W])/(2*scaleV[o])
        const k = 127.5/sqrt(1 + sx*sx + sy*sy)
        const at = (ry + j - 1)*stride + 1 + 3*(rx + i - 1)
        colour[at] = round(enc(fr[o])); colour[at+1] = round(enc(fg[o])); colour[at+2] = round(enc(fb[o]))
        normal[at] = round(127.5 + sx*k); normal[at+1] = round(127.5 + sy*k); normal[at+2] = round(127.5 + k)
        finish[at] = round(255*clip(max(.06, foc[o]))); finish[at+1] = round(255*clip(max(.045, fro[o])))
        finish[at+2] = round(255*clip(fme[o]))
    }
    // Repeat the border outward so filtered samples never meet a neighbour.
    for (const buffer of [colour, normal, finish]) {
        for (let j = -2; j < h + 2; ++j) for (let i = -2; i < w + 2; ++i) {
            if (i >= 0 && i < w && j >= 0 && j < h) continue
            const x = rx + i, y = ry + j
            if (x < 0 || y < 0 || x >= N || y >= N) continue
            const a = y*stride + 1 + 3*x
            const b = (ry + min(h - 1, max(0, j)))*stride + 1 + 3*(rx + min(w - 1, max(0, i)))
            buffer[a] = buffer[b]; buffer[a+1] = buffer[b+1]; buffer[a+2] = buffer[b+2]
        }
    }
}

// ---------------------------------------------------------------- features
/** Visit texels of a metric rectangle, including the one-texel apron. */
function region(L, x0, y0, x1, y1, visit) {
    const {W, Hh, tx, ty} = L
    const i0 = max(0, floor(x0/tx) + 1), i1 = min(W - 1, floor(x1/tx) + 2)
    const j0 = max(0, floor(y0/ty) + 1), j1 = min(Hh - 1, floor(y1/ty) + 2)
    for (let j = j0; j <= j1; ++j) for (let i = i0; i <= i1; ++i) visit(j*W + i, (i - 1)*tx, (j - 1)*ty)
}
function distance(px, py, pts) {
    // Distance to a polyline and the arc length of the nearest point.
    let best = Infinity, at = 0, run = 0, side = 0
    for (let k = 0; k + 1 < pts.length; ++k) {
        const ax = pts[k][0], ay = pts[k][1], dx = pts[k+1][0] - ax, dy = pts[k+1][1] - ay
        const len2 = dx*dx + dy*dy, len = sqrt(len2)
        const t = len2 ? clip(((px - ax)*dx + (py - ay)*dy)/len2) : 0
        const qx = px - ax - t*dx, qy = py - ay - t*dy
        const d = hypot(qx, qy)
        if (d < best) { best = d; at = run + t*len; side = dx*qy - dy*qx }
        run += len
    }
    return [best, at, run, side]
}
function bounds(pts, pad) {
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity
    for (const [x, y] of pts) { x0 = min(x0, x); y0 = min(y0, y); x1 = max(x1, x); y1 = max(y1, y) }
    return [x0 - pad, y0 - pad, x1 + pad, y1 + pad]
}
function inside(px, py, pts) {
    let hit = false
    for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
        const [xi, yi] = pts[i], [xj, yj] = pts[j]
        if ((yi > py) !== (yj > py) && px < (xj - xi)*(py - yi)/(yj - yi) + xi) hit = !hit
    }
    return hit
}
function edgeDistance(px, py, pts) {
    return distance(px, py, [...pts, pts[0]])[0]
}
function lay(L, o, c, t) {
    L.fr[o] = mix(L.fr[o], c[0], t); L.fg[o] = mix(L.fg[o], c[1], t); L.fb[o] = mix(L.fb[o], c[2], t)
}
const features = {
    /** A domed rivet or stud head with a dirty seat. */
    rivet(L, f) {
        const r = f.r, seat = r*(f.seat ?? 1.9), tall = f.h ?? r*.55
        const s = hash(round(f.x*1e4), round(f.y*1e4), 51, job.seed)
        region(L, f.x - seat, f.y - seat, f.x + seat, f.y + seat, (o, x, y) => {
            const d = hypot(x - f.x, y - f.y)
            if (d >= seat) return
            if (d < r) {
                const k = sqrt(1 - (d/r)**2)
                const bright = clip(k*1.4 - .55 + .5*(s - .5))
                L.fh[o] += tall*k
                if (f.colour) {
                    lay(L, o, [f.colour[0]*(.85 + .35*bright), f.colour[1]*(.85 + .35*bright), f.colour[2]*(.85 + .35*bright)], 1)
                    L.fme[o] = f.metal ?? 1
                    L.fro[o] = (f.rough ?? .42) - .12*bright
                } else L.fro[o] -= .1*bright
                L.foc[o] = min(1, L.foc[o] + .1)
            } else {
                const k = 1 - (d - r)/(seat - r)
                lay(L, o, f.stain ?? DIRT, .6*k*k)
                L.foc[o] *= 1 - .55*k*k
                L.fro[o] = mix(L.fro[o], .75, .5*k)
                L.fme[o] *= 1 - .5*k*k
                L.fh[o] -= r*.06*k
            }
        })
    },
    /** A cut, ridge, seam or row of stitches along a polyline. */
    line(L, f) {
        const half = max(f.width/2, .55*L.tx), pad = half*(f.soft ?? 1.6) + L.tx
        const [x0, y0, x1, y1] = bounds(f.pts, pad)
        const depth = f.depth ?? -1e-4
        region(L, x0, y0, x1, y1, (o, x, y) => {
            const [d, at, run] = distance(x, y, f.pts)
            if (d >= pad) return
            let k = 1 - step(d, half*.55, pad)
            if (f.taper) k *= clip(min(at, run - at)/f.taper)
            if (f.dash) {
                const t = fract(at/f.dash)
                const on = step(t, .08, .2)*(1 - step(t, .68, .82))
                // Thread lies proud. The needle holes at each end stay dark.
                const hole = (1 - step(abs(t - .9), .02, .1))*k
                L.fh[o] += (f.proud ?? 1.6e-4)*k*on - 1.4e-4*hole - (f.pucker ?? 1e-4)*(1 - step(d, half, pad*2.2))
                if (f.colour) lay(L, o, f.colour, k*on*.9)
                L.foc[o] *= 1 - .45*hole
                lay(L, o, DIRT, hole*.6)
                return
            }
            const profile = f.round ? sqrt(max(0, 1 - (d/pad)**2)) : k
            L.fh[o] += depth*profile
            if (f.colour) lay(L, o, f.colour, k*(f.opacity ?? .85))
            if (f.metal !== undefined) L.fme[o] = mix(L.fme[o], f.metal, k)
            if (f.rough !== undefined) L.fro[o] = mix(L.fro[o], f.rough, k)
            if (depth < 0) {
                L.foc[o] *= 1 - (f.shade ?? .45)*k
                if (!f.colour) lay(L, o, DIRT, (f.fill ?? .5)*k)
            }
        })
    },
    /** Occlusion and dirt falling off from one border, under an overlap. */
    shade(L, f) {
        const {chart} = L, depth = f.depth ?? .02, strength = f.strength ?? .6
        const horizontal = f.edge[0] === "u"
        region(L, 0, 0, chart.w, chart.h, (o, x, y) => {
            const d = f.edge === "u0" ? x : f.edge === "u1" ? chart.w - x : f.edge === "v0" ? y : chart.h - y
            if (d >= depth) return
            const k = (1 - d/depth)**2*strength
            L.foc[o] *= 1 - k
            lay(L, o, DIRT, k*.45)
            L.fro[o] = mix(L.fro[o], .7, k*.5)
            L.fme[o] *= 1 - .4*k
        })
    },
    /** A shallow dent from a blow. */
    dent(L, f) {
        region(L, f.x - f.r, f.y - f.r, f.x + f.r, f.y + f.r, (o, x, y) => {
            const d = hypot((x - f.x)/(f.sx ?? 1), y - f.y)/f.r
            if (d >= 1) return
            const k = (1 - d*d)**2
            L.fh[o] -= f.depth*k
            L.fro[o] += .05*k
        })
    },
    /** A fresh or old cut: a bright or rusted trough with a raised burr. */
    cut(L, f) {
        const pts = [[f.x0, f.y0], [f.x1, f.y1]], half = max(f.width/2, .6*L.tx), pad = half*3
        const [x0, y0, x1, y1] = bounds(pts, pad)
        region(L, x0, y0, x1, y1, (o, x, y) => {
            const [d, at, run] = distance(x, y, pts)
            if (d >= pad) return
            const taper = clip(3*min(at, run - at)/run + .15)
            const trough = (1 - step(d, 0, half))*taper, burr = step(d, half*.8, half*1.4)*(1 - step(d, half*1.4, pad))*taper
            L.fh[o] += -(f.depth ?? 2.5e-4)*trough + (f.depth ?? 2.5e-4)*.3*burr
            if (f.colour) {
                lay(L, o, f.colour, trough*.9)
                if (f.metal !== undefined) L.fme[o] = mix(L.fme[o], f.metal, trough)
                L.fro[o] = mix(L.fro[o], f.rough ?? .3, trough)
            }
            L.foc[o] *= 1 - .3*trough
        })
    },
    /** A dark opening such as a breath or lace hole. */
    hole(L, f) {
        const r = max(f.r, .7*L.tx), pad = r*1.5
        const px = pad*(f.sx ?? 1), py = pad*(f.sy ?? 1)
        region(L, f.x - px, f.y - py, f.x + px, f.y + py, (o, x, y) => {
            const d = hypot((x - f.x)/(f.sx ?? 1), (y - f.y)/(f.sy ?? 1))
            if (d >= pad) return
            const k = 1 - step(d, r*.75, r*1.05), lip = step(d, r*.9, r*1.15)*(1 - step(d, r*1.15, pad))
            L.fh[o] += -(f.depth ?? r*.8)*k + r*.08*lip
            lay(L, o, [.004, .004, .004], k)
            L.fro[o] = mix(L.fro[o], 1, k)
            L.fme[o] *= 1 - k
            L.foc[o] *= 1 - .92*k
            if (f.rim) { lay(L, o, f.rim, lip*.9); L.fme[o] = mix(L.fme[o], 1, lip); L.fro[o] = mix(L.fro[o], .4, lip) }
        })
    },
    /** A soft-edged stain: wax, tar, old blood, mud or soot. */
    blot(L, f) {
        const pad = f.r*1.6
        const s = round(f.x*7919 + f.y*104729)
        region(L, f.x - pad, f.y - pad*(f.run ?? 1), f.x + pad, f.y + pad*(f.run ?? 1), (o, x, y) => {
            const dx = x - f.x, dy = (y - f.y)/(f.run ?? 1)
            const wob = .35*noise2(x*(f.detail ?? 260), y*(f.detail ?? 260), s, 0) + .2*noise2(x*900, y*900, s + 1, 0)
            const d = hypot(dx, dy)/f.r - wob
            if (d >= 1) return
            const k = (1 - step(d, f.hard ?? .55, 1))*(f.opacity ?? .8)
            lay(L, o, f.colour, k)
            if (f.rough !== undefined) L.fro[o] = mix(L.fro[o], f.rough, k)
            if (f.metal !== undefined) L.fme[o] = mix(L.fme[o], f.metal, k)
            if (f.h) L.fh[o] += f.h*k
        })
    },
    /** Couched metal thread, as a filled shape or as a stroke of a given width. Rows of
     *  thread lie proud under cross stitches of silk. It dulls in the hollows, frays at
     *  the edge and comes away in patches that leave needle holes in an unfaded ground. */
    stitch(L, f) {
        const stroke = f.width !== undefined
        const half = stroke ? max(f.width/2, .9*L.tx) : 0
        const [x0, y0, x1, y1] = bounds(f.pts, half + .0035)
        const s = round(f.pts[0][0]*7919 + f.pts[0][1]*104729) + 17
        const pitch = max(f.pitch ?? .0012, 2.4*L.tx)
        const ca = cos(f.angle ?? .5), sa = sin(f.angle ?? .5)
        const h = f.h ?? 2.8e-4, wear = f.wear ?? .3, c = f.colour
        const dull = f.dull ?? [c[0]*.3, c[1]*.22, c[2]*.18]
        const silk = f.silk ?? [.22, .06, .035]
        region(L, x0, y0, x1, y1, (o, x, y) => {
            let signed, row, run
            if (stroke) {
                // Cords follow the stroke.
                const [d, at] = distance(x, y, f.pts)
                signed = half - d; row = d/pitch; run = at
            } else {
                const d = edgeDistance(x, y, f.pts)
                signed = inside(x, y, f.pts) ? d : -d
                row = (x*ca + y*sa)/pitch; run = y*ca - x*sa
            }
            const wob = .0009*noise2(x*480, y*480, s, 0) + .0005*noise2(x*1700, y*1700, s + 1, 0)
            let k = step(signed + wob, -.0005, .0006)
            if (k <= 0) return
            const n1 = noise2(x*38, y*38, s + 2, 0), n2 = noise2(x*210, y*210, s + 3, 0)
            const lost = step((wear*1.6 - 1.15) + .75*n1 + .45*n2 + .35*(1 - step(signed, 0, .004)), 0, .12)
            const ghost = k*lost
            k *= 1 - lost
            const t = fract(row), thread = sqrt(max(0, 1 - (2*t - 1)**2))
            const tie = fract(run/(f.tie ?? .0045) + .5*(floor(row) & 1))
            const tied = (1 - step(abs(tie - .5), .06, .16))*(f.tied ?? 1)
            const tarnish = clip(.55*(1 - thread) + .5*n1 + .35*n2 - .1 + (f.tarnish ?? .3))
            const lit = .72 + .42*thread
            lay(L, o, [mix(c[0]*lit, dull[0], tarnish*.8), mix(c[1]*lit, dull[1], tarnish*.8),
                       mix(c[2]*lit, dull[2], tarnish*.8)], k)
            lay(L, o, silk, k*tied*.75)
            L.fh[o] += k*h*(.45 + .55*thread - .25*tied)
            L.fme[o] = mix(L.fme[o], (f.metal ?? .85)*(1 - .6*tarnish), k*(1 - tied))
            L.fro[o] = mix(L.fro[o], (f.rough ?? .38) + .35*tarnish, k)
            L.foc[o] *= 1 - k*.3*(1 - thread)
            if (ghost > 0) {
                const holes = 1 - step(abs(t - .5), .1, .3)
                L.fr[o] *= 1 - .24*ghost; L.fg[o] *= 1 - .24*ghost; L.fb[o] *= 1 - .22*ghost
                L.fh[o] -= 6e-5*ghost*holes
            }
            L.foc[o] *= 1 - .25*(1 - step(signed, 0, .0012))*k
        })
    },
    /** Abrasion along a stroke. The coat is dragged off in streaks down to its ground,
     *  and in the middle of a hard scrape down to what lies under that. */
    scrape(L, f) {
        const dx = f.x1 - f.x0, dy = f.y1 - f.y0, len = max(1e-6, hypot(dx, dy)), ux = dx/len, uy = dy/len
        const half = f.width/2, pad = half*1.3
        const [x0, y0, x1, y1] = bounds([[f.x0, f.y0], [f.x1, f.y1]], pad)
        const s = round(f.x0*7919 + f.y0*104729) + 29
        region(L, x0, y0, x1, y1, (o, x, y) => {
            const rx = x - f.x0, ry = y - f.y0
            const along = rx*ux + ry*uy, across = rx*uy - ry*ux
            if (along < -pad || along > len + pad || abs(across) > pad) return
            const streak = .55*noise2(across*900, along*14, s, 0) + .35*noise2(across*2600, along*40, s + 1, 0)
                         + .3*noise2(across*260, along*9, s + 2, 0)
            const body = (1 - (across/half)**2)*clip(4*min(along, len - along)/len + .2)
            const k = step(body*(f.amount ?? 1) + .55*streak, .45, .75)
            if (k <= 0) return
            const deep = step(body + .5*streak, .95, 1.3)*(f.deep ?? .5)
            lay(L, o, f.colour, k*(f.opacity ?? .9))
            if (f.under) lay(L, o, f.under, k*deep)
            L.fh[o] -= (f.depth ?? 9e-5)*k*(1 + deep)
            L.fro[o] = mix(L.fro[o], f.rough ?? .8, k)
            L.fme[o] *= 1 - k
            L.fax[o] = max(L.fax[o], k)
        })
    },
    /** A painted field bounded by a polygon. Chips of the ground show through. */
    poly(L, f) {
        const [x0, y0, x1, y1] = bounds(f.pts, .004)
        const s = round(f.pts[0][0]*7919 + f.pts[0][1]*104729) + 3
        region(L, x0, y0, x1, y1, (o, x, y) => {
            const wob = .0012*noise2(x*420, y*420, s, 0) + .0005*noise2(x*1700, y*1700, s + 1, 0)
            const d = edgeDistance(x, y, f.pts)
            const signed = inside(x, y, f.pts) ? d : -d
            const k = step(signed + wob, -.0006, .0007)*(1 - (f.respect === false ? 0 : L.fax[o]))*(f.opacity ?? 1)
            if (k <= 0) return
            const brush = 1 + .09*noise2(x*90, y*1500, s + 2, 0)
            lay(L, o, [f.colour[0]*brush, f.colour[1]*brush, f.colour[2]*brush], k)
            L.fh[o] += (f.h ?? 2.5e-5)*k
            if (f.rough !== undefined) L.fro[o] = mix(L.fro[o], f.rough, k)
            if (f.metal !== undefined) L.fme[o] = mix(L.fme[o], f.metal, k)
        })
    }
}

// ---------------------------------------------------------------- output
job.charts.forEach(paintChart)
const crcTable = Array.from({length: 256}, (_, i) => {
    let v = i
    for (let k = 0; k < 8; ++k) v = (v >>> 1) ^ ((v & 1) ? 0xedb88320 : 0)
    return v >>> 0
})
function be(x) { const b = Buffer.alloc(4); b.writeUInt32BE(x >>> 0); return b }
function chunk(type, payload) {
    const body = Buffer.concat([Buffer.from(type), payload])
    let sum = -1
    for (const byte of body) sum = crcTable[(sum ^ byte) & 255] ^ (sum >>> 8)
    return Buffer.concat([be(payload.length), body, be(~sum)])
}
function save(file, bytes) {
    const header = Buffer.concat([be(N), be(N), Buffer.from([8, 2, 0, 0, 0])])
    writeFileSync(file, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
        chunk("IHDR", header), chunk("IDAT", deflateSync(bytes, {level: 6})), chunk("IEND", Buffer.alloc(0))]))
}
save(job.out[0], colour)
save(job.out[1], normal)
save(job.out[2], finish)
