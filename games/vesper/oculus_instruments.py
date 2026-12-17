"""The broken horologium. Six faces of one tide clock survive round the court."""
from math import cos, pi, sin, tau

from workshop import Z
from oculus_rim import wheel


def pole(radius, angle, z):
    return radius*cos(angle),radius*sin(angle),z


def block(m, angle, radius, z, length, width, thickness, metal):
    u,v=cos(angle),sin(angle)
    m.box((radius*u,radius*v,z),(length,width,thickness),metal,((u,v,0),(-v,u,0),Z))


def arc(m, profile, begin=0, end=tau, segments=48):
    """Turn a moulding about the horizontal axle, including a broken arc."""
    prev=None
    for radius,z,metal in profile:
        rim=[pole(radius,begin+(end-begin)*j/segments,z) for j in range(segments+1)]
        if prev:
            for a,b,c,d in zip(prev,rim,rim[1:],prev[1:]):
                m.face([a,b,c,d],metal)
        prev=rim


def boss(m,x,y,z,r,metal='brass',cap='enamel'):
    m.ring(x,y,[(r*.322,z-.16,'iron'),(r*.37,z+.076,metal),
           (r*.649,z+.037,'bronze'),(r*.73,z+.149,'gold'),
           (r*.907,z+.102,metal),(r,z-.07,'iron'),(r,z-.36,'iron')],12)
    m.disk(x,y,z+.094,r*.376,cap,12)


def toothwork(m,r,n,z,cut=()):
    for i in range(n):
        if i in cut:
            continue
        a=tau*i/n
        block(m,a,r*.971,z,r*.092,2.52*r/n,.377,'iron' if i%7 else 'bronze')


def axle(m,r=1.36):
    m.pipe((0,0,-3.81),(0,0,.7),.61*r,'iron',12)
    m.ring(0,0,[(r*.43,.34,'iron'),(r*.49,.78,'brass'),
           (r*.78,.76,'bronze'),(r,.53,'patina'),(r,-.15,'iron')],24)
    boss(m,0,0,.898,.61*r)


def bullseye(m,a,height,depth,r=.179):
    x,y,z=pole(height,a,depth)
    m.disk(x,y,z,r,'gold',8)
    m.disk(x,y,z+.024,r*.696,'iron',8)


def hands(m,a,r,z,metal):
    """Lozenge spearheads and a forked tail. The long hand stopped at eleven."""
    u,v=cos(a),sin(a)
    def row(d,t):
        return r*(d*u-t*v),r*(d*v+t*u),z+.083
    for t in (1,-1):
        m.face([row(.17,0),row(.76,-t*.063),row(1,0)][::t],metal)
        m.span(row(.32,0),row(.678,t*.115),.102,.098,'brass')
        m.span(row(.98,0),row(.678,t*.115),.074,.119,metal)
        m.span(row(-.04,0),row(-.216,t*.057),.094,.105,metal)
    m.span(row(-.32,0),row(.29,0),.109,.199,'gold')
    x,y,_=row(-.319,0)
    boss(m,x,y,z,.493,metal)


def numerals(m):
    # Set each inlaid letter upright on the circumference. One stone has fallen.
    for i,sig in enumerate(('XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI')):
        a=pi*.5-tau*i/12
        if not i%4:
            block(m,a,7.15,.463,.766,.337,.211,'brass')
            bullseye(m,a,7.166,.578,.132)
        for k in range(1,5):
            angle=a+k*tau/60
            block(m,angle,7.005,.446,.238,.084,.085,'gold' if k%2 else 'brass')
        if i==8:
            continue
        # The letters read clockwise from the outside of the clock.
        u,v=cos(a),sin(a)
        def p(x,y):
            return u*(6.116+y)+v*x,v*(6.116+y)-u*x,.498
        widths=[.319 if c=='I' else .596 for c in sig]
        t=-sum(widths)*.5
        for c,w in zip(sig,widths):
            x=t+w*.5
            if c=='I':
                m.span(p(x,-.434),p(x,.434),.083,.116,'pearl')
                for d in (-.43,.43):
                    m.span(p(x-.138,d),p(x+.138,d),.092,.064,'gold')
            else:
                for s in (-1,1):
                    end=x-s*.224 if c=='X' else x
                    m.span(p(x+s*.235,.475),p(end,-.461),.091,.119,'pearl')
            t+=w


