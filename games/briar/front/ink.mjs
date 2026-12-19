/** A small, deterministic plate press. Coordinates are logical screen pixels.
 * Curves are filled at three samples per axis, with premultiplied coverage.
 * Conversion to straight alpha is the final step before writing the atlas.
 */
import { writeFileSync } from 'node:fs'
import { crc32, deflateSync } from 'node:zlib'

export const clamp = x => Math.max(0, Math.min(1, x))
export const mix = (x,y,t) => x+(y-x)*t
export const tau = 2*Math.PI
export const rgba = (colour, opacity=1) => colour | (Math.round(255*clamp(opacity)) << 24)

export function tone(a,b,t) {
    t=clamp(t)
    return (Math.round(mix(a>>16,b>>16,t))<<16) |
        (Math.round(mix((a>>8)&255,(b>>8)&255,t))<<8) |
        Math.round(mix(a&255,b&255,t))
}

export function grain(x,y) {
    let v=Math.imul(Math.floor(x*6)+907,0x68e31da4)^Math.imul(Math.floor(y*6)-142,0x1b56c4e9)
    v=Math.imul(v^(v>>>13),0x6dcc62e9)
    return ((v^(v>>>15))>>>0)/4294967296-.5
}

export function ramp(stops,v) {
    for(let i=1;i<stops.length;i++) {
        const [q,last]=stops[i-1], [k,next]=stops[i]
        if(v<=k) return tone(last,next,(v-q)/(k-q))
    }
    return stops[stops.length-1][1]
}

export function wash(stops,y,h,noise=0,tilt=0) {
    return (u,v) => rgba(ramp(stops,(v-y+u*tilt)/h+noise*grain(u,v)))
}

export function oval(x,y,w,h,angle=0,n=40) {
    const c=Math.cos(angle),s=Math.sin(angle)
    return Array.from({length:n},(_,i) => {
        const a=tau*i/n, u=w*Math.cos(a), v=h*Math.sin(a)
        return [x+c*u-s*v,y+c*v+s*u]
    })
}

export function bow(x,y,w,h,from,to,n=24) {
    return Array.from({length:n+1},(_,i) => {
        const a=mix(from,to,i/n)
        return [x+w*Math.cos(a),y+h*Math.sin(a)]
    })
}

export function path(d) {
    // M, L, Q and C are absolute. Independent closed contours are filled
    // using the even-odd rule, so each letter can have several counters.
    const words=d.match(/[MLQCZ]|[-+]?(?:\d*\.\d+|\d+\.?)/g)
    const result=[]
    let cmd='', line=null, i=0
    const arg=()=>Number(words[i++])
    while(i<words.length) {
        if(/[MLQCZ]/.test(words[i])) cmd=words[i++]
        if(cmd==='M') {
            line=[[arg(),arg()]]
            result.push(line)
            cmd='L'
        } else if(cmd==='L') {
            line.push([arg(),arg()])
        } else if(cmd==='Q' || cmd==='C') {
            const [x,y]=line[line.length-1]
            const a=arg(), b=arg(), c=arg(), e=arg()
            const u=cmd==='C'?arg():0, v=cmd==='C'?arg():0
            const count=cmd==='C'?14:10
            for(let k=1;k<=count;k++) {
                const t=k/count, s=1-t
                line.push(cmd==='C'?
                    [s*s*s*x+3*t*s*s*a+3*t*t*s*c+t*t*t*u,
                     s*s*s*y+3*t*s*s*b+3*t*t*s*e+t*t*t*v]:
                    [s*s*x+2*t*s*a+t*t*c, s*s*y+2*t*s*b+t*t*e])
            }
        } else if(cmd==='Z') {
            cmd=''
        } else {
            throw new Error('Bad curve near '+words.slice(i,i+6).join(' '))
        }
    }
    return result
}

