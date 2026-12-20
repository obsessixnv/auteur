/** The reliquary on the first leaf of the book. Cut at the same scale as
 * the in-game lettering, before any of the castle's assets are available.
 */
import { Ink, bow, clamp, grain, path, ramp, rgba, tau, wash, writeAtlas } from './ink.mjs'
import { line } from './letters.mjs'
import { leaf, nail } from './fret.mjs'

const W=640, H=360, X=468, Y=176
const bone=0xf5dfb1, gold=0xc39357, rust=0x875432, blood=0x9c2026, shadow=0x0a090c
const pi=Math.PI, sin=Math.sin, cos=Math.cos
const point=(a,r)=>[X+cos(a)*r,Y+sin(a)*r]
const series=(n,fn)=>Array.from({length:n+1},(_,i)=>fn(i/n,i))
const edge=(t,w)=>w*Math.pow(Math.max(0,sin(pi*t)),.61)
const rand=(i,j=0)=>.5+grain(i*13.4,j*7.2)
const transform=(x,y,a,s=1)=>([u,v])=>[x+(u*cos(a)-v*sin(a))*s,y+(v*cos(a)+u*sin(a))*s]

function night(ctx) {
    // Mottled ink. Reserve an uninterrupted field for the lettering.
    ctx.box(0,0,W,H,(x,y)=>{
        const r=Math.hypot((x-X)/1.13,y-Y)
        const cloud=sin(x*.037+y*.021)+sin(y*.081+sin(x*.076)*1.6)+sin(x*.089-y*.026)
        const falloff=clamp(1.11-r/245)
        const light=falloff*(.48+.071*cloud+.19*grain(x*.32,y*.32))
        const paper=grain(x*.25,y*.25)+.41*sin(y*1.43+3*cos(.07*x))
        const f=clamp(.25+light+.069*paper+.162*grain(x,y)+.095*cos(y*.026)*cos(x*.021))
        return rgba(ramp([[0,0x030507],[.34,0x0d0e13],[.68,0x2d2323],[1,0x4a2d23]],f))
    })
    for(let i=0;i<1800;i++) {
        const a=tau*rand(i,1), r=rand(i,2)**.6*238
        const [x,y]=point(a,r),size=.08+.64*rand(i,3)**7
        ctx.oval(x,y,size,size*.71,i%6===0?blood:bone,.04+rand(i,4)**3*.42)
    }
}

function seal(ctx) {
    const arc=(r,from,to,w,c,alpha=1)=>ctx.line(bow(X,Y,r,r,from,to,128),w,c,alpha)
    for(const [r,w,c,k] of [[152,.28,rust,.55],[126,.24,bone,.31],[121,.5,rust,.94],
        [119,.72,gold,.57],[108,.45,bone,.65],[105,.29,gold,.7]]) {
        arc(r,-.48*pi,1.48*pi,w,c,k)
    }
    for(let i=0;i<360;i++) {
        const a=i/360*tau
        const d=i%30===0?24:i%5===0?6.2:1.55
        ctx.line([point(a,110),point(a,110+d)],i%5===0?.37:.25,gold,.57)
        if(i%30===0) {
            const [x,y]=point(a,119)
            ctx.poly([[0,-3],[7,0],[0,3],[-7,0]].map(transform(x,y,a)),shadow)
            ctx.line([[0,-3],[7,0],[0,3],[-7,0]].map(transform(x,y,a)),.47,gold,.8,true)
            nail(ctx,x,y,1.23,i%90===0)
        }
        // Hairline rays on the punched backing plate.
        if(i%2===0) {
            ctx.line(series(8,t=>point(a,26+78*t)),t=>edge(t,i%10?.42:.75),gold,.2+.57*rand(i))
        }
    }
    for(let i=0;i<12;i++) {
        const a=tau*i/12
        arc(127,a+.05,a+.47,.34,bone,.5)
        for(let j=0;j<4;j++) {
            const [u,v]=point(a+.221+j*.026,128)
            ctx.oval(u,v,.44,.44,bone,.56)
        }
    }
}