def calendar(m):
    """The first dial counts hours. The shorter hand tracks the old eclipse."""
    toothwork(m,7.934,60,-.18,(3,6,9,10,22,44))
    arc(m,[(4.958,-.21,'iron'),(4.983,.192,'bronze'),(5.147,.413,'patina'),
        (5.358,.462,'gold'),(5.483,.371,'brass'),(6.732,.371,'enamel'),
        (6.853,.441,'gold'),(7.118,.341,'iron'),(7.303,.449,'brass'),
        (7.502,.373,'bronze'),(7.594,.147,'patina'),(7.57,-.417,'iron'),
        (5.02,-.407,'bronze'),(4.958,-.21,'iron')],segments=60)
    numerals(m)
    for i in range(12):
        a=tau*i/12
        block(m,a+.076,3.728,-.148,3.289,.206,.323,'bronze')
        if i!=4:
            arc(m,[(1.034,.083,'iron'),(2.519,.113,'wine' if i%3==1 else 'enamel'),
                (2.688,.202,'brass'),(2.804,.202,'gold'),(3.107,.018,'bronze'),
                (4.856,.006,'enamel'),(5.114,.034,'patina')],a+.014,a+tau/12-.014,5)
        block(m,a,3.862,.117,2.39,.071,.138,'brass')
        for s in (-1,1):
            m.span(pole(2.765,a,.229),pole(4.928,a+s*.263,.217),.072,.106,'gold')
        bullseye(m,a+.245,4.274,.183,.156 if i%3 else .266)
        block(m,a+.245,3.668,.159,.637,.104,.144,'gold')
    # A small secondary dial goes from new moon to a passing sliver of light.
    x,y=-1.569,1.995
    m.ring(x,y,[(.892,.291,'iron'),(.945,.498,'gold'),
           (1.039,.502,'pearl'),(1.191,.247,'bronze'),(1.19,-.147,'iron')],24)
    m.disk(x,y,.353,.969,'enamel',24)
    m.disk(x,y,.398,.768,'pearl',20)
    m.disk(x+.207,y+.094,.419,.672,'shadow',20)
    axle(m)
    hands(m,.675*pi,5.301,.856,'pearl')
    hands(m,.127*pi,3.759,1.047,'gold')
    boss(m,0,0,1.239,.509,'pearl','wine')


def globe(m,x,y,z,r,metal):
    m.lathe(x,z,[(y+r*sin(a),r*cos(a),metal) for a in (-1.453,-.98,-.53,0,.53,.98,1.453)],12)
    m.lathe(x,z,[(y-.114*r,1.018*r,'patina'),(y+.11*r,1.019*r,'gold')],12,caps=False)


def orbit(m,angle,axis,r,depth,metal):
    """An inclined elliptical arm and the small collared planet carried by it."""
    u,v=cos(angle),sin(angle)
    def p(i):
        a=tau*(i+.73)/36
        x,y=r*cos(a),axis*sin(a)
        return x*u-y*v,x*v+y*u,depth*sin(a)+.328
    prior=None
    for i in range(37):
        here=p(i)
        if prior:
            m.span(prior,here,.177,.158,metal)
        prior=here
    x,y,z=p(4 if angle<0 else 15)
    globe(m,x,y,z,.514 if metal=='brass' else .363,'gold' if angle<0 else 'wine')


def armillary(m):
    """A split meridian and the remains of a brass armillary sphere."""
    # The missing quadrant exposes the rods supporting a sloping orbit.
    profile=[(6.341,-.386,'iron'),(6.361,.193,'patina'),(6.529,.243,'gold'),
        (6.637,.342,'brass'),(6.843,.123,'bronze'),(7.064,.123,'iron'),
        (7.36,.346,'brass'),(7.493,.391,'gold'),(7.607,.121,'bronze'),
        (7.703,-.315,'patina'),(6.341,-.386,'iron')]
    arc(m,profile,.376*pi,2.097*pi)
    arc(m,[(5.79,-.67,'bronze'),(5.896,-.325,'brass'),
           (6.194,-.381,'patina'),(6.227,-.693,'bronze')],.312*pi,2.194*pi)
    for i in range(48):
        a=tau*i/48
        if 3<=i<=8:
            continue
        block(m,a,6.972,.238,.343 if i%4 else 1.02,.105,.214,'brass')
        if i%4==0:
            bullseye(m,a,7.034,.413)
            block(m,a,6.14,-.386,.829,.3,.433,'bronze')
        if i in (0,12,24,36):
            block(m,a,4.281,-.924,6.212,.488,.729,'iron')
    for s,a in ((-1,.097*pi),(1,.376*pi)):
        block(m,a,7.107,.148,1.497,.462,.719,'patina')
        for k in (0,1):
            x,y,z=pole(6.781+k*.631,a,-.212)
            m.pipe((x,y,z),pole(6.344+k*.886,a-s*(.127+k*.069),.176),.134,'brass',6,tip=.066)
    orbit(m,-.615,2.758,6.412,1.957,'brass')
    orbit(m,.986,2.118,5.692,-1.364,'gold')
    orbit(m,.069,4.908,4.005,-1.121,'patina')
    block(m,1.927,0,-.04,14.231,.247,.251,'bronze')
    globe(m,*pole(5.392,1.927,.031),.342,'pearl')
    for s in (-1,1):
        x,y,z=pole(6.79,1.927+s*.018,.14)
        m.span((x,y,z),pole(7.57,1.927+s*.083,.078),.192,.134,'gold')
    m.pipe((0,0,-3.846),(0,0,0),.824,'iron',16)
    globe(m,0,0,.586,1.472,'brass')
    m.ring(0,0,[(1.586,.579,'iron'),(1.611,.792,'brass'),
           (1.72,.811,'gold'),(1.793,.608,'bronze')],24)
    for i in range(16):
        block(m,tau*i/16,1.856,.667,.678 if i%4==0 else .327,.106,.133,'brass')


