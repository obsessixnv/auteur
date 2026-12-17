"""Paint the funeral guild's wet silks, ledgers and gilded fittings.

The dark pennant carries the ten hours of the night. The pale one carries
the same bird as the brass inlay at the crossing, with its wings folded.
"""
from math import atan2, cos, floor, hypot, pi, sin
from pathlib import Path
from random import Random

from workshop import art
from keep_surface import clouds, maps


SIZE=832
PAD=.032
TILES={
    'shroud':(0,0,2,2), 'velvet':(2,0,1,2), 'ledger':(3,0,1,1),
    'glass':(3,1,1,1), 'oak':(0,2,1,1), 'ash':(1,2,1,1),
    'gold':(2,2,1,1), 'iron':(3,2,1,1),
    'petal':(0,3,.5,.5), 'mallow':(.5,3,.5,.5),
    'leaf':(0,3.5,.5,.5), 'straw':(.5,3.5,.5,.5),
    'ivory':(1,3,.5,.5), 'wine':(1.5,3,.5,.5),
    'cord':(1,3.5,.5,.5), 'copper':(1.5,3.5,.5,.5),
    'slate':(2,3,1,1), 'stone':(3,3,.5,.5), 'lead':(3.5,3,.5,.5),
    'wick':(3,3.5,.5,.5), 'black':(3.5,3.5,.5,.5),
}


def fade(a):
    t=min(1.,max(0.,a))
    return t*t*(3-2*t)


def mix(a,b,t):
    return tuple(i+(j-i)*t for i,j in zip(a,b))


def braid(x,w):
    """Two interlocked cords and the fine running stitches beside them."""
    loops=abs(abs(w)-.013*cos(46*x))-.0046
    thread=min(abs(abs(w)-.022)-.0025,abs(abs(w)-.038)-.005)
    return fade(.5-131*min(loops,thread))


def bird(x,y):
    # The long dark wing feathers turn down around a cut-glass breast.
    u=abs(x)
    ring=hypot(x,y+.244)
    wire=min(abs(ring-.304)-.008,abs(ring-.264)-.013)
    body=hypot(x/.111,(y+.099)/.254)-1
    head=hypot(x+.033,y+.353)-.081
    beak=max(-x-.233,x+.063,abs(y+.358-.162*(x+.097))-.362*(.233+x))
    shape=min(body*.121,head,beak)
    for i in range(5):
        h=.55-.073*i
        r=(y+.244-.012*i)/h
        stem=(.092+.101*i)*(1-.287*r)+.074*sin(pi*r)
        feather=max(abs(u-stem)-.079*(1-r*r),hypot((u-stem)*.52,min(r,0)*.24)-.041,(r-1)*.3)
        shape=min(shape,feather)
        wire=min(wire,max(abs(u-stem)-.007,(r-.814)*.32,(.16-r)*.32))
    tail=max(abs(.192*y-u)-.012-.024*y,y-.554,-y-.093)
    wire=min(wire,abs(hypot(x,y+.088)-.064)-.015,tail,hypot(x+.068,y+.377)-.011)
    wire=min(wire,abs(hypot(x,y-.344)-.046)-.011)
    return fade(.5-124*shape),fade(.5-172*wire)


