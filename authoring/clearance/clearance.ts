/** Extra, stationary surface coverage exported by eng clearance.
 * Deliberately separate from simulation solids and physics queries. */
interface ClearanceGrid {
    readonly x: number
    readonly y: number
    readonly z: number
    readonly cell: number
    readonly nx: number
    readonly ny: number
    readonly nz: number
    readonly directory: string
    readonly tiles: string
}

function clearanceDigit(s: string, index: number): number {
    const n=s.charCodeAt(index)
    if (!(n>=48 && n<=112 && n!==92)) throw Error("Damaged clearance data")
    return n-(n>92 ? 49 : 48)
}

/** Nearest occupied cell along a finite segment. The normal belongs to the
 * entry face of the cell and is zero for a start inside an occupied cell. */
function clearanceProbe(g: ClearanceGrid, a: Vec3, b: Vec3):
        {distance:number,normal:Vec3} | undefined {
    const {nx,ny,nz,cell,directory,tiles}=g
    const width=Math.ceil(nx/8), height=Math.ceil(ny/8)
    if (!(cell>=.01 && cell<=2 && nx>0 && ny>0 && nz>0 &&
          nx<=4096 && ny<=4096 && nz<=4096 &&
          Number.isInteger(nx) && Number.isInteger(ny) && Number.isInteger(nz) &&
          directory.length===width*height*Math.ceil(nz/6)*3 && tiles.length%64===0))
        throw Error("Invalid clearance grid")
    const x=(a.x-g.x)/cell, y=(a.y-g.y)/cell, z=(a.z-g.z)/cell
    const u=(b.x-a.x)/cell, v=(b.y-a.y)/cell, w=(b.z-a.z)/cell
    if (!Number.isFinite(x+y+z+u+v+w)) throw Error("Invalid clearance segment")
    if (!u && !v && !w) return undefined

    let t=0, stop=1, face=-1
    function clip(p:number,d:number,n:number,i:number) {
        if (!d) return p>=0 && p<n
        const enter=((d>0 ? 0 : n)-p)/d
        if (enter>t) { t=enter; face=i }
        stop=Math.min(stop,((d>0 ? n : 0)-p)/d)
        return t<=stop
    }
    if (!clip(x,u,nx,0) || !clip(y,v,ny,1) || !clip(z,w,nz,2)) return undefined
    function start(p:number,d:number,n:number) {
        const q=p+t*d
        return Math.max(0, Math.min(n-1,d<0 ? Math.ceil(q)-1 : Math.floor(q)))
    }
    let i=start(x,u,nx), j=start(y,v,ny), k=start(z,w,nz)
    const sx=Math.sign(u), sy=Math.sign(v), sz=Math.sign(w)
    const dx=Math.abs(1/u), dy=Math.abs(1/v), dz=Math.abs(1/w)
    let tx=u ? (i+(u>0?1:0)-x)/u : Infinity
    let ty=v ? (j+(v>0?1:0)-y)/v : Infinity
    let tz=w ? (k+(w>0?1:0)-z)/w : Infinity
    // Walk in monotonically increasing segment time. Never skip a thin
    // sheet crossed between two sample positions, including on diagonals.
    let last=-1, page=0
    while (t<=stop && i>=0 && j>=0 && k>=0 && i<nx && j<ny && k<nz) {
        const base=3*((i>>3)+width*((j>>3)+height*Math.floor(k/6)))
        if (base!==last) {
            page=clearanceDigit(directory,base) + 64*clearanceDigit(directory,base+1)
                + 4096*clearanceDigit(directory,base+2)
            last=base
        }
        if (page) {
            const mask=clearanceDigit(tiles,(page-1)*64+(i&7)+8*(j&7))
            if (mask & (1<<(k%6))) {
                const normal={x:face===0 ? -sx : 0, y:face===1 ? -sy : 0, z:face===2 ? -sz : 0}
                return {distance:t*cell*Math.sqrt(u*u+v*v+w*w), normal}
            }
        }
        if (tx<=ty && tx<=tz) { i+=sx; t=tx; tx+=dx; face=0 }
        else if (ty<=tz) { j+=sy; t=ty; ty+=dy; face=1 }
        else { k+=sz; t=tz; tz+=dz; face=2 }
    }
    return undefined
}
