// Four rows of 4 original materials. Write colour, tangent normals and a
// single packed occlusion / roughness / metalness map without external tools.
import { writeFileSync } from "node:fs"
import { join } from "node:path"
import { deflateSync } from "node:zlib"

const folder = process.argv[2], n = Number(process.argv[3] || 512)
if (![64,256,512].includes(n)) throw Error("Expected an atlas tile size of 64, 256 or 512")
const width = 4*n, stride = 3*width + 1
const [colour,normal,finish] = Array.from({length:3}, () => Buffer.alloc(stride*width))
const crc = Array.from({length:256}, (_,i) => {
    let v=i
    for (let k=0;k<8;++k) v=(v>>>1) ^ ((v&1) ? 0xedb88320 : 0)
    return v
})
function be(x) {
    const b = Buffer.alloc(4)
    b.writeUInt32BE(x>>>0)
    return b
}
function chunk(type,payload) {
    const body = Buffer.concat([Buffer.from(type),payload])
    let sum = -1
    for (const byte of body) sum = crc[(sum ^ byte)&255] ^ (sum>>>8)
    return Buffer.concat([be(payload.length),body,be(~sum)])
}
function save(name,bytes) {
    const header = Buffer.concat([be(width),be(width),Buffer.from([8,2,0,0,0])])
    const png = Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),
        chunk("IHDR",header),chunk("IDAT",deflateSync(bytes,{level:3})),chunk("IEND",Buffer.alloc(0))])
    writeFileSync(join(folder,name+".png"),png)
}
function hash(i,j,k) {
    let h = Math.imul(i,3812015801) ^ Math.imul(j,1126129123) ^ Math.imul(k,165667919)
    h = Math.imul(h ^ (h>>>16), 0x7feb352d)
    h = Math.imul(h ^ (h>>>15), 0x846ca68b)
    return ((h ^ (h>>>16))>>>0) / 4294967296
}
const {sin,cos,abs,min,max,sqrt,floor,round,exp,PI} = Math
const tau=2*PI
const clip = x => min(1,max(0,x))
const byte = x => min(255,max(0,round(x)))
const mix = (a,b,t) => a+(b-a)*t
const ease = t => t*t*(3-2*t)
const fract = x => x-floor(x)
const ridge = t => 1-abs(2*fract(t)-1)
function noise(x,y,k) {
    const i=floor(x),j=floor(y), u=ease(x-i),v=ease(y-j)
    return mix(mix(hash(i,j,k),hash(i+1,j,k),u),
               mix(hash(i,j+1,k),hash(i+1,j+1,k),u),v)-.5
}
const atlas=[
    [88,106,119,.376,.86],[42,49,53,.487,.81],[131,101,64,.438,.77],[191,154,91,.367,.84],
    [69,23,29,.794,.01],[24,40,52,.751,.01],[106,63,38,.78,.01],[151,141,108,.742,.01],
    [34,29,25,.571,.02],[71,43,29,.531,.02],[127,113,83,.69,.01],[81,92,99,.453,.78],
    [19,20,19,.75,.01],[171,177,177,.274,.89],[87,78,56,.41,.806],[81,20,19,.493,.16]
]
// Cut a short irregular bevel into a panel, leaving a burnished lip on
// one side and darkened metal at its floor. Work in tile coordinates.
function scores(k) {
    const field = new Float32Array(n*n)
    for (let i=0;i<42;++i) {
        const h = u=>hash(i,u,k+824)
        const x=(.015+.94*h(0))*n, y=(.013+.97*h(1))*n
        const a=tau*(h(2)*.391+.023+.27*(i%2))
        const dx=cos(a),dy=sin(a)
        const length=n*(.025+.272*h(3)**2)
        const width=max(.52,n*(.0018+.0063*h(4)**2))*(k===13?.61:1)
        const lo=t=>max(0,floor(t-2*width))
        const hi=t=>min(n,t+2*width)
        const x1=x+length*dx,y1=y+length*dy
        for(let v=lo(min(y,y1));v<hi(max(y,y1));++v) {
            for(let u=lo(min(x,x1));u<hi(max(x,x1));++u) {
                const b=u-x,c=v-y,t=(b*dx+c*dy)/length
                if(t<=0 || t>=1) continue
                const dist=(b*dy-c*dx)/width+.255*sin(t*9+.037*k)
                const fade=min(1,16*t,8*(1-t))
                const lip=clip(1-2.8*abs(dist-1))
                const cut=clip(1-abs(dist))
                const value=fade*(.764*lip-cut)*(.46+.54*h(floor(t*9)))
                if(abs(field[v*n+u])<abs(value)) field[v*n+u]=value
            }
        }
    }
    return field
}
for (let k=0;k<16;++k) {
    const x0=k%4*n,y0=floor(k/4)*n
    const heights = new Float32Array(n*n)
    const metal = k<4 || k>12
    const hide = k===8 || k===9
    const cuts = (metal||hide) && scores(k)
    for (let j=0;j<n;++j) for (let i=0;i<n;++i) {
        const u=(i+.5)/n,v=(j+.5)/n, off=(j+y0)*stride+1+3*(x0+i)
        const cloud=noise(u*5,v*4,131+k), pock=noise(u*29,v*28,559+k)
        const mottle=noise(u*109,v*117,317+k)
        const grain=hash(i,j,k)-.5
        let [red,green,blue,rough,conductive] = atlas[k]
        const rim=min(min(u,v),min(1-u,1-v))-.03
        let ao=.992,relief=0,light=1+.168*cloud+.112*pock+.082*grain
        if (metal) {
            const score=cuts[j*n+i]
            const oxide=noise(13*u+2*v,18*v,381+k)
            const rust=clip(5.2*(-cloud*.531+.397*oxide-pock*.281-mottle*.213-.144))
            const scrape = clip((abs(noise(39*u+71*v,13*v,76+k))-.307)*17)*
                           clip((ridge(21*u+48*v+.33*pock)-.902)*13)
            const wear=clip(1-69*rim+1.57*pock+.83*mottle)
            const stains=clip(.882*rust+.262*pock+.284*grain-.616*wear)
            relief = .437*cloud+.275*pock+.164*mottle+.083*grain-.359*rust-.126*scrape+.602*score
            rough += .113*mottle+.167*grain+.231*stains+.186*cloud-.163*wear-.24*score
            conductive -= .53*stains
            ao-=.336*stains+.149*scrape+.446*max(0,-score)
            light+=.257*wear+.289*scrape+.171*mottle+.151*grain+.206*oxide+.421*score
            const copper=k===2 || k===3 || k===14
            red=mix(red,copper ? 49 : 76,stains)
            green=mix(green,copper ? 91 : 42,stains)
            blue=mix(blue,copper ? 81 : 28,stains)
            if (k===15) {
                const chip = clip(7*(.57*wear + .29*rust + .39*pock + .15*grain - .421))
                red=mix(red,81,chip); green=mix(green,81,chip); blue=mix(blue,73,chip)
                conductive+=.58*chip
                relief-=.331*chip
            }
            if (k===14) {
                // Inlaid acanthus eyes over a rubbed brass ground.
                const a=tau*7*u,b=tau*5*v
                const leaf=abs(abs(sin(a)*.56)-.317*(1+.93*cos(b)))
                const line=clip(1.37-18*leaf)
                const bead=clip(2.15-18*(sin(a)**2+sin(b)**2))
                const motif=clip((line+bead)*(1-.83*rust))
                red+=motif*96; green+=motif*77; blue+=motif*29
                relief+=.417*motif
                rough-=.081*motif
            }
        } else if (k===11) {
            // Alternating tilted wire loops. The holes remain dark even
            // under the skylight. Shape, highlights and cavities agree.
            const x=u*32,y=v*42
            let wire=0
            for (let line=floor(y)-1;line<=floor(y)+1;++line) {
                const dy=(y-line-.5)*.711
                const dx=fract(x+.5*(line&1))-.5+.231*dy*(line&1 ? 1 : -1)
                const d=abs(sqrt(dx*dx+dy*dy)-.376)
                wire=max(wire,sqrt(clip(1-(d/.101)**2))*(.82+.357*dy))
            }
            relief=1.27*wire+.064*grain
            light*=.292+.955*wire
            rough+=.18*(1-wire)+.197*grain
            ao=.337+.663*wire
        } else if (hide) {
            const fracture=clip(1.15-23*abs(noise(u*49,v*31,219+k)+.173*mottle))
            const punch=clip(1.2-148*abs(rim-.018))
            relief=.57*cloud+.316*pock+.218*mottle+.098*grain-.194*fracture-.313*punch+.373*cuts[j*n+i]
            light+=.242*grain+.186*mottle-.218*punch-.16*fracture+.416*cuts[j*n+i]
            rough+=.13*grain+.182*pock+.114*fracture
            ao-=.11*fracture+.211*punch
        } else {
            const row=floor(103*v)
            const bias=(row%10)<5 ? 1 : -1
            const warp=sin(tau*(117*u+.024*cloud+v*.78))
            const weft=sin(tau*(107*v+.115*u+.043*pock))
            const weave=(warp*weft+.6*sin(tau*(49*v+28*bias*u)))/1.6
            const nap=k===10 ? sin(tau*(57*u+49*v)) : weave
            const seams=clip(1.48-72*abs(fract(u*18+.036*cloud+.029*pock)-.5))
            const rise=sin(tau*(u*18+.036*cloud+.029*pock)+.162)
            const mud=clip(4*(.36*cloud+.24*pock+.17*mottle+v*.49-.423))
            const quilt=k===6?.681:k===5?.329:.121
            relief=.396*cloud+.217*pock+.089*grain+.134*nap+quilt*(.46*rise-.371*seams)
            light+=.129*nap+.225*grain+.269*cloud+.19*mottle+quilt*(.144*rise-.477*seams)-.391*mud
            rough-=.081*mud
            ao-=.216*seams*quilt+.236*mud
            rough+=.22*grain+.071*nap
            ao-=.174*clip(-nap)
        }
        heights[j*n+i] = relief
        colour[off] = byte(red*light)
        colour[off+1] = byte(green*light)
        colour[off+2] = byte(blue*light)
        finish[off] = byte(255*ao)
        finish[off+1] = byte(255*rough)
        finish[off+2] = byte(255*conductive)
    }
    const depth = k===11 ? 1.65 : metal ? .776 : 1.116
    for (let j=0;j<n;++j) for (let i=0;i<n;++i) {
        const off=(j+y0)*stride+1+3*(x0+i)
        const x=depth*(heights[j*n+max(0,i-1)]-heights[j*n+min(n-1,i+1)])
        const y=depth*(heights[min(n-1,j+1)*n+i]-heights[max(0,j-1)*n+i])
        const k=127.5/sqrt(1+x*x+y*y)
        normal[off] = byte(127.5+x*k)
        normal[off+1] = byte(127.5+y*k)
        normal[off+2] = byte(127.5+k)
    }
}
save("dye",colour)
save("tooling",normal)
save("orm",finish)
