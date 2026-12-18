// Offline atmospheric volume. No scene logic or native renderer bindings.
// An expanding XZ grid keeps fine detail overhead and extends to the horizon.
"use strict"
const {Worker, isMainThread, workerData} = require("node:worker_threads")
const {readFileSync} = require("node:fs")

const P = isMainThread ? JSON.parse(readFileSync(0,"utf8")) : workerData.settings
const {width, height, size, layers, jobs, seed, cover, alpine, disk} = P
const [sx,sy,sz] = P.sun
const [fr,fg,fb] = P.fog
const area = size * size
const low = .74, high = 3.52, step = (high-low)/layers
const half = (size-1)/2, reach = 2.98
const extent = 1.97, maxDistance = extent * Math.sinh(reach)
const {PI,sin,cos,sqrt,exp,abs,min,max,floor} = Math
const tau = PI*2
const sat = x => min(1,max(0,x))
const smooth = x => x*x*(3-2*x)
const shade = x => min(255,max(0,x+.5)) | 0

// Seeded periodic lattice. Each worker reconstructs it from the supplied seed.
const grid = new Float32Array(64**3)
let state = (seed|0) || 172387
for (let i=0; i<grid.length; ++i) {
    state ^= state<<13
    state ^= state>>>17
    state ^= state<<5
    grid[i] = state/2147483648
}

function noise(x,y,z) {
    const i=floor(x), j=floor(y), k=floor(z)
    const a=smooth(x-i), b=smooth(y-j), c=smooth(z-k)
    const l=i&63, r=(i+1)&63
    const down=(j&63)<<6, up=((j+1)&63)<<6
    const near=(k&63)<<12, far=((k+1)&63)<<12
    const n0=near+down, n1=near+up, f0=far+down, f1=far+up
    const t=grid[n0+l]*(1-a)+grid[n0+r]*a, u=grid[n1+l]*(1-a)+grid[n1+r]*a
    const v=grid[f0+l]*(1-a)+grid[f0+r]*a, w=grid[f1+l]*(1-a)+grid[f1+r]*a
    return (t*(1-b)+u*b)*(1-c)+(v*(1-b)+w*b)*c
}

const coordinates = new Float64Array(size)
for (let i=0; i<size; ++i) coordinates[i]=extent*Math.sinh((i-half)*reach/half)
const reverse = new Float32Array(65537)
const scale = 32768 / maxDistance
for (let i=0; i<=65536; ++i) {
    const x=(i-32768)/scale
    reverse[i]=min(size-1.0001,max(0,half*(1+Math.asinh(x/extent)/reach)))
}
function index(x) {
    return reverse[max(0,min(65536,32768+x*scale+.5))|0]
}

