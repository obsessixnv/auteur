"""Steep rooflines and the occupied abutments lining the funeral viaduct."""
from math import cos,hypot,pi,sin,tau
from random import Random

from keep_mesh import fleche,pointed
from keep_march_eaves import window_x


WIDTH=11.4
DEPTH=7.24


def vault(m,x,z,width,foot,spring,apex,depth):
    """True open arch, with a continuous soffit running the full depth."""
    r=width*.5
    half=r-.83
    arc=[(half,foot)]+pointed(half,spring,apex,n=7)
    with m.at(x,0,z):
        for sign in (-1,1):
            for (u,y),(v,h) in zip(arc,arc[1:]):
                for side in (-1,1):
                    d=side*depth*.5
                    edge=[(sign*u,y,d),(sign*r,y,d),(sign*r,h,d),(sign*v,h,d)]
                    m.face(edge[::sign*side])
            m.face([(sign*r,foot,depth*.5),(sign*r,foot,-depth*.5),
                    (sign*r,apex,-depth*.5),(sign*r,apex,depth*.5)][::sign])
        m.arch(0,foot,half,spring,apex,[(0,-depth*.5,''),(0,depth*.5,'')],n=7)


def masonry(m,variant,start=False):
    """Deep blind arcade and a narrower return under the inhabited floors."""
    w,d=WIDTH,DEPTH
    if start:
        vault(m,0,0,w,-23.9,-4.73,5.646,d)
        m.box((0,12.705,0),(w,14.18,d))
        m.box((0,5.844,0),(w+.34,.43,d+.56))
        for sign in (-1,1):
            m.box((sign*5.239,-7.412,.041),(1.428,26.721,d+1.79))
            m.box((sign*5.24,1.971,0),(1.81,.61,d+2.065))
        rows=(6.521,11.132,15.383)
    else:
        m.box((0,3.664,0),(w,7.455,d))
        rows=(.166,3.841)
    for y in rows:
        m.box((0,y+.024,0),(w+.428,.241,d+.575))
    for sign in (-1,1):
        for side in (-1,1):
            m.box((sign*5.451,(12.917 if start else 3.582),side*(d*.5-.021)),
                  (.547,14.03 if start else 7.486,.843))
    if variant in (0,3):
        h=19.8 if start else 7.4
        m.box((.013,h-1.771,d*.5+.339),(3.48,3.574,1.477))
        m.box((0,h-3.432,d*.5+.322),(3.71,.221,1.667))
        for j in range(3):
            x=(j-1)*1.391
            m.span((x,h-4.608,d*.5),(x,h-3.474,d*.5+.968),.337,.307)


def window(m,x,y,z,half,height,pane,divisions=1):
    """Stone lintel and drip ledge. Tall lights have a transom and lead bars."""
    spring=y+height-half*1.592
    top=y+height
    m.pane(x,z+.015,y,half,spring,top,pane,4)
    m.arch(x,y,half,spring,top,[(0,z-.051,'black'),(.005,z+.173,'shadow'),
             (.082,z+.216,'stone'),(.154,z-.018,'shadow')],4)
    m.box((x,y-.061,z+.111),(2*half+.433,.132,.426),'ivory')
    if divisions:
        m.box((x,y+.497*height,z+.061),(.084,height,.143),'lead')
        m.box((x,y+.418*height,z+.074),(2*half,.088,.128),'iron')
        if divisions>1:
            for side in (-1,1):
                m.arch(x+side*half*.49,spring-.343*half,half*.452,spring,spring+half*.77,
                       [(0,z+.066,'iron'),(.067,z+.133,'stone')],4)


