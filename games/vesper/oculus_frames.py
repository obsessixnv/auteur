"""Stone clock cases and the passages that service the moving parts.

The winding ports point towards the court (+Z). The steel axle is carried
in the rear crosshead. The hood is a true two-centred arch of voussoirs.
"""
from math import acos, cos, pi, sin, tau

from keep_march_clock import quatrefoil
from keep_march_patina import Patina
from keep_march_ranges import gable, window
from keep_mesh import fleche


def rail(m,x,y,z,width,height=1.263):
    m.box((x,y+.151,z),(width,.162,.194),'stone')
    m.box((x,y+height,z),(width,.089,.148),'lead')
    posts=round(width/.609)
    for i in range(posts+1):
        a=x+width*(i/posts-.5)
        r=.131 if i%4==0 else .069
        m.box((a,y+.5*height,z),(r,height,r),'iron')


def knot(m,x,y,z,w,shape='gold'):
    """A wrought finial with a pierced lozenge and a crest."""
    m.lathe(x,z,[(y-.135*w,.243*w,'lead'),(y+.523*w,.149*w,'iron'),
        (y+.663*w,.226*w,shape),(y+.821*w,.134*w,'iron'),
        (y+2.598*w,.054*w,'copper'),(y+3.173*w,.02*w,shape)],6)
    for s in (-1,1):
        p=x+s*.529*w,y+1.452*w,z
        m.span((x,y+.732*w,z),p,.081*w,.101*w,shape)
        m.span(p,(x,y+2.321*w,z),.072*w,.084*w,shape)


def beacon(m,x,y,z,width,high,glass,posts=False):
    """Octagonal lead roof on a lantern with thin caps and angle rolls."""
    w=width
    m.lathe(x,z,[(y-.415,w*.922,'stone'),(y,w*1.126,'shadow'),
        (y+.164,w*1.142,'ivory'),(y+.294,w*.882,'copper'),
        (y+high*.476,w*.861,'shadow'),(y+high*.507,w*1.031,'stone'),
        (y+high*.541,w*1.156,'lead'),(y+high*.562,w*1.138,'copper'),
        (y+high*.681,w*.681,'slate'),(y+high*.972,w*.169,'slate'),
        (y+high,w*.222,'gold')],8)
    for i in range(8):
        if i in (3,4,5):
            continue
        with m.at(x,y,z,i*tau/8):
            window(m,0,.473,w*.819,w*.251,high*.442-.496,glass if i%3!=1 else 'black',0)
            if posts:
                m.lathe(.364*w,.803*w,[(.227,.183,'shadow'),(high*.441,.146,'stone'),
                    (high*.484,.228,'ivory'),(high*.521,.212,'shadow')],6)
    knot(m,x,y+high,z,w*.443)


def derrick(m,x,y,z,reach,drop):
    """A short timber shear and iron-sheathed winding drum."""
    s=1 if reach>0 else -1
    m.box((x,y+2.165,z),(.397,5.816,.424),'wood')
    m.box((x+.462*reach,y+3.384,z),(abs(reach)*1.264,.366,.382),'wood')
    m.span((x,y+.243,z),(x+reach*.797,y+3.318,z),.361,.304,'wood')
    m.span((x,y+4.916,z),(x+reach,y+3.381,z),.061,.071,'iron')
    for h in (.344,3.027,3.777,4.71):
        m.box((x,y+h,z),(.466,.159,.503),'iron')
    for t in (-1,1):
        px=x+reach+.134*s*t
        m.span((px,y+3.479,z),(px,y-drop,z),.06,.062,'iron')
    px=x+reach
    m.pipe((px,y+3.471,z-.313),(px,y+3.471,z+.342),.291,'copper',8)
    m.lathe(px,z,[(y-drop-.864,.164,'copper'),(y-drop-.672,.387,'iron'),
            (y-drop-.169,.351,'wood'),(y-drop+.192,.161,'iron')],6)


