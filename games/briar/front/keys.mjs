import { wash } from './ink.mjs'
import { gild } from './fret.mjs'
import { line } from './letters.mjs'

const caps=['E','X','V','LT','H','B','Enter','Start','←','←','→','→']

function directional(ctx,sign) {
    for(let i=0;i<4;i++) {
        const a=i*Math.PI*.5,c=Math.cos(a),s=Math.sin(a)
        const at=(u,v)=>[22+c*u-s*v,13+c*v+s*u]
        const lit=sign===1 ? i===0 : i===2
        ctx.poly([at(.92,0),at(3,-2.14),at(6.76,-2.14),at(6.76,2.14),at(3,2.14)],
                 lit ? 0xfff2c8 : 0x716955)
    }
}

export function button(ctx,index) {
    const pad=index%2===1, long=index===6 || index===7
    const round=pad && !long && index!==3
    const x=22,y=13,w=long ? 19 : index===3 ? 12 : 9,h=8.39
    const perimeter=(d)=>[
        [x-w+d+2.12,y-h+d],[x+w-d-2.12,y-h+d],[x+w-d,y-h+d+2.12],[x+w-d,y+h-d-2.12],
        [x+w-d-2.12,y+h-d],[x-w+d+2.12,y+h-d],[x-w+d,y+h-d-2.12],[x-w+d,y-h+d+2.12],
    ]
    const outer=round ? 9.91 : h
    const edge=gild(y-outer,2*outer)
    const iron=wash([[0,0x463d37],[.26,0x292426],[.8,0x171418],[1,0x251d1e]],y-h,2*h,.025)
    if(round) {
        ctx.oval(x,y,10.43,10.43,0x100d0e)
        ctx.ring(x,y,9.34,.9,edge)
        ctx.oval(x,y,8.48,8.48,iron)
        ctx.ring(x,y,8.11,.25,0xf6d995,.53)
    } else {
        ctx.line(perimeter(-.15),1.96,0x100d10,1,true)
        ctx.poly(perimeter(0),iron)
        ctx.line(perimeter(0),.78,edge,1,true)
        ctx.line(perimeter(.88),.28,0xf5d991,.61,true)
    }
    if(index>=8 && pad) {
        directional(ctx,index>9 ? 1 : -1)
    } else {
        const cap=long ? 7.57 : index>=8 ? 12 : 9.52
        const letter=line(caps[index],cap,5,long ? 'small' : 'body')
        letter.draw(ctx,x-letter.width*.5,y+cap*(long ? .42 : index>=8 ? .445 : .5),0xfff3ca)
    }
    ctx.shadow(0x0b080c,.94,2,.56)
}

export function prompt(press,shroud,copy) {
    const keys=press.tile(44,26,button,{frames:12})
    const labels={}
    const add=(id,text)=>{
        const natural=line(text,10.4,8,'small')
        const title=natural.width<=300 ? natural : line(text,10.4*300/natural.width,8,'small')
        const width=Math.ceil(title.width)+8
        const tile=press.tile(width,20,ctx=>{
            title.draw(ctx,(width-title.width)*.5,14.48,0xffedcc)
            ctx.shadow(0x110b0d,.75,2.8,.37)
            ctx.shadow(0x0e0a0c,1.45,1.56,.42)
        })
        labels[id]={tile,width:title.width}
    }
    for(const [i,t] of ['Use','Parry','Heal','Skip','Retry','Bind reach','Bind healing'].entries()) add(-i-1,t)
    for(const [id,t] of Object.entries(copy)) add(Number(id),t)
    const middle=330
    function group(info,centre,records,pair=0) {
        const {tile,width}=info
        const left=centre-width*.5-13
        const frame=pair ? (pair===6 ? 8 : 10) : 0
        const live=pair ? 'frame ink_pad 2' : 'frame ink_key 12'
        press.pin(keys,left-12,middle-13,{frame,records:[...records,live,'offset ink_cap ink_zero']})
        press.pin(tile,left+22,middle-10,{records:[...records,'offset ink_label ink_zero']})
    }
    function wash(width,records) {
        press.pin(shroud,320-width*.5,middle-20,{width,height:40,records})
    }
    for(const [id,info] of Object.entries(labels)) {
        const records=['show ink_hint '+id]
        wash(info.width+116,records)
        group(info,320,records)
    }
    function choice(number,left,right) {
        const records=['show ink_pair '+number]
        const length=left.width+right.width+88
        wash(length+114,records)
        group(left,320-(length-left.width-26)*.5,records,6)
        group(right,320+(length-right.width-26)*.5,records,7)
    }
    choice(1,labels[-6],labels[-7])
    add(-8,'Sever the cord')
    add(-9,'Accept the crown')
    choice(2,labels[-8],labels[-9])
}