function field(density,start,end) {
    for (let j=start; j<end; ++j) for (let i=0; i<size; ++i) {
        const x=coordinates[i], z=coordinates[j]
        const mass = noise(x*.315,5.1,z*.292)
        const shear = noise(x*.705,8.4,z*.669)
        const motion = noise(x*.574,7.3,z*.308)
        const sheet = noise(x*.984+motion,14.61,z*.538)
        const weather = .56*mass+.25*shear+.18*sheet+(cover-.53)*1.6
        const base = .871+.149*motion+.061*shear
        const top = 2.98+.303*mass-.29*shear
        const channel = .84*exp(-((x+.145*z)**2*.31+(z+4.8)**2*.042))
        const scud = .051*noise(x*5.2,12,z*5.2)+.034*noise(x*17,7.3,z*14.7)
        for (let layer=0; layer<layers; ++layer) {
            const y = low+step*(layer+.5)
            if (y<base || y>top) continue
            // A break in the overcast near the key light. The bank below
            // the disc still crosses its rim and casts a broken shadow.
            const px=x-y*sx/sy, pz=z-y*sz/sy
            const gap = exp(-(px*px*.78+pz*pz*.87))
            const e = (y-base)/(top-base)
            const x1 = x+.39*y+.195*motion, z1=z-.123*y+.213*shear
            const swell = noise(x1*1.13,y*1.38+10,z1*1.02)
            const curl = noise(x1*2.35+9.13,y*2.93,z1*2.1-.27*swell)
            const fold = noise(x1*4.86,y*5.076,z1*4.77)
            const a = noise(x1*9.39+fold*.25,y*9.77,z1*10.15)
            const b = noise(x1*20.8,y*21.78+fold*.7,z1*19.66)
            const turbulence = .38*swell+.216*curl+.123*fold+.078*a+.048*b
            const lobes = .105*(.56-abs(curl+.39*fold))+.066*(.5-abs(a-.4*fold))
            const bank = 1. - ((e-.49)*1.98)**2
            const wrack = .195*sheet+.254*swell+.131*fold+.11*a+.071*b
            const lowCloud = (.17-abs(e-.127)) * 3.7 + wrack + weather*.42-.535
            const body = bank*.66+weather+turbulence+lobes-.611
            const cut = gap*.54 + channel*.373
            const streak = .11-Math.abs(e-.122)*2.5
            const scudLine = .094*shear+(px*sz-pz*sx)*.21+.182 + scud
            const veil = gap*(streak-2.7*abs((px*sx+pz*sz)-scudLine))
            const water = max(body-cut,lowCloud-cut*.57,veil)
            density[layer*area+j*size+i] = sat(water*3.82)*sat(e*12)*sat((1-e)*12)
        }
    }
}

function bilinear(a,k,u,v) {
    const x=u|0,z=v|0
    const f=u-x,g=v-z
    const i=k+x+z*size
    return ((1-f)*a[i]+f*a[i+1])*(1-g)+((1-f)*a[i+size]+f*a[i+size+1])*g
}

// Transfer optical depth down the volume in the actual light direction.
// A clear cell is still shadowed by the cloud above it.
function scatter(density,illumination) {
    const u=new Float32Array(size), v=new Float32Array(size)
    for (let i=0; i<size; ++i) {
        u[i]=index(coordinates[i]+step*sx/sy)
        v[i]=index(coordinates[i]+step*sz/sy)
    }
    let old=new Float32Array(area), next=new Float32Array(area)
    const extinction=5.8*step/sy
    for (let k=layers-1; k>=0; --k) {
        for (let j=0; j<size; ++j) for (let i=0; i<size; ++i) {
            const q=j*size+i, p=k*area+q
            const depth=bilinear(old,0,u[i],v[j])
            const here=density[p]*extinction
            const through=depth+here*.45
            illumination[p]=exp(-through)+.42*exp(-.235*through)
            next[q]=depth+here
        }
        const temp=old
        old=next
        next=temp
    }
}

function ridge(x,z) {
    // Folded strata beyond the geometry. A higher snow range is available
    // for the alpine drawing without changing the atmospheric equations.
    let peaks=0
    for (let n=1; n<=256; n*=2)
        peaks += (1-abs(noise(x*n*3.41,4.76,z*n*3.41))) * Math.pow(n,-.71)
    const fold = .5+.5*noise(x*1.53,7.16,z*1.53)
    return alpine ? .034+.061*peaks+.117*fold : .018+.043*peaks+.021*fold
}