// A long thorn changes direction at each scar. The growth rings follow
// its arc and lift at the point where a spur breaks the bark.
function briar(ctx,curve,width,lit) {
    const nodes=path(curve)[0]
    ctx.shoots.push(...nodes)
    const normal=i=>{
        const p=nodes[Math.max(0,i-1)], q=nodes[Math.min(i+1,nodes.length-1)]
        return Math.atan2(q[1]-p[1],q[0]-p[0])
    }
    const size=t=>width*(1-t)**.81+.16
    ctx.line(nodes,t=>size(t)*1.26,shadow)
    ctx.line(nodes,size,lit?0x49332a:0x261d1e)
    for(let j=0;j<9;j++) {
        const streak=nodes.map(([x,y],i)=>{
            const a=normal(i), z=size(i/(nodes.length-1))*((j-4)*.117+.035*sin(i*1.1+j*.7))
            return [x+sin(a)*z,y-cos(a)*z]
        })
        ctx.line(streak,t=>.12+size(t)*.048,
                 j===8?bone:j%3===0?gold:0x100b0b,lit?.75:.32)
    }
    for(let i=3;i<nodes.length-2;i+=3) {
        const [x,y]=nodes[i],a=normal(i),s=i%2?1:-1
        const r=size(i/(nodes.length-1))
        const q=transform(x,y,a,r)
        const spike=(side,j)=>
            series(13,t=>q([-.13-.38*t-(.36+.63*rand(i,j))*t*t+side*.78*(1-t)**2,
                            s*(.28+1.79*t-.11*(1-t)**2)]))
        const j=i%5
        for(const k of [-1,1]) {
            const side=spike(k,j)
            ctx.poly(side.concat(spike(0,j).reverse()),k===s?(lit?0x966040:0x503428):0x251517)
            ctx.line(side,t=>edge(t,.43),lit?bone:gold,.79)
        }
        ctx.line([q([-.42,-.49]),q([-.18,.3])],.31,shadow)
        if(i%9===0) {
            const end=q([4.2,s*5.4])
            foliage(ctx,[x,y],end,r*.89,lit,s*.65,i)
        }
    }
}

function foliage(ctx,from,to,w,lit,turn,number) {
    const [x,y]=from, dx=to[0]-x,dy=to[1]-y,len=Math.hypot(dx,dy)
    const s=dy/len,c=dx/len
    const d=p=>Math.hypot(p[0]-x,p[1]-y)
    const foot=ctx.shoots.reduce((a,b)=>d(a)<d(b)?a:b)
    if(d(foot)>.5) {
        const stem=[foot,[x-c*1.7,y-s*1.7],[x,y]]
        ctx.line(stem,1.98,shadow)
        ctx.line(stem,1.18,rust)
        ctx.line(stem,t=>.61*(1-t),bone)
    }
    const map=(t,b)=>{
        const breadth=Math.pow(Math.max(0,sin(pi*t)),.72)*(1.23-.43*t)
        const v=w*(b*breadth+turn*sin(pi*t)*(1.33-t))
        return [x+dx*t-v*s,y+dy*t+v*c]
    }
    const axis=series(58,t=>map(t,0))
    for(const sign of [-1,1]) {
        const side=series(58,(t,i)=>map(t,sign*(i%2?.951:1.005)))
        const bright=sign<0
        ctx.poly([...side,...axis.slice().reverse()],lit?(bright?0x8c3227:0x41171f):(bright?0x594532:0x291e1a))
        for(let i=1;i<=53;i++) {
            const t=i/64,d=.132*(1-t*.58)
            const vein=series(8,v=>map(t+d*v+.033*sin(v*pi),sign*v*.95))
            const paint=i%6===0?gold:i%2?shadow:lit?0xd55636:0xad8049
            ctx.line(vein,u=>edge(u,i%6===0?.39:.237),paint,.28+rand(i,number)*.49)
        }
        ctx.line(side,t=>edge(t,.51),bright?bone:gold,bright?.69:.38)
    }
    ctx.line(axis,t=>.77*(1-t)+.1,lit?0xf9bd82:gold)
}