def pinion(m,x,y,r,n=18):
    """Small pinion in a separate plane from the outer wheel."""
    with m.at(x,y,0):
        m.ring(0,0,[(.679*r,-.269,'iron'),(.67*r,.211,'bronze'),(.759*r,.284,'brass'),
            (.79*r,.28,'gold'),(.932*r,.184,'patina'),(.949*r,-.212,'iron'),
            (.679*r,-.269,'bronze')],n)
        toothwork(m,r,n,0)
        for j in range(6):
            block(m,tau*j/6,.39*r,.059,.611*r,.111*r,.224,'bronze')
        m.pipe((0,0,-1.718),(0,0,.339),r*.269,'iron',8)
        boss(m,0,0,.523,.311*r)


def load(m,x,y,z,r,length):
    """Hanging brass drive weight with an iron eye and bronze straps."""
    bottom=y-length
    m.pipe((x,bottom+1.6*r,z),(x,y,z),.082,'iron',6)
    m.lathe(x,z,[(bottom-1.6*r,.084,'iron'),(bottom-1.29*r,.639*r,'bronze'),
        (bottom-r,r,'brass'),(bottom-.85*r,r,'gold'),(bottom-.643*r,.78*r,'patina'),
        (bottom+.938*r,.764*r,'bronze'),(bottom+r,r,'brass'),
        (bottom+1.287*r,r,'gold'),(bottom+1.455*r,.508*r,'bronze'),
        (bottom+1.747*r,.232*r,'iron')],8)
    for s in (-1,1):
        m.span((x+s*.427*r,bottom-r,z+.663*r),(x+s*.427*r,bottom+r,z+.663*r),
               .084,.108,'gold')


def escapement(m):
    """The common eight-spoked movement, stripped to its cogs and winding drums."""
    wheel(m,7.91)
    with m.at(0,0,-1.042):
        pinion(m,-3.984,4.084,2.371)
        pinion(m,1.467,4.458,3.192,24)
    with m.at(0,0,1.519):
        pinion(m,-3.697,.986,2.168,14)
        pinion(m,.541,3.824,2.927,20)
        pinion(m,4.413,1.809,1.527,12)
    for i,x in enumerate((-5.223,3.128)):
        m.span((0,4.141,-1.511),(x,4.141,.879),.386,.341,'iron')
        load(m,x,4.392,1.789,.621,4.269+.983*i)


