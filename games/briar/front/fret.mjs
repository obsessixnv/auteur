/** Chased brass, enamel and fruit. A leaf is specified by its stem and tip.
 * All motifs are constructed here in the same logical units as the lettering.
 */
import { bow, clamp, grain, mix, path, ramp, rgba, tau, tone, wash } from './ink.mjs'

const brass=[[0,0x765030],[.14,0xffedb5],[.32,0xc09759],[.5,0x8c6437],
             [.72,0xedc689],[.85,0xf6d997],[1,0x89532a]]
const silver=[[0,0xd7e3ed],[.13,0xfffee1],[.3,0xe6d6ad],[.54,0x95acb4],[1,0xe5f0f7]]
const hull=[[0,0x130e13],[.23,0x343338],[.56,0x181519],[1,0x2d1f1b]]
const seed=[[0,0xffe6c6],[.21,0xffae6c],[.5,0xe73221],[.72,0x941117],[1,0x320912]]

export const gild=(y,h)=>wash(brass,y,h,.025,.002)
const cold=(y,h)=>wash(silver,y,h,.03)
const facet=(x,y,w,h)=>[[x-w,y],[x,y-h],[x+w,y],[x,y+h]]
const anodized=(x,y,r,palette)=> (u,v)=>
    rgba(ramp(palette,Math.hypot(u-x+r*.26,v-y+r*.34)/(r*1.35)+grain(u,v)*.06))

export function nail(ctx,x,y,r,gem=false) {
    ctx.oval(x,y+.22*r,r*1.29,r*1.25,0x0d080a)
    ctx.oval(x,y,r,r,gem ? gild(y-r,2*r) : 0x834e29)
    if(gem) ctx.oval(x,y,.76*r,.76*r,anodized(x,y,r,seed))
    else ctx.oval(x,y-r*.21,r*.79,r*.76,gild(y-r,2*r))
    ctx.oval(x-.28*r,y-.38*r,r*.37,r*.29,0xfffbc7,.94,-.4)
}

export function leaf(ctx,x,y,u,v,r=1.4,bright=0xffe7a6,dark=0xb48447,tilt=.1) {
    const dx=u-x, dy=v-y, length=Math.hypot(dx,dy), c=dx/length,s=dy/length
    const map=(t,b)=>[x+t*dx-s*(r*b+tilt*length*t*(1-t)*4),
                      y+t*dy+c*(r*b+tilt*length*t*(1-t)*4)]
    const n=14
    const edge=(side)=>Array.from({length:n+1},(_,i)=>{
        const t=i/n
        return map(t,side*(3.52*t*(1-t)**1.17)*(1.37-.52*t))
    })
    ctx.poly(edge(-1).concat(edge(0).reverse()),bright)
    ctx.poly(edge(1).concat(edge(0).reverse()),dark)
    if(length<4) return
    const vein=edge(0)
    ctx.line(vein,t=>r*(.18*(1-t)+.025),0x6a4622,.84)
    if(length<7) return
    for(const i of [3,6,9]) {
        for(const sign of [-1,1]) {
            ctx.line([vein[i],map((i+2)/n,sign*(1-i*.035))],
                     t=>r*.083*(1-.82*t),sign>0 ? bright : dark,.82)
        }
    }
}

export function fruit(ctx,x,y,h,red=false) {
    // Stem at (x,y). The wider lobe hangs off axis toward the cut.
    const s=h/100
    const curve=d=>path(d)[0].map(([u,v])=>[x+u*s,y+v*s])
    const body=curve('M0 0 C12 0 12 23 21 38 C28 51 41 59 38 78 C34 106 -32 109 -36 79 C-40 58 -24 54 -19 37 C-11 13 -13 1 0 0 Z')
    const edge=red ? 0x480d0f : 0x573319
    ctx.line(body,.074*h,edge,1,true)
    const field=red ? [[0,0xffb378],[.2,0xf97147],[.46,0xca2a21],[.76,0x8e1220],[1,0x550f13]]
        : [[0,0xfffada],[.22,0xffedb0],[.5,0xe2bf78],[.8,0xbd8848],[1,0x7d4725]]
    ctx.poly(body,anodized(x,y+.6*h,.48*h,field))
    ctx.line(body,.032*h,red ? 0xffc073 : 0xffdd94,.95,true)
    ctx.line(curve('M-3 5 C-9 37 -31 51 -28 74'),t=>h*.08*Math.sin(t*Math.PI),0xfff7cc,.88)
    ctx.line(curve('M6 22 C9 52 24 74 9 95'),t=>h*.042*Math.sin(t*Math.PI),edge,.51)
    ctx.line(curve('M17 49 Q44 84 1 97'),t=>h*.055*Math.sin(t*Math.PI),red ? 0xff6742 : 0xffdd94,.73)
    ctx.oval(x-.192*h,y+.51*h,.04*h,.073*h,0xfffadc,.91,.39)
    ctx.poly(curve('M-8 94 L-3 94 L0 88 L6 92 L11 92 L4 99 L-4 100 Z'),edge,.93)
}