function picture(density, illumination, pixels, start, end) {
    const ax=new Float64Array(width), az=new Float64Array(width)
    const mountain=new Float64Array(width), alignment=new Float64Array(width)
    const rayR=new Float64Array(layers), weight=new Float64Array(layers)
    const dawn=new Float64Array(width)
    const heading=PI*(P.heading || 0)/180
    for (let i=0; i<width; ++i) {
        const t=tau*((i+.5)/width-.5)
        ax[i]=sin(t)
        az[i]=-cos(t)
        mountain[i]=ridge(ax[i],az[i])
        alignment[i]=ax[i]*sx+az[i]*sz
        dawn[i]=pow4(max(0,cos(t-heading)))*exp(-5*sin(t-heading)**2)
    }
    const key = sqrt(sx*sx+sz*sz)
    const moon = cos(disk*PI/180)
    for (let row=start; row<end; ++row) {
        const pitch=PI/2-tau*(row+.5)/width
        const y=sin(pitch), horizontal=cos(pitch)
        const air=exp(-max(0,y)*2.87)
        const horizon=exp(-max(0,y)*6.89)
        const bottom=exp(-19*min(0,y)**2)
        if (pitch>0) {
            for (let k=0; k<layers; ++k) {
                const h=low+step*(k+.5)
                // Intersect a curved layer. The optical path stays bounded
                // as rays graze the horizon and pass through distant haze.
                const t=2*h/(y+sqrt(y*y+2*h/74))
                const r=horizontal*t
                rayR[k]=r*maxDistance/sqrt(maxDistance*maxDistance+r*r)
                weight[k] = 4.93*step/sqrt(y*y+2*h/74)
            }
        }
        for (let i=0; i<width; ++i) {
            const x=ax[i]*horizontal,z=az[i]*horizontal
            const facing=max(-1,min(1,y*sy+horizontal*alignment[i]))
            const delta=1-facing
            const city=dawn[i]
            const tint=alpine ? .82 : .34
            const warm=(.43+.37*city+.19*alignment[i])*tint
            let red=21+103*air+(59*warm+12)*horizon
            let green=36+117*air+(36*warm+4)*horizon
            let blue=65+121*air-33*warm*horizon
            const glint=exp(-delta*6.8), corona=exp(-delta*62)
            const hot=glint*62+corona*99+exp(-delta*290)*78
            red += hot
            green += hot*(alpine ? .78 : .963)
            blue += hot*(alpine ? .47 : .993)
            const radius=1-moon
            if (delta<radius*1.06) {
                const grain=.52*noise(x*35,y*29,z*33)+.24*noise(x*69,y*79,z*75)
                const plain=.24*noise(x*124,y*144,z*171)+.14*noise(x*251,y*260,z*221)
                const mare=sat((.14-grain-plain)*1.6)*39*(alpine ? 0 : 1)
                const fill=sat(14*(1.042-delta/radius))
                red += (255-mare-red)*fill
                green += (253-mare*.86-green)*fill
                blue += ((alpine?206:245)-mare*.73-blue)*fill
            }

            // Integrate front to back. Wind-carved wisps shift the ray
            // at a much smaller scale than the volume's billowing masses.
            if (pitch>0) {
                const salt=noise(x*146, y*123, z*113)
                const dust=noise(x*293, y*307, z*320)
                const warp=noise(x*36, y*29, z*31)
                const grain=noise(x*73,y*65,z*79)
                const drift=.009*warp+.004*grain+.002*salt+.001*dust
                const cross=.006*grain-.004*salt-.005*warp
                let t=1, keyLight=0, altitude=0
                for (let k=0; k<layers && t>.006; ++k) {
                    const u=index(rayR[k]*(ax[i]+drift)+.011*grain)
                    const v=index(rayR[k]*(az[i]+cross)+.009*warp)
                    const q=bilinear(density,k*area,u,v)
                    if (q<.001) continue
                    const intercepted=t*(1-exp(-q*weight[k]))
                    keyLight += intercepted*bilinear(illumination,k*area,u,v)
                    altitude += intercepted*k/layers
                    t-=intercepted
                }
                const body=1-t
                const light=keyLight*(.764+glint*.92+corona*1.1)
                const glare=9*pow4(max(0,facing)) + 37*corona + 71*exp(-delta*190)
                const depth=sat((y-.015)*3.81)
                const h=39+25*air+glare+1.57*salt+1.23*dust
                const blend=1.-.19*air
                const transition = (1-depth)*(.45+.42*air)
                const flare = transition*27+city*(transition*89 + 62*exp(-((y-.191)**2)*42))
                const clearR = (h+flare+16*warm)*body + 33*altitude + (104+32*warm)*light
                const clearG = (h+12+flare*.7)*body + 40*altitude + (108+9*warm)*light
                const clearB = (h+29+flare*.44)*body + 52*altitude + (121-37*warm)*light
                red += (clearR-red*body)*blend
                green += (clearG-green*body)*blend
                blue += (clearB-blue*body)*blend
                // High cirrus bridges otherwise isolated openings.
                const thread = .56*noise(x*7+grain*.36,y*19,z*31)+.26*noise(x*13,y*34,z*54)+.13*salt
                const veil=sat((thread-.23)*.9)*t
                red += veil*(176-red)
                green += veil*(187-green)
                blue += veil*(209-blue)
            }
            // A broken bank of city light reflected by rain above the roofs.
            const billow = noise(x*7.63,y*13.4,z*7.797)
            const plume = .96+.168*billow+.063*noise(x*32,y*48,z*31)
            const sweep = .26+.084*alignment[i]+.052*city
            const damp = exp(-((pitch-sweep)**2)*25)*plume
            const quay = .66-.27*city+.26*glint+.17*alignment[i]
            const bounce = damp*quay*(alpine ? 23 : 66)
            red += bounce*1.061
            green += bounce
            blue += bounce*.892
            if (alpine) {
                const rim = 61*exp(-((y-.214)**2)*7.65)
                red += rim*(.621+.418*glint)
                green += rim*.262
                blue -= rim*.273
            }
            const ridgeLine = mountain[i]
            if (pitch<ridgeLine) {
                const frost = noise(x*13,y*18,z*13)*.41+noise(x*41,y*37,z*41)*.16
                const strata = noise(x*67,y*37,z*65)
                const snow = alpine ? sat((pitch/ridgeLine-.39-frost-.28*strata)*2.3) : 0
                const forward = sat(.5+alignment[i]/(2*max(.001,key)))
                const glow = 16*frost + 5*strata + 7*city + (12+21*forward)*snow + bounce*.42
                const fall = sat((ridgeLine-pitch)*width/tau)
                red += (fr+glow-red)*fall
                green += (fg+glow*.91-green)*fall
                blue += (fb+glow*.87-blue)*fall
            }
            if (pitch<0) {
                red = red*bottom+(1-bottom)*29
                green = green*bottom+(1-bottom)*37
                blue = blue*bottom+(1-bottom)*51
            }
            const p=3*(row*width+i)
            pixels[p]=shade(red)
            pixels[p+1]=shade(green)
            pixels[p+2]=shade(blue)
        }
    }
}

function pow4(x) { const t=x*x; return t*t }

async function run() {
    const density=new Float32Array(new SharedArrayBuffer(area*layers*4))
    const illumination=new Float32Array(new SharedArrayBuffer(area*layers*4))
    const pixels=new Uint8Array(new SharedArrayBuffer(width*height*3))
    const distribute=(operation, rows)=>Promise.all(Array.from({length:jobs},(_,i)=>
        new Promise((resolve,reject)=>{
            const w=new Worker(__filename,{workerData:{operation,settings:P,density,illumination,pixels,
                start:floor(rows*i/jobs), end:floor(rows*(i+1)/jobs)}})
            w.once("error",reject)
            w.once("exit",status=>status===0 ? resolve() : reject(Error("Sky worker failed")))
        })))
    await distribute("field", size)
    scatter(density,illumination)
    await distribute("picture", height)
    process.stdout.write(Buffer.from(pixels))
}

if (isMainThread) run().catch(error=>{process.stderr.write(String(error)); process.exitCode=1})
else if (workerData.operation==="field") field(workerData.density,workerData.start,workerData.end)
else picture(workerData.density,workerData.illumination,workerData.pixels,workerData.start,workerData.end)