export function ribbon(points, width, closed=false) {
    const left=[],right=[], count=points.length
    const normal=(a,b)=>{
        const x=b[0]-a[0],y=b[1]-a[1],l=Math.hypot(x,y)||1
        return [-y/l,x/l]
    }
    for(let i=0;i<count;i++) {
        const [x,y]=points[i]
        let a=normal(points[(i+count-1)%count],points[i])
        let b=normal(points[i],points[(i+1)%count])
        if(!closed && i===0) a=b
        if(!closed && i===count-1) b=a
        const reach=typeof width==='function'?width(i/(count-1)):width
        const k=.5*reach/Math.max(.41,1+a[0]*b[0]+a[1]*b[1])
        const dx=(a[0]+b[0])*k,dy=(a[1]+b[1])*k
        left.push([x+dx,y+dy])
        right.push([x-dx,y-dy])
    }
    return closed?[left,right]:[left.concat(right.reverse())]
}

function diffusion(source,w,h,r,horizontal) {
    const out=new Float32Array(w*h), n=horizontal?w:h
    const stride=horizontal?1:w, runs=horizontal?h:w
    for(let row=0;row<runs;row++) {
        const origin=horizontal?row*w:row
        let acc=0
        for(let i=0;i<Math.min(n,r);i++) acc+=source[origin+i*stride]
        for(let i=0;i<n;i++) {
            if(i+r<n) acc+=source[origin+(i+r)*stride]
            if(i>r) acc-=source[origin+(i-r-1)*stride]
            out[origin+i*stride]=acc/(2*r+1)
        }
    }
    return out
}

export class Ink {
    constructor(width,height,tileScale,samples=3) {
        this.samples=samples
        this.scale=tileScale*samples
        this.width=width*samples
        this.height=height*samples
        this.data=new Uint8ClampedArray(this.width*this.height*4)
        this.shadows=[]
    }

    shape(polys,paint,opacity=1) {
        const width=this.width,height=this.height,scale=this.scale
        const data=this.data, edges=[]
        let lo=height,hi=-1
        for(const points of polys) {
            for(let j=0;j<points.length;j++) {
                const p=points[j],q=points[(j+1)%points.length]
                if(p[1]===q[1]) continue
                const y0=Math.min(p[1],q[1])*scale
                const y1=Math.max(p[1],q[1])*scale
                const start=Math.max(0,Math.ceil(y0-.5))
                const end=Math.min(height,Math.ceil(y1-.5))
                if(end<=start) continue
                const m=(q[0]-p[0])/(q[1]-p[1])
                const x=p[0]*scale+(.5-p[1]*scale)*m
                edges.push({start,end,m,x})
                lo=Math.min(lo,start)
                hi=Math.max(hi,end)
            }
        }
        const solid=typeof paint==='number', packed=solid?rgba(paint):0, cut=[]
        for(let j=lo;j<hi;j++) {
            cut.length=0
            for(const line of edges) {
                if(j>=line.start && j<line.end) cut.push(line.x+line.m*j)
            }
            cut.sort((a,b)=>a-b)
            for(let k=0;k+1<cut.length;k+=2) {
                const start=Math.max(0,Math.ceil(cut[k]-.5))
                const end=Math.min(width,Math.ceil(cut[k+1]-.5))
                let i=(j*width+start)*4
                for(let x=start;x<end;x++,i+=4) {
                    const c=solid?packed:paint((x+.5)/scale,(j+.5)/scale)
                    const a=opacity*(c>>>24)/255,s=1-a
                    data[i]  =data[i]*s+((c>>16)&255)*a
                    data[i+1]=data[i+1]*s+((c>>8)&255)*a
                    data[i+2]=data[i+2]*s+(c&255)*a
                    data[i+3]=data[i+3]*s+255*a
                }
            }
        }
    }