def scaffold(m):
    """Crosshead, braced axle tenon and iron service platform."""
    m.box((0,-7.711,-1.976),(2.624,21.492,2.117),'shadow')
    m.box((0,2.494,-1.946),(17.319,1.377,1.434),'iron')
    m.box((0,3.519,-2.047),(18.094,.644,1.596),'wood')
    m.box((0,3.102,-1.46),(3.424,2.764,2.121),'iron')
    for s in (-1,1):
        m.span((s*.446,-5.91,-2.039),(s*8.112,2.129,-2.039),.721,.786,'wood')
        m.span((s*5.668,-4.304,-1.853),(s*2.114,3.079,-1.853),.524,.347,'iron')
        m.box((s*1.39,3.219,-1.118),(.182,2.8,1.611),'copper')
        m.box((s*5.576,3.014,-1.876),(.394,2.136,1.994),'iron')
    m.box((0,4.072,-3.117),(18.033,.377,2.676),'wood')
    rail(m,0,4.268,-4.382,18.007)


def supports(m,kind):
    """Substantial buttresses and recessed doorways at catwalk level."""
    scaffold(m)
    for s in (-1,1):
        x=s*9.472
        m.box((x,-5.048,-1.319),(2.911,25.223,4.376),'shadow')
        m.box((x+s*.745,-7.357,-2.668),(2.737,25.317,5.002),'stone')
        for h in (-2.176,1.916,6.869):
            m.box((x,h,-1.278),(3.091,.267,4.679),'stone')
            m.box((x,h+.246,-1.226),(3.298,.229,4.873),'ivory')
            m.box((x,h+.461,-1.29),(3.105,.223,4.519),'shadow')
        for side in (-1,1):
            m.lathe(x+side*1.319,.838,[(-9.037,.371,'shadow'),(1.717,.417,'stone'),
                (2.136,.604,'ivory'),(2.684,.451,'moss'),(3.128,.391,'stone'),
                (3.413,.514,'shadow'),(3.697,.433,'stone'),(6.411,.326,'stone'),
                (6.704,.558,'ivory'),(7.416,.421,'stone'),(8.12,.361,'lead')],6)
        m.box((x-s*.478,7.166,.874),(3.041,.268,.932),'wood')
        m.box((x-s*.317,7.445,.91),(3.488,.168,1.171),'lead')
        window(m,x,2.691,.931,.893,3.674,'amber' if kind in (0,5) else 'black',2)
        m.box((x,2.61,1.057),(2.702,.227,1.029),'stone')
        for dx in (-.962,.962):
            m.span((x+dx,1.57,.82),(x+dx,2.509,1.386),.217,.249,'stone')
        # The banner poles lie at z 2.22, with their sockets in this frame.
        for dx in (-1.303,1.303):
            m.span((s*8.96+dx,7.191,.204),(s*8.96+dx,7.191,2.301),.137,.121,'iron')