def market(m,variant,start=False,close=False):
    """A narrow gallery with a loading jib overlooking the slope."""
    rng=Random(344+variant+19*int(start))
    w,d=WIDTH,DEPTH
    z=.5*d
    h=19.8 if start else 7.4
    for end in (-1,1):
        with m.at(0,0,0,0 if end>0 else pi):
            for j in range(5):
                # Give the projecting centre bay enough room for both jambs.
                if close and end>0:
                    x=window_x(variant,j)
                else:
                    x=(j-2)*2.039
                y=h-3.006
                depth=z+(1.085 if variant in (0,3) and not j-2 and end>0 else 0)
                pane=rng.choice(('black','amber','black','black','red' if variant==2 else 'moon'))
                window(m,x,y,depth,.537,2.185,pane,1 if end>0 else 0)
                if start:
                    window(m,x,h-7.702,z,.441,2.763,rng.choice(('black','amber','black')),0)
                    if j in (0,4) and end>0:
                        shutter(m,x,y,depth,1 if j==4 else -1,variant)
                else:
                    window(m,x,.827,z,.429,2.346,'amber' if j==1 else 'black',0)
            for y in ((h-4.291,h-.38) if start else (h-.48,)):
                m.box((0,y,z+.124),(w+.127,.234,.439),'shadow')
                m.box((0,y+.113,z+.136),(w+.366,.102,.473),'stone')
            for i in range(-8,9):
                x=i*.641
                m.span((x,h-.903,z+.042),(x,h-.391,z+.382),.221,.199,'wood')
            if start:
                m.arch(0,-14,4.87,-4.73,5.646,[(0,z-.104,'shadow'),(.132,z+.232,'ivory'),
                       (.435,z+.216,'stone'),(.716,z-.026,'moss')],7)
        with m.at(0,0,0,end*pi/2):
            window(m,0,h-3.115,w*.5,.837,2.416,'black' if end==1 else 'amber',2)
            for i in (-1,1):
                window(m,i*1.996,h-2.831,w*.5,.379,1.93,'black',0)
            if start:
                window(m,0,h-8.046,w*.5,.901,3.264,'amber' if variant==0 else 'black',1)
                m.box((0,h-4.56,w*.5+.146),(d+.469,.212,.41),'shadow')
            else:
                for s in (-1,1):
                    window(m,s*1.596,.863,w*.5,.581,2.349,'black' if s>0 else 'amber',0)
                m.box((0,3.783,w*.5+.109),(d+.221,.146,.489),'shadow')
    if not start:
        return
    if variant in (0,2):
        with m.at(0,12.31,z+.155):
            m.box((0,0,.574),(8.941,.226,1.743),'wood')
            for i in range(-4,5):
                x=i*1.028
                m.span((x,-1.272,-.183),(x,0,1.332),.177,.204,'wood')
                m.box((x,.603,1.317),(.096,1.334,.124),'iron')
                m.box((x,.174,1.192),(.163,.341,.322),'lead')
            for y in (.162,1.221):
                m.box((0,y,1.307),(8.622,.114,.122),'wood')
            for i in range(-4,4):
                x=i*1.028
                m.span((x,.188,1.317),(x+1.028,1.146,1.317),.087,.077,'iron')
                m.span((x,1.146,1.317),(x+1.028,.188,1.317),.064,.053,'iron')
            jib(m,2.511)
    if variant in (1,3):
        for x in (-4.886,4.797):
            m.pipe((x,5.254,z+.158),(x,h+.012,z+.158),.116,'copper',6)
            for j in range(7):
                m.pipe((x,6+.018+j*2,z+.158),(x,6+.121+j*2,z+.158),.151,'lead',6)


def shutter(m,x,y,z,s,variant):
    """Three oak boards on two tapering wrought hinges."""
    angle=(-.463,-.972,-.717,-1.288)[variant]
    with m.at(x+.651*s,y,z+.237,s*angle):
        for j in range(3):
            m.box((s*(.113+j*.178),.718,0),(.171,1.496,.081),'wood')
        for h in (.271,1.189):
            m.pipe((.011*s,h-.108,0),(.011*s,h+.096,0),.044,'copper',6)
            m.box((s*.271,h,.047),(.517,.091,.029),'iron')
            m.pipe((s*.463,h,.043),(s*.463,h,.077),.031,'lead',6)
        m.span((s*.049,.293,-.061),(s*.441,1.239,-.061),.077,.046,'wood')


def jib(m,x):
    """Goods move down to the lower street by a rope running over a sheave."""
    m.span((x,0,.974),(x,4.163,.973),.18,.21,'wood')
    m.span((x,3.495,-.411),(x,3.687,3.59),.197,.26,'wood')
    m.span((x,1.257,1.032),(x,3.566,2.687),.161,.173,'wood')
    m.pipe((x-.125,3.437,3.268),(x+.125,3.437,3.268),.256,'iron',10)
    m.pipe((x,3.457,3.436),(x,-1.536,3.51),.031,'lead',6)
    for sign in (-1,1):
        m.pipe((x,-1.524,3.509),(x+sign*.533,-2.14,3.47),.034,'lead',5)
    m.box((x,-2.497,3.431),(1.11,.766,.86),'wood')
    for s in (-1,1):
        m.box((x+.41*s,-2.488,3.424),(.096,.839,.91),'iron')


