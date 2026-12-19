/** The title plates pair the same graft with four different cuts.
 * The name of a room carries only the small divider beneath it.
 */
import { bow, path, tau, wash } from './ink.mjs'
import { fruit, gild, leaf, nail, sprout } from './fret.mjs'

const pale=0xffefbb, shadow=0x9d713b, cut=0xd44c30

function point(ctx,x,y,w,h,light=pale,dark=shadow) {
    ctx.poly([[x-w,y],[x,y-h],[x+w,y],[x,y+h]],dark)
    ctx.poly([[x-w,y],[x,y-h],[x+w,y]],light)
}

function blossom(ctx,x,y,r) {
    for(let i=0;i<5;i++) {
        const a=tau*i/5-.48,c=Math.cos(a),s=Math.sin(a)
        const u=x+r*c*.53, v=y+r*s*.53
        ctx.oval(u,v,.56*r,.37*r,0xc3b194,1,a)
        ctx.oval(u-r*.036,v-r*.07,.51*r,.33*r,0xfff6d9,1,a)
        ctx.line([[x,y],[x+r*c*.76,y+r*s*.76]],t=>.12*(1-t)*r,0xbb956c,.84)
    }
    nail(ctx,x,y,.35*r)
}

function sprig(ctx,x,y,side,kind) {
    // The branch carries the weight close to the graft.
    const stroke=(d,w,paint)=>{
        for(const arc of path(d)) ctx.line(arc.map(([u,v])=>[x+side*u,y+v]),w,paint)
    }
    const bled=kind===11
    const light=bled ? 0xc98e66 : pale, shade=bled ? 0x753827 : shadow
    const warm=wash([[0,light],[.59,shade],[1,light]],y-11,13,.025)
    stroke('M1 0 C11 1 11 -9 24 -7 C38 -5 43 -2 58 -12',
           t=>1.15*(1-t)+.1,warm)
    stroke('M14 -5 Q23 -8 28 -18 M34 -5 Q49 3 62 -2',t=>.8-.69*t,light)
    stroke('M25 -7 C33 -6 33 -13 40 -17 M12 -3 Q19 .7 27 1',t=>.76*(1-t),warm)
    if(kind===9 || kind===12) {
        for(const [u,v,a,b,r] of [
            [8,-1,15,-13,1.48],[15,-5,20,-13,1.22],[21,-8,19,-18,1.47],
            [25,-13,34,-16,1.33],[29,-7,31,-13,.8],[32,-9,41,-10,1.11],
            [39,-6,50,-13,1.36],[42,-2,49,-6,.97],[53,-9,63,-7,1.17],
            [59,-2,68,-5,.93],[17,-3,26,-2,.85],[35,-5,42,1,.91]
        ]) leaf(ctx,x+side*u,y+v,x+side*a,y+b,r,light,shade,side*.082)
        if(kind===9) {
            for(const [u,v,r] of [[15,-11,2.77],[28,-18,3.55],[40,-17,2.44],[34,-5,2.25],[51,-8,1.4]])
                blossom(ctx,x+side*u,y+v,r)
        } else {
            stroke('M22 -10 Q26 -10 26 -6 M40 -6 Q44 -6 44 -1',.47,light)
            fruit(ctx,x+side*25,y-6,9,true)
            fruit(ctx,x+side*44,y-1,5.1)
            nail(ctx,x+side*28,y-18,1.26)
            nail(ctx,x+side*40,y-17,.88)
        }
    } else {
        for(const [u,v,a,b,r] of [
            [7,-.9,10,-8,.9],[20,-8,19,-15,1],[25,-13,30,-15,.77],
            [33,-10,39,-10,.9],[44,-6,48,-11,.87],[54,-1,59,1,.72]
        ]) ctx.poly([[x+side*(u-r),y+v],[x+side*a,y+b],[x+side*(u+r),y+v]],light)
        if(bled) {
            for(const [u,v] of [[10,-9],[28,-18],[40,-17],[29,-3],[50,-5]])
                ctx.oval(x+side*u,y+v,.62,.48,cut)
            leaf(ctx,x+side*16,y-3,x+side*22,y+3,.94,0xeca675,0x932613)
        } else {
            for(const [u,v] of [[10,-8],[28,-18],[40,-17],[48,-11],[58,-12]])
                nail(ctx,x+side*u,y+v,.95,true)
            for(const [u,v,a,b] of [[11,-3,14,-16],[24,-9,18,-22],[33,-10,41,-20],[41,-5,54,-13]]) {
                ctx.line([[x+side*u,y+v],[x+side*a,y+b]],t=>1.32*(1-t),pale)
                point(ctx,x+side*a,y+b,.97,2.3)
            }
        }
    }
}