def vault(m,side,top,pieces,*,lost=False):
    """Each voussoir has its own joints, dressed edge and a projecting key."""
    half=8.273
    spring=3.271
    center=((top-spring)**2-half**2)/(2*half)
    def p(i,r,z):
        radius=half+center+r
        a=acos(center/radius)*i/16
        return side*(radius*cos(a)-center),spring+radius*sin(a),z
    # Deep stone pockets under a thinner metal hood. The broken side exposes
    # worn timber lifting sockets and a second run of narrow iron ribs.
    for i in range(pieces):
        t=i+.021
        u=i+.982
        key=i in (0,5,10,15)
        depth=.099*cos(i*27.487)
        a=.174 if key else 0
        profile=[(-a,-2.43,'iron'),(-a,.169+depth,'shadow'),(.069,.302+depth,'stone'),
             (.228,.302+depth,'ivory'),(.301,.172,'moss'),(.927,.16+depth,'stone'),
             (1.057,.286+depth,'ivory'),(1.161,.281+depth,'stone'),(1.278,.121,'moss'),
             (1.357,-2.43,'shadow'),(-a,-2.43,'stone')]
        for (r,z,_),(rr,zz,mat) in zip(profile,profile[1:]):
            m.face([p(t,r,z),p(t,rr,zz),p(u,rr,zz),p(u,r,z)][::side],mat)
        for t0,orient in ((t,side),(u,-side)):
            m.face([p(t0,-a,-2.43),p(t0,1.357,-2.43),p(t0,1.357,.123),
                    p(t0,-a,.181)][::orient],'shadow')
        if key:
            x,y,z=p(i+.5,.616,.231+depth)
            m.ring(x,y,[(.106,z,'shadow'),(.21,z+.263,'gold'),(.269,z-.138,'copper')],8)
        if i in (2,6,9,12):
            x,y,z=p(i+.5,1.277,-.247)
            fleche(m,x,y-.41,z,.346,.81+.261*(i%3)+.746,'copper',6)
    length=min(16,pieces+(2 if lost else 0))
    for k in range(length):
        for r,z,width,mat in ((.194,.367,.109,'gold'),(1.303,-.137,.212,'lead'),
                             (1.221,-2.311,.242,'iron')):
            m.span(p(k,r,z),p(k+1,r,z),width,width,mat)
    if lost:
        x,y,z=p(pieces,1.304,-.094)
        m.span((x,y,z),(x-side*1.323,y-1.812,z+.649),.217,.243,'wood')
        x,y,z=p(pieces-1,.242,.051)
        m.span((x,y,z),(x-side*.447,y-1.923,z+.337),.048,.06,'iron')
        m.span((x-side*.447,y-1.923,z+.337),(x-side*.451,y-3.416,z+.442),.047,.048,'iron')


def crest(m,h):
    """A quatrefoil in a broad pierced keystone, with a gilt hinge below."""
    with m.at(0,h,-.571):
        m.pane(0,1.096,-1.221,1.431,.893,2.994,'shadow')
        m.arch(0,-1.262,1.433,.893,2.994,[(0,-.268,'black'),(0,1.244,'moss'),
            (.124,1.523,'ivory'),(.214,1.473,'stone'),(.31,1.345,'copper'),
            (.428,1.582,'gold'),(.532,1.443,'lead'),(.554,-.258,'shadow')],7)
        quatrefoil(m,0,.511,1.193,1.092,'red')
        m.box((0,-1.384,.546),(4.221,.342,2.283),'stone')
        m.box((0,-1.612,.55),(3.727,.171,2.079),'copper')
        for s in (-1,1):
            fleche(m,s*1.744,-.079,1.044,.443,3.111,'lead',6)
        knot(m,0,3.23,.846,1.149)


def winding(m):
    """The rain cover above the winding drums is held by two oak hammer beams."""
    for side in (-1,1):
        x=side*8.981
        for z in (.081,-3.241):
            m.box((x,8.94,z),(.607,8.024,.601),'wood')
            m.span((x,8.297,z),(side*5.638,11.413,z),.593,.548,'wood')
            m.span((side*6.112,10.994,z),(side*7.913,11.261,z),.162,.237,'iron')
            for h in (8.127,9.241,10.73,11.441):
                m.box((x,h,z),(.744,.176,.782),'iron')
        m.span((x,11.093,-1.701),(side*.341,14.986,-1.701),.507,.328,'wood')
        m.span((x,7.534,-1.701),(x,11.234,1.551),.327,.354,'wood')
    m.box((0,11.603,-1.428),(20.727,.657,5.857),'wood')
    m.box((0,12.213,-1.437),(21.487,.614,6.211),'stone')
    m.box((0,14.026,-1.884),(19.326,3.197,4.768),'shadow')
    with m.at(0,0,-1.911):
        gable(m,10.32,3.381,4.713,15.567)
    for i in range(-4,5):
        x=i*2.158
        window(m,x,12.781,.527,.637,2.313,'amber' if i in (-4,-3,1) else 'black')
        m.box((x-.983,13.968,.697),(.177,3.015,.402),'wood')
        m.span((x-.711,11.694,.372),(x-.711,12.302,1.519),.27,.211,'wood')
    rail(m,0,12.523,1.52,20.916)
    for x in (-7.15,-3.728,.917,5.289):
        m.box((x,18.466,-2.079),(1.386,5.831,1.324),'shadow')
        m.box((x,21.118,-2.079),(1.577,.42,1.513),'stone')
        for i in (-1,1):
            m.lathe(x+.311*i,-2.087,[(21.248,.323,'shadow'),
                (21.311,.269,'copper'),(21.972+.178*i,.232,'iron')],7)
    derrick(m,-7.767,12.492,1.233,4.452,3.413)