def textile(tag,u,v,warp,grain,tear):
    a=2*u-1
    x=abs(a)
    y=v*2-1
    edge=max(x,abs(y))
    damask=abs(sin(29*a+4*sin(14*y))*sin(22*y))**4
    hem=braid(y,x-.878)+braid(a,abs(y)-.889)
    if tag=='shroud':
        cloth=(224,206,171)
        dye=(64,39,55)
        ink,line=bird(a,y)
        ink=max(ink,fade(90*(edge-.791)))
        # Nine small marks remain. One of the ten is an empty eyelet.
        for sign in (-1,1):
            t=round(abs(a)*6.7-.5)
            if 0<=t<5 and y*sign>0:
                d=hypot(x-(t+.5)/6.7,y-.687*sign)
                if sign==1 and a<0 and t==1:d=abs(d-.027)+.013
                ink=max(ink,fade(.5+134*(.029-d)))
    else:
        cloth=(82,24,44)
        dye=(28,23,39)
        r=hypot(a*.64,y+.159)
        phase=atan2(a*.64,y+.159)
        star=.297+.051*cos(10*phase)
        wire=min(abs(r-star)-.013,abs(r-.227)-.009,
                 abs(r-.12-.046*cos(10*phase))-.009,abs(r-.068)-.016)
        line=fade(.5-132*wire)
        ink=fade(.5+54*(star-r))
        ink=max(ink,fade(51*(edge-.785)))
        if .122<y<.703:
            line=max(line,fade(111*(.024-abs(x-(y-.122)*.721))),
                     fade(119*(.018-x)))
    rgb=mix(cloth,dye,ink)
    thread=min(1.,line+hem)*(1-.727*tear)
    rgb=mix(rgb,(241,175,76),thread)
    nap=.4*sin(337*u+2*warp)+.47*cos(482*v+grain)+.13*sin(172*(u-v))
    return rgb,.105*nap+.232*thread+.046*damask,174-84*thread,12+134*thread,0


def notice(u,v,bend,grain):
    """Printed columns, tally strokes, a red quarantine mark and a broken seal."""
    x,y=2*u-1,2*v-1
    x+=.013*bend
    y+=.016*grain
    rim=min(abs(abs(x)-.914),abs(abs(y)-.922))
    ink=fade((.016-rim)*106)
    if -.36<y<.811 and abs(x)<.808:
        line=floor((y+.36)*11)
        column=floor((x+.86)*2.3)
        t=(x+.86)*2.3-column
        span=.79+.118*sin(8.42*line+16.1*column)
        if t<span:
            quill=abs((y+.36)*11-line-.4-.081*sin(73*x+line))
            ink=max(ink,fade((.236-quill)*19)*fade(1.5+1.4*grain+sin(103*x)))
    a,b=x*1.16,(y+.601)*1.41
    cross=max(abs(abs(a)-abs(b))-.087,abs(a)-.291)
    seal=hypot(x-.462,y-.562)-.171+.018*sin(19*atan2(y-.562,x-.462))
    vermilion=fade(.5-84*min(cross,seal))
    rgb=mix((219,188,140),(53,34,32),ink)
    rgb=mix(rgb,(148,24,22),vermilion)
    return rgb,.362*fade(-58*seal)-.082*ink,168-92*vermilion,4,0


def glazing(u,v,cloud,grain):
    x=2*u-1
    y=2*v-1
    s,t=x*3.1+y*4.8,x*3.1-y*4.8
    line=min(abs(s-round(s)),abs(t-round(t)),.62*abs(x))
    lead=fade((line-.04)*27)
    hot=.84+.27*cloud+.29*grain+.236*sin(17*round(t)+round(s))
    rgb=mix((46,42,38),tuple(hot*c for c in (249,143,47)),lead)
    return rgb,.367*(1-lead)+.14*grain,73+24*(1-lead),71*(1-lead),138*lead