export function sprout(ctx,x,y,h,coldLight=false) {
    const light=coldLight ? 0xfffee5 : 0xffdf8d, shade=coldLight ? 0xc3cfbf : 0xb78247
    ctx.line([[x,y+.16*h],[x-.03*h,y-.11*h],[x+.074*h,y-.51*h]],
             t=>h*mix(.112,.04,t),light)
    leaf(ctx,x,y-.1*h,x-.91*h,y-.46*h,.161*h,light,shade,.13)
    leaf(ctx,x,y-.15*h,x+.89*h,y-.64*h,.173*h,light,shade,-.05)
    leaf(ctx,x+.012*h,y-.28*h,x+.09*h,y-h,.147*h,light,shade,.075)
}

export function medallion(ctx,guard) {
    const x=20, y=20
    const metal=guard ? cold(5,30) : gild(4,32)
    const pale=guard ? 0xfffee7 : 0xffdf9a
    const metalEdge=guard ? 0xcad3cf : 0xb7854b
    // Eight forged flanges extend from the cast rim. The top and bottom
    // straps are pierced to echo the ring pommel of the Grafter's sword.
    for(const i of [0,1,2,3,4,5,6,7]) {
        const a=tau*i/8, c=Math.cos(a),s=Math.sin(a)
        const p=(u,v)=>[x+c*u-s*v,y+c*v+s*u]
        const length=i%2 ? 15.26 : 17.62
        const lobe=[p(12,-2.61),p(length-.6,-.84),p(length,0),p(length-.6,.84),p(12,2.61)]
        ctx.line(lobe,1.08,0x140e12,1,true)
        ctx.poly(lobe,metal)
        ctx.poly([p(12,2.61),p(length,0),p(12,0)],0x57371d,.65)
        if(i%2===0) ctx.oval(...p(15.54,0),.66,.66,0x140f14)
    }
    ctx.oval(x,y,14.66,14.66,0x100c0f)
    ctx.ring(x,y,13.56,1.26,metal)
    ctx.ring(x,y,14.12,.28,pale,.82)
    ctx.ring(x,y,11.02,.52,metalEdge)
    for(let i=0;i<32;i++) {
        const a=tau*i/32
        const p=r=>[x+r*Math.cos(a),y+r*Math.sin(a)]
        if(i%4===0) nail(ctx,...p(12.1),.7)
        else ctx.line([p(11.57),p(12.54)],.31,metal)
    }
    const lacquer=guard ?
        [[0,0x7f7253],[.3,0x344953],[.7,0x162734],[1,0x0c101b]] :
        [[0,0x762122],[.32,0x4d1117],[.78,0x24101a],[1,0x0f0b0c]]
    ctx.oval(x,y,10.48,10.48,anodized(x,y,10.6,lacquer))
    for(const side of [-1,1]) {
        const stem=bow(x,y,8.85,8.96,Math.PI*.5-side*.21,Math.PI*.5-side*1.87)
        ctx.line(stem,t=>.5-.25*t,metal)
        for(const i of [6,12,18]) {
            const [u,v]=stem[i], [a,b]=stem[i+4]
            leaf(ctx,u,v,a-side*1.47,b-.54,.55,pale,metalEdge)
        }
    }
    if(guard) {
        const shield=path('M20 10 Q22 13 28 13 C28 22 26.4 25.5 20 30 C13.6 25.5 12 22 12 13 Q17 13 20 10 Z')[0]
        ctx.line(shield,2,0x141722,1,true)
        ctx.poly(shield,cold(13,16))
        ctx.ink('M20 11 Q23 13 27 13 C27 21 25.4 25.3 20 29 Z',0x7197a8,.79)
        ctx.line(shield,.84,pale,1,true)
        ctx.ink('M20 12 Q22 14.6 26.4 14.6 C26.4 20 25.1 24.9 20 27.7 C14.9 24.9 13.6 20 13.6 14.6 Q18 14.6 20 12 Z',
                0x162537)
        sprout(ctx,x,y-.53,5.25,true)
        fruit(ctx,x,y-.5,6.45)
        for(const r of [12,14]) ctx.ring(x,y,r,.55,0xfffac3,.77)
    } else {
        sprout(ctx,x,y-3.54,7.56)
        fruit(ctx,x,y-3.02,10.88)
    }
    ctx.line(bow(x,y,13.83,13.83,3.54,4.62),t=>.8*Math.sin(Math.PI*t),0xfffce4,.96)
    ctx.shadow(0x08070b,.91,1.95,.58)
}

