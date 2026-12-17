"""Windblown standards, the quay cranes and scattered ruins outside the chains."""
from math import cos, pi, sin, tau
from random import Random

from inundation_copper import Carver
from inundation_arch import rib
from inundation_growth import iris, weeds
from inundation_shoal import buried
from inundation_swell import LEVEL
from keep_mesh import radial


def colour(scarlet):
    """The lower ends of the old standards are split along their warp."""
    m=Carver()
    tone='crimson' if scarlet else 'silk'
    m.box((0,7.276,1.453),(2.643,.145,.164),'copper')
    for s in (-1,1):
        m.span((s*.986,7.285,.626),(s*.984,7.281,1.567),.133,.142,'iron')
        m.pipe((s*1.186,7.299,1.44),(s*1.583,7.294,1.444),.161,'gold',6,tip=.01)
    def p(i,j):
        u=(i/14-.5)
        v=j/9
        torn=1-.133*v**4*(1+sin(i*4.771)+.66*cos(i*1.733))
        x=2.24*u+.771*v**2+.051*sin(u*5.61+v*6)*v
        h=7.231-4.913*v*torn
        z=1.523+.097*cos(i*2.347+5.734*v)+v*(.482+.174*sin(u*5.42+v*8.46))
        return x,h,z
    for i in range(14):
        for j in range(9):
            if j==8 and i in (0,5,11):
                continue
            q=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
            for tri in (q[:3],(q[0],q[2],q[3])):
                for order in (-1,1):
                    face=tri[::order]
                    m.face([p(*uv) for uv in face],tone,uvs=[(a/14,b/9) for a,b in face])
        if i%2==0:
            x,h,z=p(i,0)
            m.box((x,7.291,z),(.11,.214,.119),'gold')
    return m


def crane():
    """A treadwheel on the abandoned landing. The last censer hangs from its hook."""
    m=Carver()
    for x in (-2.944,0,2.944):
        for z in (-2.167,2.167):
            m.lathe(x,z,[(-4,.281,'oak'),(.638,.296,'black'),(.771,.344,'iron'),
                    (1.713,.291,'oak'),(1.882,.348,'copper'),(2.039,.312,'oak')],6)
    for i in range(-5,6):
        m.box((0,1.106,i*.477),(6.613+.211*cos(i*2),.193,.459),'boards')
    for i in (-1,1):
        m.box((0,.93,i*1.863),(6.931,.263,.319),'oak')
        m.span((-3,.141,i*2.189),(2.881,1.092,i*2.184),.187,.202,'oak')
        m.span((0,-.136,i*2.19),(-2.844,1.024,i*2.181),.209,.233,'black')
        m.box((i*1.44,5.643,-.526),(.418,9.029,.478),'oak')
        m.box((i*1.44,10.111,-.499),(.493,.286,.522),'iron')
        m.span((i*1.436,2.497,.161),(i*1.43,5.044,3.542),.271,.286,'oak')
        m.span((i*1.432,1.233,-2.323),(i*1.44,6.167,-.537),.217,.26,'oak')
        m.span((i*1.417,6.678,-1.444),(i*.397,9.386,6.568),.297,.325,'oak')
        m.span((i*1.411,10.044,-.553),(i*.408,9.371,6.397),.072,.081,'cord')
        m.span((i*1.421,7.213,-.396),(i*.391,9.246,6.446),.168,.171,'copper')
        m.box((i*1.432,7.049,-.483),(.52,.347,.56),'copper')
        m.box((i*1.441,3.841,-.499),(.522,.309,.543),'iron')
        with m.at(i*1.891,4.118,-.529,i*pi/2):
            m.ring(0,0,[(2.13,-.126,'oak'),(2.134,.132,'oak'),(2.291,.145,'copper'),
                   (2.42,.087,'oak'),(2.478,.103,'lead'),(2.476,-.13,'iron'),
                   (2.134,-.143,'oak')],24)
            for k in range(12):
                a=tau*k/12
                m.span((0,0,.03),(2.161*sin(a),2.161*cos(a),.024),.138,.208,'oak')
            m.pipe((0,0,-.21),(0,0,.253),.311,'copper',8)
    m.pipe((-2.293,4.139,-.532),(2.293,4.139,-.532),.16,'oak',8)
    for k in range(-6,7):
        x=k*.14
        m.pipe((x-.066,4.14,-.522),(x+.066,4.14,-.522),.301,'cord',8)
    m.box((0,9.978,-.512),(3.926,.466,.478),'oak')
    m.pipe((-.638,9.419,6.541),(.634,9.419,6.541),.156,'copper',8)
    m.pipe((-.239,9.419,6.541),(.234,9.419,6.541),.362,'iron',10)
    m.span((.153,4.431,-.718),(.116,9.741,6.457),.083,.078,'cord')
    m.span((.116,9.643,6.768),(.117,4.872,6.769),.081,.084,'cord')
    m.lathe(.122,6.769,[(2.858,.113,'gold'),(3.043,.444,'copper'),
            (3.219,.628,'iron'),(3.566,.72,'copper'),(3.623,.631,'gold'),
            (4.146,.537,'ember'),(4.209,.683,'iron'),(4.822,.122,'copper'),
            (5.147,.094,'iron')],8)
    for k in range(8):
        a=tau*(k+.5)/8
        m.span(radial(.117,6.769,3.538,.721,a),radial(.117,6.769,4.261,.643,a),
               .143,.118,'copper')
    return m


