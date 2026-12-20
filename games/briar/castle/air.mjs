// A full turn of high winter cloud, cut by a luminous disc behind its front layer.
// Output packed sRGB, north at the centre, east to the right. An optional
// perspective tile puts more samples into the frayed edge of the moon.
import { writeFileSync } from 'node:fs'

const [width, height, horizon, heading, altitude, lens=0] = process.argv.slice(2).map(Number)
const inset = lens>0
if (inset ? ![128,256,512].includes(width) || height!==width || lens>1 :
            ![1024,2048,4096].includes(width) || height*4!==width)
    throw Error('Expected an angular strip or a square patch')
if (!(horizon>0 && horizon<1) || ![heading,altitude,lens].every(Number.isFinite))
    throw Error('Expected a horizon row, bearing and altitude')
const image = Buffer.alloc(width * height * (inset ? 4 : 3))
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
const tau = Math.PI * 2, radius = .035
const scale = 2*Math.tan(lens/2)/width
const sin = Math.sin, cos = Math.cos, exp = Math.exp, sqrt = Math.sqrt
const sh = sin(heading), ch = cos(heading), sa = sin(altitude), ca = cos(altitude)
const sq = x => x*x
const skyX = new Float64Array(width), skyZ = new Float64Array(width)
for (let i=0; i<width; ++i) {
    const u = tau*((i+.5)/width-.5)
    skyX[i] = sin(u)
    skyZ[i] = cos(u)
}

// Depressions on the pale side. Distort both basins and rims with the
// same crater field in the wide strip and its finer angular inset.
const basins = [
    [-.631,.31,.215,.23,.83],[-.709,.052,.151,.44,.77],
    [-.342,.49,.173,.257,1],[-.239,.354,.171,.189,.79],
    [-.212,.163,.087,.09,.74],[.119,.288,.192,.204,.96],
    [.348,.092,.218,.173,1],[.592,-.083,.113,.121,.71],
    [.681,.311,.117,.096,.92],[-.389,-.232,.202,.134,.48],
    [-.23,-.392,.188,.095,.35],[.397,-.102,.088,.077,.42]
]
const impacts = [
    [-.278,-.486,.067],[-.576,.191,.078],[-.053,.174,.082],
    [.026,.692,.086],[.632,.331,.074],[.391,-.205,.076],
    [.188,-.163,.09],[.026,-.32,.132],[-.453,-.19,.052],
    [.634,-.338,.093],[-.286,.599,.064],[.333,.621,.057]
]
function lunar(x, y, d) {
    const pits = vapour(15*x, 16*y, 4)
    const ridges = vapour(5*x+17.9, 6*y-7.3, 5)
    const p = x+.152*ridges-.063*pits, q = y+.099*pits+.049*ridges
    let sea = 0, relief = 0
    for (const [a,b,u,v,t] of basins) {
        const r = sq((p-a)/u) + sq((q-b)/v)
        sea = Math.max(sea, ramp(1.39,.457,r+.38*pits)*t)
    }
    for (const [a,b,u] of impacts) {
        const r = sqrt(sq(x-a)+sq(y-b))/u
        if (r<1.6) relief += (17 + 24*(y-b)/u + 18*(x-a)/u)*exp(-9*sq(r-1)) - 31*exp(-3*r*r)
    }
    const ray = Math.atan2(y+.486,x+.278)
    const ejecta = Math.pow(Math.abs(sin(4.5*ray+sin(7*ray))),13)*exp(-4*(sq(x+.28)+sq(y+.49)))
    const limb = ramp(.889,.982,d)
    const dust = vapour(37.4*x,38.2*y,3)
    const frost = ramp(.39,.66,dust+.64*pits)
    return 243 + 9*y + 37*pits + 33*ridges - 71*sea - 16*x + 41*ejecta + 1.24*relief
        + 53*limb + 19*dust - 21*frost
}

