/** Plan the plate before rasterising it. A contiguous strip is a single
 * packing unit, and may also be reused as smaller contiguous sub-strips.
 */
import { Ink, writeAtlas } from './ink.mjs'

const side=4096, limit=8_388_608, margin=2
const first=7000, last=7799
const number=n=>String(Math.round(n*1000)/1000)

function arrange(tiles,density,draft) {
    const strips=tiles.map(tile=>{
        const scale=tile.scale || (tile.body ? density : draft ? 2 : 3)
        const pw=Math.ceil(scale*tile.width), ph=Math.ceil(scale*tile.height)
        return {tile,scale,pw,ph,w:pw*tile.frames+2*margin,h:ph+2*margin}
    }).sort((a,b)=>b.h-a.h || b.w-a.w)
    const minimum=Math.max(...strips.map(x=>x.w))
    const lowerBound=strips.reduce((v,s)=>v+s.w*s.h,0)
    if(lowerBound>limit) return null
    let best=null, area=limit+1
    // Try several shelf widths. Multiple columns let short labels share
    // spare space on the rows occupied by titles and two-line subtitles.
    for(let width=64*Math.ceil(minimum/64);width<=side;width+=64) {
        const rows=[], plan=[]
        let bottom=0, right=0
        for(const strip of strips) {
            let at=null
            for(const r of rows) {
                if(r.x+strip.w>width) continue
                if(!at || r.h<at.h || (r.h===at.h && at.x<r.x)) at=r
            }
            if(!at) {
                at={x:0,y:bottom,h:strip.h}
                rows.push(at)
                bottom+=strip.h
                if(bottom>side) break
            }
            plan.push({...strip,x:at.x+margin,y:at.y+margin})
            at.x+=strip.w
            right=Math.max(right,at.x)
        }
        if(bottom<=side && right*bottom<area) {
            area=right*bottom
            best={w:right,h:bottom,plan}
        }
    }
    return best
}

export class Press {
    constructor(draft) {
        this.draft=draft
        this.tiles=[]
        this.views=[]
    }
    tile(width,height,draw,{frames=1,body=false,scale=0}={}) {
        const tile={width,height,draw,frames,body,scale}
        this.tiles.push(tile)
        return tile
    }
    pin(tile,x,y,options={}) {
        const {width=tile.width,height=tile.height,frame=0,records=[]}=options
        if(x<0 || y<0 || x+width>640 || y+height>360)
            throw new RangeError('Panel outside the screen '+[x,y,width,height].join(' '))
        const id=first+this.views.length
        if(id>last) throw new RangeError('Out of panel IDs. Shorten the line and prompt lists.')
        const rect=[x,y,width,height].map(number).join(' ')
        this.views.push(()=>{
            const {left,top,pw,ph}=tile
            const crop=[left+pw*frame,top,pw,ph].join(' ')
            return ['panel '+rect,'crop '+crop,...records].map(row=>id+'.'+row)
        })
    }
    print(out) {
        const densities=this.draft?[2]:[3,2.75,2.5,2.25,2]
        let pack
        for(const density of densities) {
            pack=arrange(this.tiles,density,this.draft)
            if(pack) break
        }
        if(!pack) throw new RangeError(
            'The front atlas cannot fit this copy at 720p. Shorten captions or omit unused entries.')
        const {w,h,plan}=pack, atlas=Buffer.alloc(w*h*4)
        for(const {tile,pw,ph,x,y,scale} of plan) {
            Object.assign(tile,{pw,ph,left:x,top:y})
            for(let f=0;f<tile.frames;f++) {
                const ctx=new Ink(pw,ph,scale,this.draft ? 2 : 3)
                tile.draw(ctx,f,tile.width,tile.height)
                const pixels=ctx.finish(), stride=pw*4
                for(let j=0;j<ph;j++) {
                    const offset=((y+j)*w+x+f*pw)*4
                    pixels.copy(atlas,offset,j*stride,(j+1)*stride)
                }
            }
        }
        writeAtlas(out,w,h,atlas)
        return this.views.flatMap(fn=>fn())
    }
}