def tracery(m):
    """A slender arcade bridges the wider opening of the rose."""
    for s in (-1,1):
        m.arch(4.278*s,2.448,3.872,6.182,11.822,[(0,-2.872,'shadow'),(0,-1.782,'stone'),
             (.131,-1.64,'ivory'),(.289,-1.714,'moss'),(.421,-1.329,'stone'),
             (.473,-2.724,'shadow')],8)
        m.span((.27*s,4.182,-2.461),(4.172*s,11.181,-2.458),.138,.284,'iron')
    m.box((0,7.664,-2.421),(1.009,11.836,1.744),'stone')
    m.ring(0,11.326,[(1.792,-2.773,'shadow'),(1.83,-1.431,'stone'),
        (1.98,-1.277,'ivory'),(2.228,-1.315,'stone'),(2.412,-2.616,'shadow')],20)
    quatrefoil(m,0,11.326,-1.311,1.744,'amber')


def housing(kind):
    m=Patina()
    supports(m,kind)
    if kind==2:
        winding(m)
        return m
    top=(13.21,14.17,0,15.211,14.866,13.725)[kind]
    if kind==3:
        tracery(m)
    for side in (-1,1):
        limit={1:(5,9),5:(8,6)}.get(kind,(16,16))[side>0]
        vault(m,side,top,limit,lost=limit<16)
        x=side*9.551
        if side==-1 and kind in (1,4):
            derrick(m,x,7.734,.119,-side*3.217,2.115)
        elif kind in (0,3,4):
            beacon(m,x,7.327,-.966,1.344,6.147+(side==1)*.706,
                   'amber' if kind!=3 else 'red')
        else:
            fleche(m,x,7.114,-1.103,1.46,6.118+.857*side,'copper')
        if kind in (0,4):
            # Segmented bronze lightning conductors sag over the clock doors.
            def stay(t):
                return x*t,top+3.399-(top-8.772)*t-4.611*t*(1-t),-.087
            for i in range(11):
                m.span(stay(i/11),stay((i+1)/11),.049,.073,'iron')
    if kind in (0,4):
        crest(m,top)
    elif kind==3:
        # The western rose lost its finial with the quadrant below. The bare
        # keystone sits behind the pilgrim at the close of the story.
        m.lathe(0,-.934,[(top-.748,.394,'shadow'),(top+.116,.898,'stone'),
            (top+.379,.974,'ivory'),(top+.674,.631,'moss'),
            (top+1.137,.497,'stone'),(top+1.495,.129,'lead')],6)
    else:
        m.span((-9.014,8.467,-2.428),(9.198,7.574,-2.438),.264,.356,'iron')
        m.span((8.907,10.896,-1.91),(-9.006,9.563,-1.791),.186,.179,'lead')
    return m


def mount(s,kind,position,yaw):
    name='horologium_'+str(kind)
    if name not in s.keep.built:
        housing(kind).export(name,'Stone clock case and winding gallery')
        s.keep.built.add(name)
    return s.emit('keep_'+name,position,yaw=yaw,glow=(3.47,1.892,1.125))