let pos = 0
for (let row=0; row<height; ++row) {
    const pitch = (horizon*height-row-.5)*tau/width
    const d = cos(pitch)
    const offset = (height/2-row-.5)*scale
    for (let col=0; col<width; ++col) {
        let x = d*skyX[col], z = d*skyZ[col], h = sin(pitch)
        if (inset) {
            // Inverse of the tangent projection in the native sky sampler.
            const across = (col+.5-width/2)*scale
            const norm = 1/sqrt(1+sq(offset)+sq(across))
            const ahead = ca-offset*sa
            x = (ahead*sh+across*ch)*norm
            z = (ahead*ch-across*sh)*norm
            h = (sa+offset*ca)*norm
        }
        const air = exp(-4.3*Math.max(h,0))
        const fog = ramp(-.38,.006,h), edge = ramp(-.006,.178,h)
        const cloud = 1/(Math.max(0,h)+.091)
        // Squared chord length to the moon. Work on the unit sphere
        // through the southern seam, even for the wispy front layer.
        const north = sh*x+ch*z
        const angle = Math.max(0, 2*(1-(ca*north+sa*h)))
        const halo = exp(-angle*2.7)
        let r = mix(36, mix(72,176,air)+24*halo, fog)
        let g = mix(40, mix(91,187,air)+25*halo, fog)
        let b = mix(52, mix(119,208,air)+26*halo, fog)
        if (h>0) {
            // Advection over two horizontal sheets. A broad, wind-combed
            // layer receives cool light through the lower broken one.
            const u = x*ch-z*sh, v = h*ca-north*sa
            const a = 1.87*cloud*u+32.83, c = 1.87*cloud*north+85.33
            const wind = vapour(.492*a+.248*c, 1.47*c, 5)
            const drift = vapour(a-.387*wind, c+.374*wind, 6)
            const lo = vapour(1.84*a-.46*wind, 5.34*c+.81*drift, 6)
            const scud = vapour(4.92*a-.744*wind+lo, 14.6*c+.759*drift, 4)
            const vapourDepth = .132 + drift*.81 - .39*wind + lo*.247 + scud*.127
            const grey = 37*air + 18*halo
            const far = ramp(.057,.467,vapourDepth)
            const cap = 152 - 63*far + grey + 22*lo + 15*scud - 19*wind
            const veil = ramp(-.169,.184,vapourDepth) * edge
            const gleam = 9*exp(-angle*15) + 44*exp(-angle*352)
            r = mix(r,cap,veil)+gleam
            g = mix(g,cap+15,veil)+gleam
            b = mix(b,cap+38,veil)+gleam

            const bank = vapour(1.21*a+6.46, 2.92*c-13.77+.653*lo, 7)
            const shadow = vapour(1.21*a+6.528, 2.92*c-13.918+.572*lo, 6)
            const dark = bank-.161*wind+.127*scud
            const mantle = ramp(-.011,.362,dark)*edge*(1-.83*exp(-angle*123))
            const storm = 113 + 38*air - 72*dark + 21*halo + 16*lo + 15*scud + 77*(bank-shadow)
            r = mix(r,storm,mantle)
            g = mix(g,storm+15,mantle)
            b = mix(b,storm+37,mantle)

            const broken = vapour(2.42*a-.57*wind+2.797, 6.24*c+.41*drift+.832*lo,5)
            const shreds = .72*broken + .38*scud - .33*drift
            const patch = (.282+.247*halo)*ramp(.024,.363,shreds)*edge
            const reflected = 111+39*air+30*halo - 46*shreds + 11*scud
            const beam = exp(-2.87*sq(u+.301) - 13*sq(v+.097))*ramp(.42,.79,north)*edge
            const backlight = beam*(15+28*ramp(-.126,.31,-wind+.47*scud))*(1-.86*exp(-angle*24))
            r = mix(r,reflected,patch)+backlight
            g = mix(g,reflected+14,patch)+backlight
            b = mix(b,reflected+36,patch)+backlight

            // Sample the next crest toward the light for the shadows
            // crossing the broken sheet behind the high branches.
            if (angle<.731) {
                const east = 9.79*u + .214*lo + 7.738
                const base = 24.4*(v-.149*u) + .437*wind + .276*scud - 12.718
                const rise = vapour(east,base,6)
                const ridge = vapour(east-.079,base+.286,5)
                const shadowed = ramp(-.164,.242,ridge+.34*scud)
                const weight = ramp(-.124,.197,rise+.21*scud-.19*wind)*edge
                const depth = 1-exp(-angle*316)
                const cover = weight*depth*ramp(.731,.027,angle)*.873
                const body = 149+36*halo+18*air+19*rise+17*scud + 27*wind - 76*shadowed
                r = mix(r,body,cover)
                g = mix(g,body+14,cover)
                b = mix(b,body+36,cover)
            }

            if (angle < radius*radius*1.41) {
                const radial = sqrt(angle)/radius
                const px = u/radius, py = v/radius
                const value = lunar(px,py,radial)
                const aa = (inset ? scale : tau/width)/radius
                const blend = ramp(1+aa,1-aa,radial)
                r = mix(r,value-13,blend)
                g = mix(g,value-5,blend)
                b = mix(b,value+13,blend)
            }

            // A frayed low shelf grazing the underside of the moon.
            // Its crest sees the moon directly. Beneath it the bank
            // blocks the sky, with a much fainter reflection from below.
            if (angle<.47) {
                const px = u/radius, py = v/radius-.211*px
                const roll = vapour(.28*px+6.352,.477*py+19.89,5)
                const shear = vapour(.97*px-.58*roll+3.68,2.1*py+.59*roll,5)
                const fringe = vapour(3.2*px+1.21*shear,7.85*py+.95*roll,4)
                const crest = py+1.081 + .882*roll+.477*shear+.331*fringe
                const body = .428 - Math.abs(crest) + .534*shear+.307*roll+.218*fringe
                const mask = ramp(-.206,.27,body)*ramp(.44,.008,angle)*edge
                const glow = exp(-.204*sq(px-1.11)-.18*sq(py+1.22))
                const silver = ramp(-.398,.283,crest+shear*.31+fringe*.23)
                const relief = 23*roll + 42*shear + 19*fringe
                const light = 118 + 27*halo + relief + 15*silver + glow*(28+93*silver)
                const depth = crest+.82*roll+.41*shear+.133*fringe
                const shade = ramp(.621,-.443,crest)*ramp(-3.04,-1.14,depth)*ramp(.25,.004,angle)*edge
                const underside = 91+24*halo + 22*lo + 13*shear + 8*fringe + 19*roll + 27*ramp(0,-6,px)
                r = mix(r,underside,shade)
                g = mix(g,underside+15,shade)
                b = mix(b,underside+38,shade)
                r = mix(r,light,mask)
                g = mix(g,light+12,mask)
                b = mix(b,light+34,mask)
                const wisp = ramp(-.414,.052,shear+.68*fringe-Math.abs(crest-.611))*exp(-angle*91)*.573
                r = mix(r,127+relief,wisp)
                g = mix(g,140+relief,wisp)
                b = mix(b,163+relief,wisp)
            }
            // Stop the light on remote flecks before they compete with
            // the opening where the moon catches directly on the cloud.
            const bright = Math.max(0,g-(177+13*air))
            const over = ramp(.006,.026,angle)*(bright-19*(1-exp(-bright/19)))
            // Beyond the top row only the mean survives at the pole.
            // Continue a single gentle linear gradient across that cap.
            // The higher cloud deck catches silvery light through a tear
            // under the moon, leaving the foreground bank intact.
            const shelf = ramp(.002,.124,h)*ramp(.419,.283,h)
            const leak = (1-ramp(.038,.39,angle))*ramp(.00088,.005,angle)
            const shine = (9+36*halo)*shelf*(.5+.5*edge)+leak*(1+17*lo+11*scud)
            r += shine*.928
            g += shine*.941
            b += shine
            const roof = ramp(Math.min(.912,.755+.19*wind+.074*drift),.954,h)
            const overhead = 91+29*x-19*z
            r = mix(r+2.7*edge-over,overhead,roof)
            g = mix(g-1.2*edge-over,overhead+16,roof)
            b = mix(b-over,overhead+42,roof)
        }
        image[pos++]=Math.min(255,Math.max(0,Math.round(r)))
        image[pos++]=Math.min(255,Math.max(0,Math.round(g)))
        image[pos++]=Math.min(255,Math.max(0,Math.round(b)))
        if (inset) {
            const edge = 2*Math.max(Math.abs(col+.5-width/2),Math.abs(row+.5-height/2))/width
            image[pos++]=Math.round(255*ramp(.992,.736,edge))
        }
    }
}
writeFileSync(1,image)