def pigmented(tag,u,v,bend,grain):
    if tag in ('petal','mallow','leaf','straw'):
        rib=abs(u-.5)
        stem=fade(46*(.054-rib))
        vein=fade(4*(.32-abs(sin(26*(v+.372*rib)+bend))))
        shade=fade(1.06-v*.77+.111*grain)
        base,tip={
            'petal':((178,103,46),(254,246,214)),
            'mallow':((76,15,37),(202,72,81)),
            'leaf':((33,41,21),(142,151,64)),
            'straw':((136,61,24),(255,186,73))}[tag]
        rgb=mix(base,tip,min(1.,shade+.27*stem+.117*vein))
        return rgb,.228*stem+.079*vein+.214*v,153,5,0
    if tag=='wick':
        t=fade(1.27-v+.26*bend)
        return mix((251,108,32),(255,244,183),t),.1*grain,62,7,181+71*t
    if tag=='slate':
        a=6*v
        b=4*u+.5*floor(a)
        y,x=a-floor(a),b-floor(b)
        bevel=fade(min(.962-y,x,1-x)*26)
        value=sin(41*floor(b)+73*floor(a))
        return mix((32,26,32),(93+16*value,99+9*value,122+19*value),bevel),.56*bevel+.25*y,94,34,0
    if tag in ('oak','ash'):
        x=u+.017*bend+.003*grain
        cambium=sin(214*x+2.17*cos(51*x+v)+4*grain)
        knot=hypot(.7-u,.373*(v-.34))
        rip=fade(1.42-14*abs(cos(21*x+.061*bend)))
        stripe=.65*cambium+.53*sin(126*x+36*knot)+.27*sin(knot*146)+.37*bend-rip
        rgb=(119,74,46) if tag=='oak' else (58,43,41)
        return tuple(c+21*stripe for c in rgb),.236*stripe,142+11*stripe,3,0
    return {
        'gold':((222,156,78),0,94,188,0), 'copper':((111,112,89),0,118,162,0),
        'iron':((64,57,65),0,82,185,0), 'lead':((115,111,113),0,107,169,0),
        'ivory':((222,204,173),0,138,4,0), 'wine':((145,32,49),0,132,9,0),
        'stone':((156,143,125),.138*grain,151,7,0), 'black':((27,23,32),0,181,9,0),
        'cord':((158,114,64),.122*cos(62*u+48*v),173,12,0)}[tag]


def samples(size):
    rng=Random(620084)
    grid=[[None]*8 for _ in range(8)]
    for tag,(x,y,w,h) in TILES.items():
        for j in range(round(2*y),round(2*(y+h))):
            for i in range(round(2*x),round(2*(x+w))):
                grid[j][i]=tag
    streams=(clouds(rng,size,k) for k in (8,29,81,233))
    for k,(cloud,bend,grain,dust) in enumerate(zip(*streams)):
        i,j=k%size,k//size
        tag=grid[8*j//size][8*i//size]
        x,y,w,h=TILES[tag]
        u=((4*(i+.5)/size-x)/w-PAD)/(1-2*PAD)
        v=((4*(j+.5)/size-y)/h-PAD)/(1-2*PAD)
        grit=rng.uniform(-1,1)
        tear=fade(3.74*(.66*bend+.54*grain+.311*dust+.267*grit-.379))
        if tag in ('shroud','velvet'):
            mixed=textile(tag,u,v,bend,grain,tear)
        elif tag=='ledger':
            mixed=notice(u,v,bend,dust)
        elif tag=='glass':
            mixed=glazing(u,v,cloud,grain)
        else:
            mixed=pigmented(tag,u,v,bend,grain)
        rgb,relief,rough,metal,mask=mixed
        wet=fade(.24+.337*cloud+.536*bend-.269*grain+.21*v)
        if tag in ('gold','copper','iron','lead'):
            rgb=mix(rgb,(76,89,73) if tag!='iron' else (134,69,34),tear*.778)
            rough+=74*tear
            metal-=66*tear
        elif tag in ('shroud','velvet','ledger','ivory','wine'):
            water=fade(.1+v**5+.57*bend+.31*grain+.17*dust)
            rgb=mix(rgb,(76,49,41),.53*water)
        tone=14*cloud+12*bend+11*grain+13*dust+9*grit-27*tear-19*wet
        height=relief+.11*bend+.08*grain+.053*dust+.027*grit-.123*tear
        yield tuple(c+tone for c in rgb),height,rough+11*dust-42*wet,metal,mask


if __name__=='__main__':
    art.MODELS=Path(__file__).parent
    maps('march_loom',samples(SIZE),SIZE)