export function crest(ctx,kind) {
    const x=80,y=29
    for(const side of [-1,1]) {
        sprig(ctx,x,y,side,kind)
        ctx.line([[x+side*52,y+4],[x+side*76,y+4]],t=>.51*Math.sin(t*Math.PI),pale,.8)
        nail(ctx,x+side*62,y+4,.62)
    }
    if(kind===11) {
        // The severed stalk carries a single drop.
        ctx.ink('M77 28 Q80 20 76 16 L79 17 L81 14 L82 19 Q82 23 81 29 Z',gild(14,15))
        ctx.ink('M77 12 L74 6 L81 5 L82 10 L80 9 Z',gild(4,9))
        ctx.ink('M80 28 Q85 34 80 38 Q75 35 80 28 Z',0xd44228)
        ctx.oval(79.1,33,.43,1.14,0xffc880,.85,.25)
    } else {
        const metal=gild(5,30)
        for(const side of [-1,1]) {
            const arc=bow(x,19,10.05,13,Math.PI*.5-side*.16,Math.PI*.5-side*2.85)
            ctx.line(arc,t=>.84-.55*t,metal)
            for(const i of [3,6,9,13,18,23]) {
                const [u,v]=arc[i]
                nail(ctx,u,v,i%3 ? .44 : .76)
            }
        }
        if(kind===10) {
            ctx.ink('M72 22 L68 9 L74 16 L73 6 L78 14 L80 3 L82 14 L87 6 L86 16 L92 9 L88 22 Z',
                    gild(8,15))
            ctx.ink('M74 19 L72 14 L76 18 L76 13 L80 19 L84 13 L84 18 L88 14 L86 19 Z',0x34212a)
            for(const u of [-6,-3,0,3,6]) nail(ctx,x+u,20.56,1-Math.abs(u)*.046,u===0)
            point(ctx,x,25,2.38,4)
        } else if(kind===9) {
            sprout(ctx,x,20,13)
            blossom(ctx,x,22,6.46)
        } else {
            sprout(ctx,x,16.75,11.21)
            fruit(ctx,x,17,12.68,true)
        }
        point(ctx,x,33,1.54,3.6)
    }
    ctx.shadow(0x0c090c,.73,1.9,.54)
    ctx.shadow(0x0e0a0c,1.85,.94)
}

export function divider(ctx,minor) {
    const x=120,y=9
    for(const s of [-1,1]) {
        ctx.line([[x+s*3,y],[x+s*116,y]],t=>(minor ? .59 : .83)*(1-t**1.65),gild(8,2))
        ctx.line([[x+s*30,y+1.31],[x+s*85,y+1.31]],t=>.4*Math.sin(t*Math.PI),shadow)
        leaf(ctx,x+s*4,y,x+s*17,y-4,1.11,pale,shadow,s*.11)
        leaf(ctx,x+s*10,y,x+s*24,y+3,.87,pale,shadow,s*-.07)
        point(ctx,x+s*32,y,2.39,1)
        nail(ctx,x+s*40,y,.52)
        nail(ctx,x+s*91,y,.54)
        if(!minor) {
            leaf(ctx,x+s*30,y,x+s*19,y-2.5,.71,pale,shadow)
            point(ctx,x+s*55,y+1.23,1.4,.74)
            leaf(ctx,x+s*55,y+1.23,x+s*66,y+3.46,.63,pale,shadow)
        }
    }
    if(minor) {
        sprout(ctx,x,9,6.38)
        nail(ctx,x,y+1.61,1.91,true)
        point(ctx,x,y+4.04,1.04,1.87)
    } else {
        point(ctx,x,y,4.35,6.93)
        ctx.poly([[x-3,y],[x,y-4.8],[x+3,y],[x,y+4.8]],0x251916)
        nail(ctx,x,y,1.95,true)
    }
    ctx.shadow(0x0b080c,.83,1.8,.5)
}