def mandorla(m):
    """A ruined rose of nine cusped petals, cast in alternating red and green."""
    profile=[(5.593,-.204,'shadow'),(5.614,.12,'bronze'),
        (5.76,.291,'gold'),(5.846,.269,'brass'),(6.174,.169,'iron'),
        (6.429,.163,'wine'),(6.608,.334,'brass'),(6.773,.167,'bronze'),
        (6.91,-.239,'iron'),(5.593,-.204,'bronze')]
    arc(m,profile,-.97,1.804,24)
    arc(m,profile,2.746,tau-.993,24)
    arc(m,[(7.231,-.593,'iron'),(7.372,-.192,'brass'),
           (7.538,-.282,'patina'),(7.597,-.51,'bronze')],2.425,tau+2.118,43)
    for j in range(9):
        a=tau*(j+.21)/9
        if j==3:
            continue
        block(m,a,6.964,-.226,1.064,.335,.626,'patina')
        block(m,a,6.112,.323,1.027,.239,.271,'gold')
        if j==4:
            block(m,a,3.221,-.221,5.565,.348,.372,'iron')
            continue
        for side in (-1,1):
            prev=None
            for i in range(11):
                t=i/10
                b=a+side*.334*(sin(pi*t)**.86)*(1.177-.51*t)
                r=1.29+4.413*t
                p=pole(r,b,.084+.137*cos(pi*t))
                if prev:
                    m.span(prev,p,.294,.168,'brass' if side>0 else 'patina')
                prev=p
            m.span(pole(4.23,a,.171),pole(3.563,a+.117*side,.171),.113,.092,'gold')
            m.span(pole(2.331,a,.172),pole(3.563,a+.117*side,.172),.113,.092,'brass')
        bullseye(m,a,5.029,.246,.264)
    axle(m,1.72)
    m.ring(0,0,[(1.489,.229,'bronze'),(1.656,.461,'brass'),
        (1.775,.406,'gold'),(2.096,.18,'patina'),(2.176,-.04,'bronze')],27)
    for i in range(9):
        a=tau*(i+.21)/9
        x,y,z=pole(2.176,a,.198)
        boss(m,x,y,z,.398,'brass','wine')
    m.disk(0,0,1.051,.514,'wine',12)
    hands(m,-.376,5.453,1.189,'brass')
    boss(m,0,0,1.432,.421,'brass','pearl')


def pendulum(m):
    """Dual winding drums used to raise the long-case pendulum."""
    for x,y,r,n,drop in ((-3.594,2.638,3.966,29,4.173),(3.274,3.817,3.081,23,5.894)):
        pinion(m,x,y,r,n)
        load(m,1.34*x,y+.514,.843,.842,drop)
        m.span((0,1.977,-.814),(x,y,-.814),.696,.447,'iron')
    pinion(m,.886,-1.213,1.934)
    with m.at(0,0,-1.078):
        arc(m,[(6.132,-.273,'bronze'),(6.218,.044,'brass'),
            (6.797,.071,'patina'),(7.034,.137,'gold'),(7.219,.213,'bronze'),
            (7.341,-.136,'iron')],-.136,2.743,31)
        for i in range(14):
            angle=.193*i+.073
            block(m,angle,6.609,.114,.587,.137,.123,'brass')
        pinion(m,.183,6.153,1.581,14)
    m.pipe((0,0,-3.81),(0,0,-.206),.668,'iron',10)
    with m.at(0,0,1.168):
        m.span((0,6.978,0),(1.6,-.728,0),.339,.272,'patina')
        for x in (-.35,.35):
            m.span((x,6.263,0),(1.422+x,.332,0),.097,.143,'gold')
        with m.at(1.392,-.246,0):
            globe(m,0,0,0,1.223,'brass')
        boss(m,0,6.331,.336,.557)
    for x in (-1.137,1.137):
        m.span((x,8.231,-.923),(x*.217,6.819,1.343),.236,.237,'bronze')
    m.pipe((0,6.779,-1.029),(0,6.779,1.419),.516,'brass',8)


def zodiac(m):
    """The tide register. Six little stars follow a larger darkened sun."""
    arc(m,[(5.663,-.192,'iron'),(5.718,.123,'brass'),(5.907,.261,'gold'),
        (6.039,.116,'brass'),(6.361,.107,'enamel'),(6.558,.136,'patina'),
        (6.82,.313,'bronze'),(7.393,.262,'iron'),(7.628,.097,'brass'),
        (7.78,-.206,'patina'),(5.663,-.192,'iron')],segments=54)
    toothwork(m,8.21,54,-.061,(8,9,16,24,31))
    for j in range(6):
        a=tau*(j+.43)/6
        block(m,a,3.357,-.694,5.693,.533,.523,'iron')
        with m.at(*pole(4.177,a,.198)):
            pinion(m,0,0,1.83,16)
        for i in range(4):
            angle=a+tau*(i-1.5)/24
            block(m,angle,6.893,.294,.779,.137,.174,'gold')
            bullseye(m,angle,6.191,.221,.112)
    pinion(m,0,0,2.407,21)
    m.pipe((0,0,-3.96),(0,0,0),.783,'iron',10)
    for i in range(12):
        a=tau*i/12
        block(m,a,1.617,.547,.888,.133,.131,'brass')
    globe(m,0,0,.76,1.114,'enamel')


INSTRUMENTS=(calendar,armillary,escapement,mandorla,pendulum,zodiac)
