// Bake the actual continuous terrain grid into a lit rock/snow panorama.
// Rows follow distance and columns wrap across all nine sectors.
"use strict"
const {readFileSync} = require("node:fs")
const {columns, rows, width, height, pad, grid, seed, sun, fog} =
    JSON.parse(readFileSync(0,"utf8"))
const {min,max,sqrt,exp,abs,floor,sin} = Math
const pixel = v => max(0,min(255,v+.5)) | 0
const sat = v => min(1,max(0,v))
const smooth = x => x*x*(3-2*x)
const span = width*height
const colour = Buffer.alloc(span*3)
const dx = new Float32Array(span)
const dy = new Float32Array(span)
const dz = new Float32Array(span)
const vein = new Float32Array(span)
const heights = new Float32Array(span)
const field = new Float32Array(256*256)
let state = seed
for (let i=0; i<field.length; ++i) {
    state = Math.imul(1664525,state)+1013904223|0
    field[i] = state/2147483648
}

function noise(x,z) {
    const i=floor(x), j=floor(z), a=smooth(x-i), b=smooth(z-j)
    const l=i&255,r=(i+1)&255,n=(j&255)*256,f=((j+1)&255)*256
    return (field[n+l]*(1-a)+field[n+r]*a)*(1-b)+(field[f+l]*(1-a)+field[f+r]*a)*b
}

function cubic(p,a,b,q,t) {
    return a+.5*t*(b-p+t*(2*p-5*a+4*b-q+t*(3*(a-b)+q-p)))
}

function along(row, col, t, channel) {
    const line=grid[max(0,min(rows-1,row))]
    return cubic(line[(col+columns-1)%columns][channel],line[col][channel],
                 line[(col+1)%columns][channel],line[(col+2)%columns][channel],t)
}

function surface(col,row,fx,fy,c) {
    return cubic(along(row-1,col,fx,c),along(row,col,fx,c),along(row+1,col,fx,c),
                 along(row+2,col,fx,c),fy)
}

function interpolate() {
    for (let j=0; j<height; ++j) {
        const v=sat((j+.5-pad)/(height-2*pad))*(rows-1)
        const row=floor(v)
        for (let i=0; i<width; ++i) {
            const p=j*width+i, u=(i+.5)*columns/width, col=floor(u)
            const x=surface(col,row,u-col,v-row,0)
            const y=surface(col,row,u-col,v-row,1)
            const z=surface(col,row,u-col,v-row,2)
            // Bedding, pockets and fractures in metres, oblique to gravity.
            const a=x*.883+z*.471+y*.252
            const b=z*.852-x*.482+y*.691
            const bend=noise(a*.77,b*.74)
            const slant=b+.231*bend
            const fold=noise(a*2.7,slant*1.83)
            const cut=noise(a*6.37,slant*4.12)
            const grit=noise(a*12.3,slant*15.3)
            const rock=1.-abs(bend+.42*fold+.21*cut+.169*grit)
            const strata=sin(11.9*slant+1.671*a+2.35*cut+grit)
            dx[p]=x
            heights[p]=y
            dy[p]=y+.221*rock+.14*fold+.076*cut+.041*grit+.035*strata
            dz[p]=z
            vein[p]=rock*.61+.121*strata+.152*grit
        }
    }
}

function expose() {
    for (let j=0; j<height; ++j) for (let i=0; i<width; ++i) {
        const p=j*width+i
        const l=i>0?p-1:p+width-1,r=i+1<width?p+1:p-width+1
        const a=j>0?p-width:p,b=j+1<height?p+width:p
        const ux=dx[r]-dx[l],uy=dy[r]-dy[l],uz=dz[r]-dz[l]
        const vx=dx[b]-dx[a],vy=dy[b]-dy[a],vz=dz[b]-dz[a]
        const nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx
        const scale=1/max(.000001,sqrt(nx*nx+ny*ny+nz*nz))
        const incidence=sat((sun[0]*nx+sun[1]*ny+sun[2]*nz)*scale)
        const y=heights[p], slope=sat(ny*scale)
        const crack=sat(vein[p])
        const cleft=dy[p]-(dy[l]+dy[r]+dy[a]+dy[b])*.25
        const occlusion=.66+.316*sat(.594+cleft*3.17)
        // Broader slopes determine snow retention, wind and open sky.
        // Fine grit still controls the smaller facets of reflected light.
        const west=j*width+(i+width-6)%width, east=j*width+(i+6)%width
        const south=i+max(0,j-5)*width, north=i+min(height-1,j+5)*width
        const ax=dx[east]-dx[west],ay=heights[east]-heights[west],az=dz[east]-dz[west]
        const bx=dx[north]-dx[south],by=heights[north]-heights[south],bz=dz[north]-dz[south]
        const mx=ay*bz-az*by,my=az*bx-ax*bz,mz=ax*by-ay*bx
        const broad=1/max(.000001,sqrt(mx*mx+my*my+mz*mz))
        const peak=sat((mx*sun[0]+my*sun[1]+mz*sun[2])*broad)
        const cloud=sat(.6+.22*noise(dx[p]*.13,dz[p]*.09)+.54*peak)
        const pitch=sat(my*broad), altitude=sat((y+14)/60)
        const distance=sat(j/height)
        const wind=noise(dx[p]*.36+1.7,dz[p]*.24-.183*y)
        const frost=.53*y-20.6+7.61*slope+9.824*pitch+4.273*crack+3.121*wind
        const snow=smooth(sat(frost*.265))*sat(.11+1.97*pitch+.52*slope)
        const sunlit=(.63*incidence+.51*peak)*occlusion*(.51+.61*altitude)*cloud
        const base=(11+crack*36+16*slope+13*pitch)*occlusion+sunlit*58
        const ice=91+crack*34+sunlit*129
        const haze=sat(.026+.516*distance+.109*(1-altitude)+.156*exp(-abs(y)/3.216))
        const red=base*(1-snow)+ice*snow
        const green=(base+8)*(1-snow)+(ice+14)*snow
        const blue=(base+20)*(1-snow)+(ice+31)*snow
        colour[p*3]=pixel(red*(1-haze)+haze*fog[0])
        colour[p*3+1]=pixel((green-sunlit*24)*(1-haze)+haze*fog[1])
        colour[p*3+2]=pixel((blue-sunlit*57)*(1-haze)+haze*fog[2])
    }
}
interpolate()
expose()
process.stdout.write(colour)
