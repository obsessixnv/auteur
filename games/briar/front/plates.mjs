/** The artist's press. Emit a single transparent atlas, then write the world
 * text which selects each crop and binds it to the live game values.
 */
import { readFileSync } from 'node:fs'
import { wash } from './ink.mjs'
import { Press } from './press.mjs'
import { line } from './letters.mjs'
import { charges, graft, inlay, medallion, mist, scabbard } from './fret.mjs'
import { crest, divider } from './crests.mjs'
import { prompt } from './keys.mjs'
import { printCover } from './cover.mjs'

const job=JSON.parse(readFileSync(0,'utf8'))
const art=new Press(job.draft)
const shroud=art.tile(112,42,(ctx,f,w,h)=>mist(ctx,w,h,.54),{scale:1})

function gauges() {
    const fade=['opacity display']
    function bar(kind,x,y,width,height,mirror) {
        const pad=mirror ? 14 : 4
        const base=art.tile(width+(mirror ? 28 : 20),16,ctx=>scabbard(ctx,width,height/2,mirror))
        const liquid=art.tile(width,height,ctx=>inlay(ctx,kind,width,height))
        const records=mirror ? [...fade,'show locked'] : fade
        art.pin(base,x-pad,y-8,{records})
        art.pin(liquid,x,y-height*.5,{records:[...records,'fill '+kind+' x']})
    }
    bar('life',43,21,112,5,false)
    bar('breath',43,30,92,3,false)
    const guard=art.tile(40,40,medallion,{frames:2})
    art.pin(guard,8,5,{records:[...fade,'frame watch 2']})
    const dose=art.tile(56,14,charges,{frames:15})
    art.pin(dose,42,36,{records:[...fade,'frame ink_charges 15']})
    const jewel=art.tile(18,20,graft,{frames:4})
    art.pin(jewel,100,34,{records:[...fade,'frame ink_graft_a 4']})
    art.pin(jewel,119,34,{records:[...fade,'frame ink_graft_b 4']})

    const names=['The Gate Warden','Orchard Cutter','Avel, Keeper of Names','Wax Sealer',
        'The Miller','The Last Cantor','The Reeve']
    art.pin(shroud,421,5,{width:214,height:34,records:[...fade,'show locked']})
    for(const [i,name] of names.entries()) {
        const type=line(name,11.4,7,'small')
        const width=Math.ceil(type.width)+9
        const tile=art.tile(width,21,ctx=>{
            type.draw(ctx,(width-type.width)*.5,15,0xffefd1)
            ctx.shadow(0x0d0a11,.71,2.84,.32)
            ctx.shadow(0x130e13,1.58,1.28,.6)
        })
        art.pin(tile,528-width*.5,10,{records:[...fade,'show locked '+(i+1)]})
    }
    bar('threat',450,34,156,4,true)
}

function titles(copy) {
    const dim=art.tile(1,1,ctx=>ctx.box(0,0,1,1,0x08070b),{scale:1})
    art.pin(dim,0,0,{width:640,height:360,records:['opacity ink_veil']})
    const rules=[]
    for(const [key,text] of Object.entries(copy)) {
        const id=Number(key), minor=id<=8
        const main=id===12, death=id===11
        const centre=minor ? 69 : main ? 150 : 159
        const records=['show ink_title '+key,'opacity ink_bloom']
        let cap=minor ? 17.8 : main ? 34 : 27
        const style='small', tracking=minor ? 15 : main ? 12 : 13
        const max=minor ? 373 : 513
        const measured=line(text,cap,tracking,style)
        cap*=Math.min(1,max/measured.width)
        const title=line(text,cap,tracking,style)
        const width=Math.ceil(title.width)+16, height=Math.ceil(cap*1.25)+11
        const shade=Math.min(636,width+Math.max(143,width*.55))
        art.pin(shroud,320-shade*.5,centre-(minor ? 39 : 75),
                {width:shade,height:minor ? 82 : 150,records})
        const plate=art.tile(width,height,ctx=>{
            const base=(height+cap*.86)*.5, top=base-cap
            const colours=death ?
                [[0,0xffdab2],[.4,0xf5b782],[.84,0xeb7954],[1,0xbd5030]] :
                [[0,0xffda97],[.3,0xfff8d7],[.52,0xfff0cc],[.88,0xe6c08d],[1,0xc3894e]]
            const foil=wash(colours,top,cap,.023)
            const x=(width-title.width)*.5
            title.draw(ctx,x,base+.69,0x3f1e12)
            title.draw(ctx,x,base,foil)
            ctx.shadow(0x100b0e,.86,2.25,.36)
            ctx.shadow(0x070609,2,1.37,.35)
        })
        art.pin(plate,320-width*.5,centre-height*.5,{records})
        const choice=minor ? 0 : 1
        if(!rules[choice]) rules[choice]=art.tile(240,18,ctx=>divider(ctx,minor))
        art.pin(rules[choice],200,Math.round(centre+cap*.5+(minor ? 1 : 7)),{records})
        if(!minor) {
            const stamp=art.tile(160,40,ctx=>crest(ctx,id))
            art.pin(stamp,240,Math.round(centre-cap*.5-44),{records})
        }
    }
}