    poly(points,paint,alpha) {this.shape([points],paint,alpha)}
    box(x,y,w,h,paint,alpha) {this.poly([[x,y],[x+w,y],[x+w,y+h],[x,y+h]],paint,alpha)}
    oval(x,y,w,h,paint,alpha,angle=0) {this.poly(oval(x,y,w,h,angle),paint,alpha)}
    ink(d,paint,alpha) {this.shape(path(d),paint,alpha)}
    line(points,width,paint,alpha,closed=false) {
        this.shape(ribbon(points,width,closed),paint,alpha)
    }
    trace(d,width,paint,alpha) {
        for(const p of path(d)) this.line(p,width,paint,alpha)
    }
    ring(x,y,r,width,paint,alpha=1) {this.line(oval(x,y,r,r,0,64),width,paint,alpha,true)}
    shadow(colour=0x100708,radius=.78,opacity=1.36,shift=.68) {
        this.shadows.push([colour,radius,opacity,shift])
    }

    finish() {
        const src=this.data,n=this.samples,w=this.width/n,h=this.height/n
        const scale=this.scale/n,dest=new Uint8ClampedArray(w*h*4)
        const alpha=new Float32Array(w*h)
        for(let y=0;y<h;y++) {
            for(let x=0;x<w;x++) {
                let r=0,g=0,b=0,a=0
                for(let iy=0;iy<n;iy++) {
                    let i=4*((y*n+iy)*this.width+x*n)
                    for(let ix=0;ix<n;ix++,i+=4) {
                        r+=src[i]; g+=src[i+1]; b+=src[i+2]; a+=src[i+3]
                    }
                }
                const p=y*w+x
                dest[4*p]=r/(n*n)
                dest[4*p+1]=g/(n*n)
                dest[4*p+2]=b/(n*n)
                dest[4*p+3]=a/(n*n)
                alpha[p]=a/(n*n*255)
            }
        }
        for(const [colour,radius,strength,shift] of this.shadows) {
            const r=Math.max(1,Math.round(radius*scale*.735))
            const dy=Math.round(shift*scale)*w
            let field=alpha
            for(let k=0;k<2;k++) {
                field=diffusion(field,w,h,r,true)
                field=diffusion(field,w,h,r,false)
            }
            for(let p=0;p<alpha.length;p++) {
                if(p<dy || p-dy>=alpha.length) continue
                const o=p*4
                const a=clamp(field[p-dy]*strength)*(1-dest[o+3]/255)
                dest[o]+=(colour>>16)*a
                dest[o+1]+=((colour>>8)&255)*a
                dest[o+2]+=(colour&255)*a
                dest[o+3]+=255*a
            }
        }
        for(let p=0;p<dest.length;p+=4) {
            const a=dest[p+3]
            if(a>0 && a<255) {
                dest[p]*=255/a
                dest[p+1]*=255/a
                dest[p+2]*=255/a
            }
        }
        return Buffer.from(dest.buffer)
    }
}

export function writeAtlas(file,w,h,pixels) {
    function chunk(tag,data) {
        const out=Buffer.alloc(12+data.length)
        out.writeUInt32BE(data.length,0)
        out.write(tag,4,'ascii')
        data.copy(out,8)
        out.writeUInt32BE(crc32(out.subarray(4,-4)),out.length-4)
        return out
    }
    const header=Buffer.alloc(13)
    header.writeUInt32BE(w,0)
    header.writeUInt32BE(h,4)
    header[8]=8
    header[9]=6
    // Sub prediction makes both transparent gutters and metal gradients cheap.
    const stride=4*w, raw=Buffer.alloc((stride+1)*h)
    for(let y=0;y<h;y++) {
        const src=y*stride,dst=y*(stride+1)
        raw[dst]=1
        for(let j=0;j<stride;j++) raw[dst+1+j]=pixels[src+j]-(j<4?0:pixels[src+j-4])
    }
    const data=Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),
        chunk('IHDR',header),chunk('IDAT',deflateSync(raw,{level:7})),chunk('IEND',Buffer.alloc(0))])
    if(data.length>16*1024*1024) throw new Error('Plate press exceeded 16 MiB PNG budget')
    writeFileSync(file,data)
}
