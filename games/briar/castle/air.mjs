// A full turn of high winter cloud, cut by a luminous disc behind its front layer.
// Output packed sRGB, north at the centre, east to the right.
import { writeFileSync } from 'node:fs'

const [width, height, horizon] = process.argv.slice(2).map(Number)
if (![1024,2048,4096].includes(width) || height*4!==width || !(horizon>0 && horizon<1))
    throw Error('Expected a 90 degree strip and horizon row')
const image = Buffer.alloc(width * height * 3)
let state = 0x321f9029
const lattice = Float32Array.from({ length: 1024 * 1024 }, () => {
    state ^= state << 13
    state ^= state >>> 17
    state ^= state << 5
    return state / 2147483648
})
const sample = (x, y) => lattice[(x & 1023) + ((y & 1023) << 10)]
const mix = (a, b, t) => a + (b - a) * t
const sat = x => Math.min(1, Math.max(0, x))
const smooth = x => x * x * (3 - 2 * x)
const ramp = (a, b, x) => smooth(sat((x - a) / (b - a)))
function noise(x, y) {
    const i = Math.floor(x), j = Math.floor(y)
    const u = smooth(x - i)
    return mix(mix(sample(i,j), sample(i+1,j), u),
               mix(sample(i,j+1), sample(i+1,j+1), u), smooth(y - j))
}
function vapour(x, z, n = 7) {
    let v = 0, f = .53
    for (let k=0; k<n; ++k) {
        v += noise(x, z) * f
        f *= .535
        const nx = 1.779 * x - 1.11 * z
        z = 1.11 * x + 1.779 * z + 73.542
        x = nx + 37.763
    }
    return v
}
const tau = Math.PI * 2, heading = .667, altitude = .401, radius = .033
const sin = Math.sin, cos = Math.cos, exp = Math.exp, sqrt = Math.sqrt
const xSun = sin(heading) * cos(altitude), ySun = sin(altitude), zSun = cos(heading) * cos(altitude)
const skyX = new Float64Array(width), skyZ = new Float64Array(width)
for (let i=0; i<width; ++i) {
    const u = tau*((i+.5)/width-.5)
    skyX[i] = sin(u)
    skyZ[i] = cos(u)
}
let pos = 0
for (let row=0; row<height; ++row) {
    const pitch = (horizon*height - row-.5)*tau/width
    const h = sin(pitch), d = cos(pitch)
    const air = exp(-4.3*Math.max(h,0))
    const fog = ramp(-.38,.006,h), edge = ramp(-.006,.17,h)
    const depth = 1/(Math.max(0,h)+.091)
    const cloud = 2.03 * depth
    for (let col=0; col<width; ++col) {
        const x = d * skyX[col], z = d * skyZ[col]
        const angle = Math.max(0, 2*(1-(x*xSun+h*ySun+z*zSun)))
        const halo = exp(-angle*3.1)
        let r = mix(36, mix(76,176,air)+32*halo, fog)
        let g = mix(40, mix(93,187,air)+27*halo, fog)
        let b = mix(52, mix(118,208,air)+26*halo, fog)
        if (h>0) {
            // Fly over broad sheets, distort their edges with a smaller,
            // differently angled field, then sample a thin lower deck.
            const a = cloud*x+32.83, c = cloud*z+85.33
            const wind = vapour(.68*a+.22*c, 1.54*c, 4)
            const curl = vapour(a-.4*wind, c+.37*wind, 5)
            const lo = vapour(2.94*a-.46*wind, 6.05*c + .97*curl, 6)
            const scud = vapour(6.6*a-.74*wind+lo, 18.1*c+.854*curl, 4)
            const thick = .185 + curl*.62 - .318*wind + lo*.26 + scud*.13
            const grey = 38*air + 28*halo
            const v = ramp(.044,.54,thick)
            // Keep scattered moonlight below the exposed rim of the moon.
            const scatter = 23*exp(-angle*18) + 17*exp(-angle*217)
            const core = 149 - 53*v + grey + 18*lo + 8*scud - 12*wind
            const veil = ramp(-.158,.204,thick) * edge
            const dusk = 1 - .155*exp(-angle*42)
            r = mix(r,core,veil)*dusk + scatter
            g = mix(g,core+12,veil)*dusk + scatter
            b = mix(b,core+31,veil)*dusk + scatter
            if (angle < radius*radius*1.14) {
                const px = (x*cos(heading)-z*sin(heading))/radius
                const py = (h*cos(altitude)-(x*sin(heading)+z*cos(heading))*sin(altitude))/radius
                const fromCentre = sqrt(angle)/radius
                const pits = vapour(17*px, 14.5*py, 4)
                const sea = vapour(3.12*px+.632*pits, 3.13*py, 6)
                const low = ramp(-.091,.161,sea-.14*pits)
                const rim = 1-ramp(.955,1.029,fromCentre)
                const limb = ramp(.814,1.028,fromCentre)
                const colour = 257 - 37*low + 38*pits + 31*limb + 6*py + 5*px
                r = mix(r,colour-10+4*limb,rim)
                g = mix(g,colour,rim)
                b = mix(b,colour+14,rim)
            }
            const dark = vapour(2.76*a+6.46, 3.22*c-13.77+.653*lo, 7)
            const mantle = ramp(.092,.58,dark-.141*wind+.125*scud)*edge*(1-.87*exp(-angle*182))
            const storm = 104 + 43*air - 36*dark + 32*halo + 21*lo + 13*scud
            r = mix(r,storm,mantle)
            g = mix(g,storm+11,mantle)
            b = mix(b,storm+27,mantle)
        }
        image[pos++]=Math.min(255,Math.max(0,Math.round(r)))
        image[pos++]=Math.min(255,Math.max(0,Math.round(g)))
        image[pos++]=Math.min(255,Math.max(0,Math.round(b)))
    }
}
writeFileSync(1,image)