function balanced(text,shape) {
    const explicit=text.split('\n').map(s=>s.trim())
    if(explicit.length>2 || explicit.some(s=>!s)) throw new Error('Use one or two lines in caption “'+text+'”')
    if(explicit.length===2 || shape(text).width<465) return explicit
    const words=text.split(/\s+/)
    let pair=[text], penalty=Infinity
    for(let i=1;i<words.length;i++) {
        const left=words.slice(0,i).join(' '), right=words.slice(i).join(' ')
        const a=shape(left).width, b=shape(right).width
        const punctuation=left.match(/[.!?]$/) ? 138 : left.match(/[,;]$/) ? 63 : 0
        const adjacent=/\b(a|the|of|to|in|an|and|my|your|its)$/i.test(left) ? 73 : 0
        const score=Math.abs(a-b)-punctuation+adjacent+Math.max(0,a-479,b-479)*2.5
        if(score<penalty) {pair=[left,right]; penalty=score}
    }
    return pair
}

function captions(copy) {
    for(const [key,text] of Object.entries(copy)) {
        const records=['show ink_line '+key,'opacity ink_voice']
        let cap=10.6
        const shape=s=>line(s,cap,6.45)
        const words=balanced(text,shape)
        const natural=Math.max(...words.map(s=>shape(s).width))
        cap*=Math.min(1,500/natural)
        if(cap<8.75) throw new RangeError('Caption '+key+' is too long to read. Shorten it or split into separate cues.')
        const shaped=words.map(shape), double=words.length===2
        const width=Math.ceil(Math.max(...shaped.map(s=>s.width)))+10
        const height=double ? 38 : 20
        const middle=double ? 289 : 298
        const w=Math.min(636,width+Math.max(144,width*.41)),h=height+33
        art.pin(shroud,320-w*.5,middle-h*.5,{width:w,height:h,records})
        const tile=art.tile(width,height,ctx=>{
            for(const [i,row] of shaped.entries())
                row.draw(ctx,(width-row.width)*.5,14+i*18,0xfff3db)
            ctx.shadow(0x0a070d,.77,2.88,.37)
            ctx.shadow(0x0e0a0c,1.46,1.65,.4)
        },{body:true})
        art.pin(tile,320-width*.5,middle-height*.5,{records})
    }
}

printCover(job.cover,job.name,job.draft)
gauges()
titles(job.titles)
captions(job.lines)
prompt(art,shroud,job.prompts)
const values={
    ink_graft_a:0,ink_graft_b:0,ink_charges:0,ink_veil:0,ink_title:0,ink_bloom:1,
    ink_line:0,ink_voice:1,ink_hint:0,ink_key:0,ink_pair:0,ink_pad:0,ink_cap:0,ink_label:0,ink_zero:0,
}
const records=['world.atlas front.png',...Object.entries(values).map(([k,v])=>'value.'+k+' '+v)]
process.stdout.write([...records,...art.print(job.out)].join('\n')+'\n')