def gable(m,w,d,h,base):
    """A pitched roof with individual lead flashings over the joints."""
    for side in (-1,1):
        with m.at(0,0,0,0 if side>0 else pi):
            m.face([(w,-.29+base,d),(w,-.29+base,-d),(w,h+base,0)],'shadow',uvs=[(0,1),(1,1),(.5,0)])
            # Keep each slate near 30 × 23 cm even on a steep church roof.
            columns=max(1,round(2*w/2.419))
            courses=max(1,round(hypot(h,d)/2.594))
            for j in range(columns):
                x0=w*(2*j/columns-1)
                x1=w*(2*(j+1)/columns-1)
                for k in range(courses):
                    a,b=k/courses,(k+1)/courses
                    m.face([(x0,base+a*h,d*(1-a)),(x1,base+a*h,d*(1-a)),
                           (x1,base+b*h,d*(1-b)),(x0,base+b*h,d*(1-b))],'slate')
                if j%2==0:
                    m.span((x0,base,d),(x0,base+h,0),.074,.095,'lead')
            m.span((w,base,d),(w,base+h,0),.074,.095,'lead')
            if h>4.5:
                m.box((w+.012,base+.118,0),(.146,.351,d*2),'wood')
                m.box((w+.047,base+.499*h,0),(.161,.995*h,.227),'wood')
                for sign in (-1,1):
                    m.span((w+.037,base+.191,d*.594*sign),
                           (w+.039,base+h*.526,0),.172,.153,'wood')
            m.box((0,base-.12,d-.053),(w*2+.202,.281,.244),'lead')
            m.box((0,base-.207,d-.095),(w*2+.119,.088,.332),'copper')
    m.box((0,h+base+.046,0),(w*2+.31,.209,.242),'lead')


def peak(m,variant):
    height=(6.872,8.919,5.616,7.162)[variant]
    gable(m,6.014,4.229,height,0)
    if variant in (0,3):
        with m.at(0,0,3.381,-pi*.5):
            gable(m,1.55,1.886,3.31,-.207)
            with m.at(0,0,0,pi/2):
                window(m,0,.014,1.557,.496,1.891,'amber')
    for sign in (-1,1):
        with m.at(0,0,0,sign*pi/2):
            window(m,0,.274,6.015,.775,height*.528,'amber' if sign==1 else 'black',2)
            for side in (-1,1):
                m.span((side*4.256,-.183,6.03),(0,height+.027,6.033),.209,.189,'stone')
                for j in range(4):
                    u=(j+.37)/4
                    z=side*4.226*(1-u)
                    y=height*u-.04
                    m.box((z,y+.06,6.064),(.43,.221,.349),'stone')
                    m.box((z,y+.351,6.059),(.222,.437,.219),'ivory')
            fleche(m,0,height-.197,6.044,.411,1.651,'lead',6)
        for i in range(3):
            if i==1 and variant in (0,3):
                continue
            with m.at((i-1)*3.735,.368,2.691*sign,-sign*pi/2):
                gable(m,1.291,.882,1.621,.751)
                m.box((.554,.367,0),(1.411,.87,1.464),'shadow')
                with m.at(0,0,0,pi/2):
                    window(m,0,-.076,1.302,.344,1.293,'black' if (i+variant)%3 else 'amber',0)
        if variant==3 and sign<0:
            continue
        x=sign*(3.74 if variant%2 else 4.33)
        h=height+(.91 if sign>0 else 1.466)
        m.box((x,h*.5,-.624),(.973,h,1.281),'stone')
        for j in range(7):
            y=h-2.946+j*.372
            m.box((x,y,-.624),(.987,.356,1.296),'shadow' if j in (1,4) else 'stone')
        m.box((x,h-1.719,-.624),(1.068,.109,1.372),'copper')
        for y in (h-.532,h-.207):
            m.box((x,y,-.624),(1.136,.232,1.412),'moss')
        for j in range(2):
            z=-.917+j*.561
            m.lathe(x,z,[(h-.126,.193,'shadow'),(h+.461+j*.23,.177,'lead'),
                    (h+.572+j*.23,.236,'lead'),(h+.641+j*.23,.236,'black')],6)
    if variant==1:
        m.lathe(1.37,0,[(height-2.683,.81,'shadow'),(height+.481,.93,'stone'),
            (height+.52,1.095,'ivory'),(height+2.97,.934,'copper')],8)
        fleche(m,1.37,height+2.821,0,1.364,6.893)


def abutment():
    """The elm grows out of an ice-broken cutwater below the parapet."""
    from keep_march_stone import Ashlar
    m=Ashlar()
    m.lathe(0,0,[(-22,2.669,''),(-2.141,2.277,''),(-.346,1.77,''),
            (9.971,1.408,''),(11.318,1.743,''),(12.092,1.754,'')])
    for i in range(8):
        with m.at(0,0,0,tau*(i+.5)/8):
            m.box((0,5.48,1.446),(.407,11.67,.532))
    return m


def roots():
    from keep_march_patina import Patina
    m=Patina()
    m.lathe(0,0,[(9.071,1.479,'shadow'),(9.242,1.629,'ivory'),(9.391,1.611,'stone'),
            (9.593,1.469,'copper'),(11.721,1.82,'moss'),(11.942,1.89,'stone'),
            (12.222,1.821,'moss'),(12.263,1.577,'black')])
    for i in range(8):
        with m.at(0,0,0,tau*(i+.5)/8):
            m.span((0,9.133,1.369),(0,11.884,1.946),.27,.291,'shadow')
            m.lathe(0,1.548,[(12.129,.216,'stone'),(12.481,.177,'moss'),
                    (12.583,.223,'lead'),(12.746,.107,'stone')],6)
    return m