// The reliquary is built up like a copperplate. Each curved cut follows
// the volume. Three gold ribs expose a garnet under the old skin.
function vessel(ctx) {
    const at=(u,v)=>[X+u,Y+v]
    const section=(t,z)=>{
        const h=pi*t
        const belly=1-.52*Math.exp(-((t-.18)**2)/.074)
        const r=59*Math.pow(Math.max(0,sin(h)),.402)*belly
        return at(4*cos(h*1.3)+r*z,-77+151*t+2.7*sin(z*2.7+h*3)*sin(h))
    }
    const contour=series(146,t=>section(t,1)).concat(series(146,t=>section(1-t,-1)))
    ctx.line(contour,3.8,shadow,1,true)
    ctx.poly(contour,0x350e12)
    const lacquer=[[0,0x0b080c],[.18,0x200e11],[.48,0x69151d],
                   [.74,0xa42b24],[.92,0xc45c38],[1,0xf5c387]]
    // Dark inner edge, a reflected red band, then the broad highlight.
    for(let i=0;i<196;i++) {
        const z=2*i/195-1
        const cut=series(57,t=>section(t,z))
        ctx.line(cut,1,(u,v)=>{
            const a=(v-Y+77)/151
            const light=clamp(1.13-1.6*(a-.5)**2-1.28*(z+.37)**2)
            const spec=.27*Math.exp(-((a-.49)**2+(z+.6)**2)/.014)
            const rim=.16+.47*Math.exp(-((z-.89)**2)/.007)
            return rgba(ramp(lacquer,clamp(Math.max(rim,light*.77+spec)+.118*grain(u,v))))
        })
    }
    for(let i=1;i<138;i++) {
        const z=2*i/138-1
        const cut=series(55,t=>section(t,z+.003*sin(t*24+i)))
        ctx.line(cut,t=>edge(t,(i%4?.44:.64)*(.8+.2*sin(t*16+i))),shadow,.46)
    }
    for(let i=0;i<960;i++) {
        const t=rand(i,20), z=rand(i,21)*1.95-.975
        const [x,y]=section(t,z)
        const w=.08+.27*rand(i,11)
        ctx.oval(x,y,w,w*1.48,i%5?gold:shadow,.53)
    }
    ctx.line(contour,.81,bone,.87,true)
    for(const z of [-.76,.71]) {
        const rib=series(84,t=>section(t,z-.13*sin(t*pi*2)))
        ctx.line(rib,t=>edge(t,3.1),shadow)
        ctx.line(rib,t=>edge(t,1.65),gold)
        ctx.line(rib.map(([x,y])=>[x-.31,y]),t=>edge(t,.54),bone)
        for(let i=21;i<74;i+=7) {
            const [x,y]=rib[i], s=Math.sign(z)
            leaf(ctx,x,y,x+s*5.7,y-8.13,1.07,bone,rust,-s*.12)
            nail(ctx,x,y,.96)
        }
    }

    const fold=path('M0 -46 C-5 -12 -39 -1 -26 33 C-21 50 -6 51 0 62 C6 49 24 46 27 26 C34 -1 9 -9 0 -46 Z')[0]
    const rim=s=>fold.map(([u,v])=>at(u*s,v*s+9*(1-s)))
    ctx.line(rim(1),5,shadow,1,true)
    ctx.poly(rim(1),0x140d0e)
    for(const [s,w,ink] of [[1,1.54,bone],[.96,1,gold],[.91,.54,rust],[.84,.49,gold]]) {
        ctx.line(rim(s),w,ink,.96,true)
    }
    for(let i=0;i<2;i++) {
        const s=i?1:-1
        for(let j=0;j<4;j++) {
            const x=X+s*(1.9+j*1.29), y=Y-21+j*5.9
            leaf(ctx,x,y,x+s*(6+j*2.44),y+18-j*.61,1+j*.29,gold,rust,s*.1)
        }
        for(let j=0;j<5;j++) {
            const x=X+s*2.22, y=Y+46-j*4.38
            leaf(ctx,x,y,x+s*(7+j*2.6),y-6.64,1.36,bone,rust,s*.08)
        }
    }
    const gem=path('M0 -15 C-1 -5 -12 3 -12 13 C-12 30 12 30 12 12 C12 3 2 -4 0 -15 Z')[0].map(p=>at(...p))
    ctx.line(gem,3.2,shadow,1,true)
    ctx.poly(gem,(u,v)=>{
        const a=Math.hypot((u-X+6)*1.1,v-Y-7)/23
        return rgba(ramp([[0,0xffd996],[.23,0xeb5128],[.54,0x88121d],[.76,0x4c0a18],[.91,0xf64222],[1.14,0x340a11]],a+.037*grain(u,v)))
    })
    ctx.line(gem,.82,bone,1,true)
    ctx.oval(X-5,Y+6,1.76,3.31,0xffe6ab,.99,.38)
    ctx.oval(X-7,Y+12,.92,.78,bone,.73)
    for(let i=0;i<14;i++) {
        const x=X+(i-7)*1.38, y=Y+70-cos(i)*1.63
        ctx.line([[x,y],[X+(x-X)*.42,Y+78+rand(i)*6]],t=>2*(1-t),i%2?gold:rust)
    }
    for(let i=0;i<4;i++) {
        const [x,y]=at(0,84+i*5)
        nail(ctx,x,y,i===3?2.72:1.11,i===3)
    }
}