def shard(m,rng,x,z,h):
    """Trapezoidal voussoir with the exposed edge chipped under the glaze."""
    w,d=rng.uniform(.527,.996),rng.uniform(.394,.839)
    with m.at(x,0,z,rng.uniform(-1.675,1.121)):
        # Descending toward the front in the old joint line.
        ring=((-w,.883*d),(-.713*w,d),(.74*w,d),(w,.613*d),
              (w,-.867*d),(.493*w,-d),(-.919*w,-.749*d))
        dx,dz=rng.uniform(-.478,.354),rng.uniform(-.249,.476)
        tilt=rng.uniform(-.617,.361)
        rim=[(u,h+v*tilt,v) for u,v in ring]
        mid=[(u*.829,y+rng.uniform(.061,.191),v*.849) for u,y,v in rim]
        foot=[(u+dx,-1.16,v+dz) for u,y,v in rim]
        stone=rng.choice(('moss','shadow','moss','stone'))
        for i in range(len(ring)):
            m.face([foot[i-1],foot[i],rim[i],rim[i-1]],stone)
            m.face([rim[i-1],rim[i],mid[i],mid[i-1]],'salt' if i in (0,1) else 'moss')
            m.face([mid[i-1],mid[i],(0,h+.163,0)],stone)


def willow(m,rng):
    """Three pollards have taken hold of the submerged foundations."""
    for x,z,h in ((-2.37,1.772,1.664),(-1.413,1.231,1.863),(2.723,-1.513,1.073)):
        knee=x-.441,h*.56,z+.19
        poll=x-.354,h,z+.317
        m.pipe((x,-.537,z),knee,.263,'black',6,tip=.178)
        m.pipe((knee[0],knee[1]-.137,knee[2]),poll,.186,'oak',6,tip=.261)
        m.lathe(poll[0],poll[2],[(h-.091,.227,'oak'),(h+.043,.296,'oak'),
                (h+.126,.231,'black')],6)
        for i in range(6):
            leaf=rng.uniform(.371,1.116)
            twig=radial(poll[0]+.084,poll[2],h+.397*leaf,.353,i*2.399)
            tip=twig[0]+.463*leaf,h+.632*leaf,twig[2]+.103*sin(i)
            m.pipe(poll,twig,.092,'oak',4,tip=.046)
            m.pipe(twig,tip,.05,'black',4,tip=.007)
            if i%2:
                m.pipe(twig,(tip[0]-.143,tip[1]-.156,tip[2]-.126),.031,'oak',4,tip=.006)