function spear(x,y,w,h,tip,mirror) {
    const shape=[[x,y-h],[x+w,y-h],[x+w+tip,y],[x+w,y+h],[x,y+h]]
    if(mirror) shape.push([x-tip,y])
    return shape
}

export function scabbard(ctx,w,h,mirror) {
    const x=mirror ? 14 : 4, reach=8.1, y=8
    const metal=gild(y-h-2,2*h+4)
    const outer=spear(x-1,y,w+2,h+1.93,reach,mirror)
    ctx.line(outer,1.13,0x0e0b0e,1,true)
    ctx.poly(outer,metal)
    const inner=spear(x-.81,y,w+1.62,h+1,reach-2,mirror)
    ctx.line(inner,.6,0x191016,1,true)
    ctx.poly(inner,wash(hull,y-h-1,2*h+2))
    ctx.poly(spear(x,y,w,h,Math.min(1.63,h*.67),mirror),0x140d11)
    ctx.box(x,y+h+.46,w,.31,0xc09756,.69)
    // An angled thread of light catches the rolled edge. Engraved stops
    // interrupt it at the quarter points without covering either gauge.
    ctx.line([[x+2,y-h-1.6],[x+w-1,y-h-1.6]],.31,0xffedc3,.84)
    for(const t of mirror ? [.25,.5,.75] : [.25,.5,.75,.9]) {
        const u=x+w*t, v=y-h-1.53
        ctx.poly(facet(u,v-.07,2.15,1.02),0x171217)
        ctx.poly(facet(u,v-.09,1.76,.81),metal)
        ctx.box(u-.56,v-.3,1.16,.22,0xffedb5)
    }
    for(const sign of mirror ? [1,-1] : [1]) {
        const q=sign>0 ? x+w : x
        const a=q+sign*3.48
        ctx.poly(facet(a,y,3.44,h+.71),metal)
        ctx.poly(facet(a,y,2.63,h),0x1a1618)
        nail(ctx,a,y,.95)
        ctx.line([[q+sign*7,y],[q+sign*12.79,y]],t=>.77*(1-t),0xffdb91)
        if(!mirror) {
            leaf(ctx,q+4.75,y-2,q+12.09,y-3.45,.59,0xffdc87,0x916032,.12)
            ctx.line([[q+7,y-1.16],[q+10.2,y-2.67]],t=>.57-.4*t,0xddb46e)
        }
    }
    ctx.shadow(0x08070a,1.03,1.65,.42)
}

const bars={
    life:[[0,0x8d1b19],[.13,0xff7861],[.24,0xf04e3c],[.43,0xc62b2a],
          [.73,0x9f151f],[.89,0x801424],[1,0xe7463b]],
    breath:[[0,0x5d9177],[.21,0xb6efbc],[.39,0x82c9a4],[.8,0x38776a],[1,0x76bd8a]],
    threat:[[0,0x8f4b24],[.24,0xffdda9],[.35,0xefaf7d],[.59,0xdb745a],
            [.84,0xa84434],[1,0xce8551]],
}