function title(ctx,name) {
    const x=172
    const words=name.toUpperCase().split(' ')
    if(words.length!==3) throw new Error('The frontispiece needs three words')
    const [article,first,second]=words
    const print=(text,y,h,tracking,light)=>{
        const word=line(text,h,tracking)
        if(word.width>281) throw new Error('Loading title overruns the book')
        const left=x-word.width*.5
        word.draw(ctx,left+.38,y+1.12,0x050405)
        word.draw(ctx,left,y+.33,rust)
        word.draw(ctx,left,y,light)
    }
    const gilt=y=>wash([[0,0xb08355],[.23,0xffe8bc],[.48,0xf0dcba],[.73,0xdebd91],[1,0xa77749]],y-34,35,.052)
    print(article,113,10,54,gold)
    print(first,161,34,52,gilt(161))
    print(second,205,34,17,gilt(205))
    for(const sign of [-1,1]) {
        const p=(u,v)=>[x+sign*u,v]
        ctx.line([p(29,108),p(72,108)],t=>.67*(1-t),rust)
        ctx.line([p(6,231),p(125,231)],t=>.71*(1-t),gold)
        ctx.line([p(38,233),p(53,233),p(79,233)],t=>edge(t,.45),rust)
        for(let j=0;j<4;j++) {
            const left=8+6*j
            leaf(ctx,...p(left,231),...p(left+15,231+(j%2?1:-1)*(4.2-j*.57)),
                 1.16,gold,rust,sign*.08*(j%2?-1:1))
        }
        for(const i of [25,43,88]) nail(ctx,...p(i,231),i===43?.82:.61)
        ctx.poly([p(0,223.4),p(5,231),p(0,238.6)],gold)
        ctx.poly([p(0,225.2),p(3.21,231),p(0,236.8)],shadow)
    }
    nail(ctx,x,231,2.1,true)
    print("LOADING CASTLE ILEX",275,7.59,28,0xceb492)
}

export function printCover(file,name,draft=false) {
    const scale=draft?2:3
    const ctx=new Ink(W*scale,H*scale,scale,2)
    ctx.shoots=[]
    night(ctx)
    seal(ctx)
    briar(ctx,'M627 391 C571 283 519 372 432 271 C398 230 351 253 344 197 C337 139 404 115 396 81',15,false)
    briar(ctx,'M403 -11 C421 39 333 53 372 119 C392 156 477 109 451 63 C438 40 410 55 411 70',16,false)
    briar(ctx,'M649 204 C564 240 621 110 537 99 C510 94 485 125 502 146',9,false)
    for(const [i,[a,b,w,s]] of [
        [[389,129],[350,69],11,.42],[[441,93],[386,65],10,-.44],
        [[438,84],[456,31],8,.46],[[558,111],[615,127],8,.23],
        [[432,273],[365,287],9,-.31],[[430,270],[445,324],10,.43],
        [[563,323],[613,252],12,.72],[[375,232],[335,170],9,.54],
    ].entries()) foliage(ctx,a,b,w,false,s,i)
    briar(ctx,'M594 -9 C526 18 568 62 495 67 C447 70 481 96 465 113',13,true)
    for(const [i,[a,b,w,s]] of [
        [[533,57],[502,14],11,.42],[[498,66],[441,43],8,-.52],
        [[478,76],[409,103],13,.68],[[475,84],[535,109],13,-.68],
        [[506,66],[570,85],10,.51],[[476,83],[496,39],7,-.38],
    ].entries()) foliage(ctx,a,b,w,i===1||i===3,s,i)
    vessel(ctx)
    briar(ctx,'M560 375 C487 311 602 276 565 222 C535 179 514 254 501 260 C478 270 471 248 481 245',10,true)
    foliage(ctx,[560,218],[620,175],11,true,.61,33)
    foliage(ctx,[567,271],[537,220],8,false,-.75,41)
    foliage(ctx,[532,225],[511,302],12,true,-.48,25)
    title(ctx,name)
    writeAtlas(file,W*scale,H*scale,ctx.finish())
}