def spandrel(m):
    """Ribs of a chapel window lying at opposite angles in the wash."""
    for a,b,w in (((-2.118,.883,.313),(2.849,1.376,-.738),.656),
                  ((.922,.271,1.018),(4.844,.759,.523),.438)):
        m.pipe(a,b,w,'moss',8,tip=.82*w)
        for t,d,r in ((-.03,.091,1.18),(.097,.024,1.08),
                      (.815,.051,.953),(.904,.132,1.09)):
            start=tuple(u+(v-u)*t for u,v in zip(a,b))
            end=tuple(u+(v-u)*(t+d) for u,v in zip(a,b))
            m.pipe(start,end,w*r,'stone' if t<.5 else 'shadow',8)


def driftwood(m,rng):
    """A slatted skiff broke up on the shoal. Only a few bent frames remain."""
    for i in range(7):
        x=-3.181+i*.939
        a=x,.069,.873
        b=x+.177,1.171+.366*cos(i*2.97),1.346
        m.span(a,b,.156,.174,'oak')
        m.span((x,.197,.844),(x+.163,.418,-1.564),.183,.154,'oak')
    for i in range(4):
        h=.282+i*.186
        end=rng.uniform(1.661,3.027)
        m.span((-3.271,.274+h,1.082+.091*i),(end,h,1.028+.098*i),.093,.193,
               'boards' if i==0 else 'black')
    m.pipe((-4.263,.043,1.311),(3.619,1.418,-.387),.179,'oak',6,tip=.119)
    m.span((-.373,.111,-.619),(2.916,.857,2.638),.217,.063,'boards')


def collapse(kind):
    m=Carver()
    rng=Random(3534+kind*317)
    for i in range(12):
        x=-4.741+i*.87
        z=.859*sin(i*.713)+rng.uniform(-.613,.649)
        h=rng.uniform(.071,.782)
        if kind==0 and i in (3,8):
            h+=.436
        shard(m,rng,x,z,h)
    for i in range(4):
        x=rng.uniform(-4.336,4.228)
        z=rng.choice((-1,1))*rng.uniform(1.084,1.693)
        iris(m,rng,x,-.123,z,rng.uniform(.817,1.338),14)
    weeds(m,rng,-.317,.009,1.867,1.393)
    if kind==0:
        spandrel(m)
    elif kind==1:
        willow(m,rng)
    else:
        driftwood(m,rng)
    return m


def ridge(s,place):
    for sign in (-1,1):
        for x,z,base in ((13.86,104,1),(6.949,79,-2),(8.094,36,-2)):
            red=(z==104)==(sign>0)
            place(s,'rag'+str(int(red)),lambda:colour(red),sign*x,base+.739,z)
        # Scars of the fallen aisles. At the high quays only the tops of
        # the buried arches remain, with gaps to the water beyond.
        for i,(x,z,base) in enumerate(((21.616,113,-7.344),(30.514,88,-8.932),
                                       (48.917,71,-6.787),(55.077,29,-5.844))):
            if (i,sign) in ((0,1),(2,-1)):
                continue
            u=x*sign
            place(s,'remnant694',lambda:rib(6.949,True),u,base,z,pi if i%2 else 0)
            for k in (-1,1):
                place(s,'buried',buried,u+6.949*k,base,z)
        for i,(x,z) in enumerate(((14,96),(20,87),(31,83.477),(54,65),
                                   (54,49),(55.071,30),(25,9.107))):
            k=(i+(1 if sign<0 else 0))%3
            place(s,'wrack'+str(k),lambda:collapse(k),x*sign,LEVEL,z,.13+i*.876*sign)
    for x,z,yaw in ((-53.938,57,pi/2),(54.883,40,-pi/2),(24.113,11.413,-1.11)):
        place(s,'crane',crane,x,LEVEL,z,yaw,1.192)
