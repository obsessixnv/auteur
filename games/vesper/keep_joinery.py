"""Lime plaster, exposed lath, oak and oily slate for the foundry streets."""
from math import cos, floor, sin, tau
from pathlib import Path
from random import Random

from workshop import art
from keep_surface import maps, noise


FACINGS=('lime','ochre','cinnabar','grey','blue')
WOOD=('oak','ash','pitch','boards','door')
PANES=('amber','moon','red','black','ember')
TILES=FACINGS+WOOD+('slate','tiles','ashlar','soot','stone')+PANES+(
    'gold','iron','lead','rust','ivory')
SHADES={'lime':'c3b292','ochre':'b08254','cinnabar':'975448','grey':'827a73',
        'blue':'777e7a','oak':'62412f','ash':'835d44','pitch':'382929',
        'boards':'604438','door':'754536','slate':'41454e','tiles':'824739',
        'ashlar':'746759','soot':'524542','stone':'aa997e','amber':'edac58',
        'moon':'729cba','red':'da5331','black':'19151c','ember':'ffb752',
        'gold':'cc9249','iron':'504b50','lead':'747571','rust':'945336','ivory':'d8c8a9'}


def atlas(n):
    rng=Random(72351)
    base={k:bytes.fromhex(v) for k,v in SHADES.items()}
    for i,(a,b,c,d) in enumerate(noise(rng,5*n)):
        xx,yy=i%(n*5),i//(n*5)
        x,y=xx%n,yy%n
        u,v=(x+.5)/n,(y+.5)/n
        edge=min(u,v,1-u,1-v)
        name=TILES[(yy//n)*5+xx//n]
        fine=rng.uniform(-1,1)
        wear=.49*a+.36*b+.17*c+.098*d
        soot=max(0,.8*wear+.31*c+.54*(v-.5))
        shadow=max(0,1-9*edge)
        h=.233*c+.129*d+.073*fine+.31*b
        tint=a*11+b*17+c*10+d*9+fine*6-38*soot
        metal=mask=0
        rough=157+21*c-89*soot
        r,g,z=base[name]
        if name in FACINGS:
            scar=.71*wear+.3*c+.28*d+.46*shadow-.11*v
            wet=.5+.5*cos(31*u+1.3*a+.16*c)
            tint -= 39*shadow+16*wet**4*(1-v)
            damage=min(1,max(0,(scar-.65)*8))
            if damage:
                mortar=((v*14+.021*d)%1 < .122 or
                        (u*6.4+.036*c+.5*floor(v*14))%1 < .068)
                r,g,z=[k*(1-damage)+t*damage for k,t in zip((r,g,z),(93,61,44))]
                h -= damage*(.82+1.38*mortar)
                tint -= 17*mortar
            if abs(u-.55-.096*sin(v*8)-.024*c-.012*d)<.007 and v>.4:
                h-=.464
                tint-=44
            rough+=14
        elif name in WOOD:
            boards=name in ('boards','door')
            grain=(y*.65+.81*sin(x*.083)+a*2.7+.64*b+.41*c)
            knot=(.113*x-8)**2+(.18*y-13.7)**2
            line=sin(grain+1.52*cos(.81*grain)+3.6/(1+.08*knot))
            tint+=13*line+6*sin(3*grain)+4*sin(.46*grain)-21*shadow
            h=h*.63+.107*line
            if boards:
                seam=(6*v+.014*c)%1
                tint+=8*sin(floor(6*v)*81)-42*(seam<.061)
                h+=.62*min(1,seam*14,(1-seam)*14)
            rough-=16
        elif name in ('slate','tiles'):
            row=8*v+.034*d
            col=(u*6+floor(row)*.5+.03*c)%1
            hem=(row-.182*(2*col-1)**2)%1
            lip=min(hem,1-hem,col,1-col)
            face=min(1,lip*15)
            tint+=11*sin(41*floor(row)+.9*floor(u*6))-33*(1-face)-6
            h=h*.37+1.052*face+.812*hem
            rough=95+c*12+d*13
            metal=12
        elif name in ('ashlar','soot','stone'):
            tint-=26*shadow
            if name!='stone':
                row=6*v+.057*c+.034*d
                col=(3.47*u+.028*c+.41*floor(row))%1
                block=min(1,15*min(row%1,1-row%1,col,1-col))
                h+=block*1.173
                tint+=9*cos(floor(row)*13+floor(3.47*u)*57)-44*(1-block)
        elif name in PANES:
            line=max(0,min(1,(min((u*4+v*5)%1,(u*4-v*5)%1)-.047)*18))
            if name=='ember':
                line=1
            if name=='black':
                line=.51+.49*line
            fade=max(.22,min(1.15,.85+.4*b+.26*c+.19*d-.56*shadow))
            r,g,z=[q*(.12+.88*line)*fade for q in (r,g,z)]
            tint*=.178
            h=h*.31+.54*line
            rough=54+13*c
            mask=0 if name=='black' else (241 if name=='ember' else 117)*line
        else:
            metal=0 if name=='ivory' else 185
            if metal:
                patina=max(0,b*.66+c*.49+d*.26-.319)
                r-=69*patina
                g+=8*patina
                z+=19*patina
                rough=74+86*patina+19*d
                tint*=.83
                h*=.39
        yield (r+tint,g+tint,z+tint),h,rough,metal,mask


if __name__=='__main__':
    art.MODELS=Path(__file__).parent
    maps('joinery',atlas(192),960)