export function inlay(ctx,kind,w,h) {
    ctx.box(0,0,w,h,(x,y)=>{
        const patina=.032*grain(x,y)+.015*Math.sin(x*1.74+y*1.37)
        const k=.061*Math.cos(x*.21)+.014*Math.sin(x*1.82)+.098*grain(x,y)
        return rgba(tone(ramp(bars[kind],y/h+patina),0xffce88,k))
    })
    ctx.line([[0,.35],[w,.35]],.25,0xffedbf,.58)
}

export function charges(ctx,frame) {
    const total=frame<4 ? 3 : frame<9 ? 4 : 5
    const count=frame-(total===3 ? 0 : total===4 ? 4 : 9)
    ctx.line([[5,7],[7+11*(total-1),7]],.86,0xb88245)
    for(let i=0;i<total;i++) {
        const x=6+11*i,y=7, full=i<count
        const hull=path('M0 -4.42 Q.4 -2.52 2.56 -.14 C4.52 2.91 1.91 4.2 0 4.2 C-1.94 4.2 -4.23 2.68 -2.79 -.12 Q-.88 -2.18 0 -4.42 Z')[0]
            .map(([u,v])=>[x+u,y+v])
        ctx.line(hull,2.34,0x120e0f,1,true)
        ctx.poly(hull,full ? anodized(x,y+1.15,3.41,seed) : 0x201c20)
        ctx.line(hull,.66,full ? 0xffd484 : 0x977044,1,true)
        if(full) ctx.oval(x-1.22,y,.48,1.18,0xffd19a,.96,.43)
        else ctx.line(bow(x,y+1.4,2,1.57,.47,1.9),.48,0xb88e55)
    }
    ctx.shadow(0x090708,.74,2,.48)
}

export function graft(ctx,state) {
    const x=9,y=10
    const metal=state===1 ? cold(4,11) : gild(4,11)
    const outline=path('M9 3.45 Q9.5 6 13.54 7.4 L16.3 10 L13.56 12.62 Q9.87 13.41 9 16.56 Q8.1 13.9 4.46 12.6 L1.7 10 L4.46 7.4 Q8.44 5.86 9 3.45 Z')[0]
    ctx.line(outline,1.7,0x110e12,1,true)
    ctx.poly(outline,0x1b1416)
    ctx.line(outline,.73,state ? metal : 0x9c7d4c,1,true)
    ctx.line([[.7,10],[4.4,10]],t=>1.35*t,metal)
    ctx.line([[13.6,10],[17.3,10]],t=>1.35*(1-t),metal)
    if(state===0) {
        ctx.poly(facet(x,y,1.78,2.46),0x937751)
        ctx.poly(facet(x,y,1.05,1.64),0x261d1e)
    } else if(state===1) {
        const point=path('M6.18 11 L9.22 4.57 L14.51 .62 L11.41 10 L8 12.28 Z')[0]
        ctx.line(point,1.23,0x211522,1,true)
        ctx.poly(point,0xfffeea)
        ctx.poly([[14.51,.62],[11.41,10],[8,12.28],[7.35,11.8]],0x93bdcb)
        ctx.line([[5.23,15.46],[7.51,11.04]],1.61,0xffdc7b)
        ctx.line([[4.31,9.3],[10.27,12.56]],1.15,0xffea9f)
        nail(ctx,5.2,15.44,1.06)
    } else if(state===3) {
        ctx.oval(x,y-.8,4,4,0x263f36)
        ctx.line([[x,y+4.42],[x,y-1.6]],t=>.75+.47*t,0xfff6c4)
        sprout(ctx,x,y+.82,7.83,true)
        nail(ctx,x,y+2.18,1.08)
    } else {
        sprout(ctx,x,y-2.74,5.49)
        fruit(ctx,x,y-2.5,7.86,true)
    }
    ctx.shadow(0x090708,.78,1.8,.47)
}

export function mist(ctx,w,h,strength,colour=0x0d0911) {
    // A soft ink wash shared across all caption widths.
    ctx.box(0,0,w,h,(x,y)=>{
        const u=Math.abs(2*x/w-1), v=Math.abs(2*y/h-1)
        const a=clamp(1-u**6-v**2)
        return rgba(colour,strength*a*a*(3-2*a))
    })
}
