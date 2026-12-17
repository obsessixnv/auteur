"""West bell cage and the keeper's observatory above the chapter gate."""
from math import cos,pi,sin,tan,tau
from random import Random

from keep_mesh import fleche,lancet,pointed,radial
from keep_march_stone import Ashlar
from keep_march_quarry import Quarry,stretchers
from keep_march_patina import Patina
from keep_march_vigils import halo,cloth
from keep_march_ranges import window


FACE=4.076
FRONT=FACE*tan(pi/8)


def reveal(m,z,w,foot,half,spring,apex,top):
    """Sunken windows cut straight through the front layer of ashlar."""
    arc=[(half,foot)]+pointed(half,spring,apex,n=10)
    for sign in (-1,1):
        for (u,y),(v,h) in zip(arc,arc[1:]):
            m.face([(sign*u,y,z),(sign*w,y,z),(sign*w,h,z),(sign*v,h,z)][::sign])
    m.face([(-w,apex,z),(w,apex,z),(w,top,z),(-w,top,z)])
    m.arch(0,foot,half,spring,apex,[(0,z-.491,''),(0,z,'')],10)
    m.face([(-half,foot,z),(half,foot,z),(half,foot,z-.49),(-half,foot,z-.49)])


def plinth():
    m=Quarry(119)
    radius=FACE/cos(pi/8)
    m.lathe(0,0,[(-29.811,5.121,''),(-2.861,4.927,''),(.923,4.812,''),
        (2.016,radius,''),(6.449,radius,'')])
    m.lathe(0,0,[(6.417,3.813,''),(19.8,3.813,'')])
    for i in range(8):
        with m.at(0,0,0,tau*i/8):
            if i in (0,1,2,6,7):
                reveal(m,FACE,FRONT,6.449,1.243,13.418,15.872,19.8)
            else:
                m.face([(-FRONT,6.437,FACE),(FRONT,6.437,FACE),
                        (FRONT,19.8,FACE),(-FRONT,19.8,FACE)])
        with m.at(0,0,0,tau*(i+.5)/8):
            for y,h,w,z,d in ((-10.524,24.721,1.424,4.799,1.519),
                              (3.616,3.696,1.055,4.751,1.331),
                              (11.54,12.524,.862,4.393,1.144),
                              (18.313,2.528,.799,4.704,1.292)):
                m.box((0,y,z),(w,h,d))
    m.lathe(0,0,[(18.226,4.386,''),(19.131,4.777,''),(19.801,4.855,'')])
    m.box((0,-.013,5.035),(2.914,1.581,2.561))
    m.box((0,3.234,4.381),(2.431,5.174,.841))
    # Salt at the outer angles and stained beds below the water tables.
    for i in range(-2,2):
        with m.at(0,0,0,tau*(i+.5)/8):
            for j in range(5):
                mat=m.rng.choice(('sill','slate','moss','stain','stone'))
                stretchers(m,-.708,.708,.181+.368*j,5.628,.355,.175,1+j%2,(mat,))
            m.stone(0,1.998,5.735,1.581,.294,.237,'sill',.024,chip=.079)
            for x in (-.371,.371):
                m.stone(x,2.176,5.681,.664,.142,.289,'stain',.011)
    for i in (-2,-1,1,2):
        with m.at(0,0,0,tau*i/8):
            for sign in (-1,1):
                m.stone(sign*.652,2.548,4.43,1.069,.168,.218,'sill',.019)
                m.stone(sign*.652,2.39,4.272,1.004,.172,.31,'stain',.014)
    # The plinth is already solid. These weatherings cover its straight returns.
    for y,h,front,d,n in ((.172,.237,6.432,.139,3),(.72,.128,6.464,.143,2)):
        stretchers(m,-1.538,1.538,y,front,h,d,n,('stain','moss','sill'),bevel=.014)
        for side in (-1,1):
            with m.at(1.471*side,0,5.041,side*pi/2):
                stretchers(m,-1.301,1.301,y,.103,h,.18,2,('moss','sill','stone'))
    return m


def quatrefoil(m,x,y,z,r,glow='black',*,raised=False):
    """A four-lobed piercing set into a cusped light."""
    m.disk(x,y,z,r,'black',20)
    halo(m,x,y,z+.036,r,'stone',18)
    for j in range(4):
        a=tau*j/4+pi/4
        dx=x+r*.431*sin(a)
        dy=y+r*.431*cos(a)
        m.disk(dx,dy,z+.027,r*.326,glow,10)
        halo(m,dx,dy,z+.049,r*.349,'copper',9)
    if raised:
        m.pipe((x,y,z-.011),(x,y,z+.077),r*.178,'gold',8,tip=r*.153)
    else:
        m.disk(x,y,z+.077,r*.173,'gold',8)


def lancets(m,pair,*,raised=False):
    """Two stories of leaded panes per light keep the quarry size physical."""
    z=FACE-.443
    m.pane(0,z-.03,6.447,1.269,13.411,15.916,'black',9)
    for i,side in enumerate((-1,1)):
        x=.602*side
        for j in range(4):
            y=6.548+j*1.353
            m.face([(x-.534,y,z),(x+.534,y,z),(x+.534,y+1.366,z),
                (x-.534,y+1.366,z)],pair[i] if j or i==0 else 'black')
            m.box((x,y+.067,z+.061),(1.142,.092,.146),'iron')
        m.pane(x,z,11.947,.541,12.458,13.494,pair[i],6)
        m.arch(x,6.473,.523,12.451,13.493,[(0,z,'black'),(.044,z+.229,'stone'),
            (.104,z+.201,'shadow'),(.127,z-.039,'moss')],6)
        m.box((x,9.662,z+.109),(.047,6.259,.094),'copper')
    quatrefoil(m,0,13.898,z+.037,.763,pair[0],raised=raised)
    m.arch(0,6.447,1.241,13.418,15.872,[(0,FACE-.502,'shadow'),
        (0,FACE+.039,'shadow'),(.058,FACE+.101,'stone'),(.146,FACE+.076,'ivory'),
        (.201,FACE+.146,'shadow'),(.287,FACE+.172,'stone'),(.331,FACE-.052,'moss')],8)
    m.box((0,6.413,3.95),(2.882,.147,.872),'stone')
    m.box((0,6.283,4.023),(3.069,.114,1.014),'ivory')
    for s in (-1,1):
        m.span((s*1.575,13.647,4.235),(0,17.177,4.237),.19,.34,'shadow')
        m.span((s*1.542,13.858,4.358),(0,17.414,4.358),.095,.148,'ivory')
        for i in range(4):
            x=s*(1.412-i*.364)
            y=17.332-2.283*abs(x)
            m.pipe((x,y,4.372),(x+s*.131,y+.313,4.415),.102,'stone',5,tip=.041)


def mourner(m):
    """A weathered tomb effigy carrying a miniature model of the lost sanctuary."""
    rings=[(.877,1.011,.517,.046),(1.124,.942,.531,.031),
           (1.285,.836,.442,-.05),(1.863,.761,.371,-.132),
           (2.394,.642,.337,-.162),(2.918,.511,.322,-.131),
           (3.413,.639,.396,-.098),(3.821,.751,.402,-.054),
           (4.067,.686,.349,-.051),(4.282,.468,.241,.077)]
    prev=None
    n=42
    for y,rx,rz,k in rings:
        edge=[]
        for i in range(n):
            t=tau*i/n
            crease=1+.113*sin(11*t+1.045*y)+.087*sin(7*t-1.339*y)
            edge.append((rx*crease*sin(t),y+.033*sin(t*4+.471*y),5.231+k+rz*crease*cos(t)))
        if prev:
            for i in range(n):
                mat='stone' if i%7 else 'moss'
                m.fold([prev[i-1],prev[i],edge[i],edge[i-1]],mat)
        prev=edge
    # Hood and recessed veil. The figures have no eyes.
    m.lathe(0,5.368,[(4.023,.517,'moss'),(4.321,.512,'stone'),
            (4.667,.437,'stone'),(4.891,.237,'ivory'),(5.169,.041,'stone')],11)
    m.pane(0,5.876,4.177,.273,4.521,4.883,'black',8)
    m.arch(0,4.117,.274,4.523,4.887,[(0,5.881,'black'),(.08,5.982,'shadow'),
        (.135,6.011,'ivory'),(.227,5.762,'stone'),(.267,5.203,'moss')],7)
    m.box((0,4.471,5.889),(.44,.043,.152),'shadow')
    for j in range(-2,3):
        m.pipe((j*.079,4.614-.044*abs(j),5.918),
               (j*.067,4.189,5.951),.035,'shadow',5,tip=.021)
    for s in (-1,1):
        shoulder=(s*.613,3.901,5.272)
        elbow=(s*.762,3.032,5.485)
        hand=(s*.476,3.117,5.927)
        m.pipe(shoulder,elbow,.262,'stone',9,tip=.319)
        m.pipe(elbow,hand,.348,'stone',9,tip=.191)
        for i in range(4):
            t=.054+i*.061
            # A narrowing pleat at each cuff.
            m.pipe((s*(.477+t*.59),3.117-.023*i,5.901-.068*i),
                   (s*(.524+t*.476),3.087-.019*i,5.961-.068*i),
                   .244+.015*i,'ivory' if i in (0,2) else 'stone',10)
        for i in range(6):
            a=(i-.5)*.136
            b=(i+.5)*.136
            m.pipe((s*(.041+.643*sin(a)),2.291+.447*a*a,5.694-.111*a),
                   (s*(.041+.643*sin(b)),2.291+.447*b*b,5.694-.111*b),.032,'gold',5)
        for j in range(4):
            m.pipe((s*(.533-.016*j),3.037+j*.056,5.981),
                   (s*(.326-.009*j),3.011+j*.056,6.198),.044,'ivory',6,tip=.029)
        m.span((s*.399,4.117,5.623),(0,3.744,5.671),.068,.073,'copper')
        m.pipe((s*.61,3.796,5.487),(s*.768,1.598,5.151),.097,'ivory',7,tip=.163)
        m.span((s*.481,2.528,5.616),(s*.651,3.206,5.682),.043,.061,'lead')
    halo(m,0,2.143,5.689,.147,'gold',12)
    m.pipe((0,2.151,5.68),(0,1.817,5.689),.027,'copper',6)
    m.pipe((0,1.859,5.623),(0,1.859,5.722),.075,'ivory',8,tip=.063)
    for j in range(7):
        x=(j-3)*.131
        m.box((x,3.181,6.244),(.106,.092,.057),'shadow')
        m.pipe((x,3.181,6.231),(x,3.181,6.286),.033,'gold',6,tip=.024)
    m.box((0,3.143,5.889),(.931,.167,.691),'ivory')
    m.box((0,3.618,6.109),(.631,.044,.057),'lead')
    m.box((0,3.486,5.894),(.548,.592,.412),'stone')
    m.pane(0,6.105,3.236,.107,3.491,3.687,'black',4)
    # The sanctuary in the effigy's hands has a tiny copy of the portal.
    m.arch(0,3.235,.108,3.491,3.687,[(0,6.093,'shadow'),(.013,6.136,'ivory'),
           (.043,6.138,'gold'),(.065,6.081,'copper')],4)
    for s in (-1,1):
        m.box((s*.208,3.437,6.092),(.043,.431,.091),'ivory')
        m.span((s*.268,3.534,6.03),(0,3.756,6.03),.187,.036,'copper')
        m.box((s*.068,3.387,6.121),(.012,.311,.031),'gold')
    for s in (-1,1):
        m.lathe(s*.336,5.899,[(3.233,.131,'stone'),(3.736,.116,'ivory'),
                (3.766,.158,'gold'),(4.311,.018,'copper')],6)
    fleche(m,0,3.732,5.927,.29,.754,'copper',6)
    halo(m,0,4.638,5.047,.836,'copper',28)
    for i in range(11):
        a=(i-5)*.242
        m.pipe((.789*sin(a),4.638+.789*cos(a),5.045),
               (.948*sin(a),4.638+.948*cos(a),5.061),.036,'gold',5,tip=.012)


def plinth_trim():
    m=Patina()
    for y,r in ((.034,4.907),(.794,4.829),(2.023,4.48),(5.744,4.522),(17.65,4.526)):
        m.lathe(0,0,[(y,r,'moss'),(y+.116,r+.218,'shadow'),
               (y+.238,r+.257,'stone'),(y+.321,r+.138,'ivory'),
               (y+.386,r-.071,'moss')],caps=False)
    m.lathe(0,0,[(18.886,4.651,'moss'),(19.193,4.998,'shadow'),
            (19.313,5.046,'stone'),(19.416,4.839,'lead'),
            (19.601,5.214,'stone'),(19.79,5.264,'ivory'),(19.86,5.037,'lead')])
    panes=(('red','red'),('black','amber'),('red','black'),('amber','black'),('black','black'))
    for i in range(-2,3):
        with m.at(0,0,0,tau*i/8):
            lancets(m,panes[i],raised=True)
            if i:
                for s in (-1,1):
                    window(m,s*.652,2.644,FACE,.317,2.331,'amber' if i==s else 'black',1)
                m.pipe((1.355,.829,4.236),(1.355,6.285,4.236),.092,'copper',7)
                for y in (1.12,2.474,4.494,6.029):
                    m.pipe((1.355,y,4.236),(1.355,y+.104,4.236),.111,'lead',6)
            for x in (-1.229,-.615,0,.615,1.229):
                m.span((x,18.149,4.048),(x,19.268,4.551),.263,.421,'shadow')
                m.box((x,19.102,4.49),(.379,.229,.441),'stone')
    for i in range(-2,2):
        with m.at(0,0,0,tau*(i+.5)/8):
            m.box((0,1.992,4.881),(1.584,.293,1.659),'stone')
            m.box((0,2.184,4.865),(1.391,.14,1.591),'ivory')
            for x in (-.371,.371):
                m.lathe(x,5.27,[(2.172,.191,'shadow'),(2.373,.219,'stone'),
                    (2.513,.164,'ivory'),(5.187,.144,'stone'),
                    (5.27,.271,'ivory'),(5.479,.266,'moss')],7)
                m.lathe(x,4.986,[(5.374,.231,'stone'),(5.686,.152,'ivory'),
                    (16.753,.138,'stone'),(17.326,.293,'ivory')],7)
            m.box((0,5.661,4.931),(1.249,.493,1.367),'shadow')
            m.box((0,5.914,4.922),(1.374,.168,1.483),'ivory')
            m.pipe((0,5.438,5.497),(0,5.213,6.423),.166,'copper',6,tip=.113)
            m.disk(0,5.211,6.42,.09,'black',8)
            m.box((0,17.813,4.747),(1.081,.939,1.364),'stone')
            fleche(m,0,17.989,5.173,.533,5.006,'stone',6)
    for y,w,d,h,mat in ((.17,3.079,2.671,.232,'moss'),(.473,2.964,2.536,.441,'shadow'),
                       (.729,3.109,2.724,.132,'ivory'),(.836,2.663,2.459,.161,'stone')):
        m.box((0,y,5.08),(w,h,d),mat)
    m.pane(0,4.819,.947,1.017,4.261,5.887,'black')
    m.arch(0,.881,1.038,4.233,5.921,[(0,4.712,'shadow'),(.121,5.029,'stone'),
             (.189,5.114,'ivory'),(.267,5.012,'stone'),(.363,4.229,'moss')],7)
    mourner(m)
    m.box((0,.452,6.357),(2.842,.308,.112),'moss')
    for i in range(9):
        x=(i-4)*.308
        pts=[(x-.137,.451,6.424),(x,.559,6.424),(x+.137,.451,6.424),(x,.341,6.424)]
        m.face(pts[::-1],'shadow')
        for j in range(4):
            m.span(pts[j-1],pts[j],.031,.043,'copper' if i%2 else 'ivory')
        if i%2==0:
            m.pipe((x,.451,6.38),(x,.451,6.466),.063,'copper',8,tip=.045)
            m.ring(x,.451,[(.046,6.434,'iron'),(.051,6.46,'gold'),
                   (.068,6.448,'gold'),(.078,6.39,'iron')],8)
    for sign in (-1,1):
        m.box((sign*1.424,.452,5.063),(.139,.36,2.391),'moss')
        for j in range(7):
            m.box((sign*1.502,.442,4.117+j*.361),(.107,.381,.137),'stone')
    for s in (-1,1):
        x=s*1.17
        m.lathe(x,5.439,[(.847,.211,'stone'),(1.217,.206,'shadow'),
            (1.371,.119,'ivory'),(4.181,.119,'stone'),(4.378,.217,'ivory')],7)
        fleche(m,x,4.336,5.454,.357,2.429,'stone',6)
        m.span((s*1.309,4.471,5.289),(0,6.623,5.294),.157,.421,'stone')
        m.span((s*1.288,4.681,5.466),(0,6.744,5.459),.096,.117,'ivory')
    return m


def opening():
    """An open chamber with an ashlar web above the eight pointed openings."""
    m=Ashlar()
    m.lathe(0,0,[(-.06,5.032,''),(.628,4.708,''),(.836,4.612,'')])
    for i in range(8):
        with m.at(0,0,0,tau*i/8):
            w=4.011*tan(pi/8)
            arc=pointed(1.239,4.44,6.42,n=6)
            for s in (-1,1):
                for (u,y),(v,h) in zip(arc,arc[1:]):
                    for z,sense in ((4.011,1),(3.262,-1)):
                        m.face([(s*u,y,z),(s*w,y,z),(s*w,h,z),(s*v,h,z)][::s*sense])
            m.arch(0,4.44,1.239,4.44,6.42,[(0,3.226,''),(0,4.011,'')],6)
        with m.at(0,0,0,tau*(i+.5)/8):
            m.box((0,2.966,3.91),(.986,4.714,1.103))
    m.lathe(0,0,[(6.414,4.427,''),(6.648,4.69,''),(7.397,4.76,'')])
    return m


def chime(m,heavy=True):
    """Hollow cast bell and the oak headstock on its bearing blocks."""
    m.box((0,6.176,0),(7.843,.381,.531),'wood')
    m.box((0,5.791,0),(3.449,.514,.764),'wood')
    for s in (-1,1):
        m.box((s*1.231,5.948,0),(.156,.976,.886),'iron')
        m.pipe((s*1.273,5.691,.293),(s*.623,4.968,.318),.086,'copper',6)
        m.span((s*1.369,6.219,.017),(s*3.556,4.424,.621),.203,.235,'wood')
    m.lathe(0,0,[(1.393,2.349,'iron'),(1.457,2.417,'gold'),(1.598,2.387,'copper'),
        (1.632,2.217,'gold'),(1.816,1.985,'copper'),(2.161,1.764,'gold'),
        (2.841,1.497,'copper'),(3.88,1.301,'copper'),(4.451,1.289,'copper'),
        (4.528,1.347,'gold'),(4.676,1.346,'copper'),(4.727,1.291,'gold'),
        (4.971,1.117,'copper'),(5.117,.679,'copper'),(5.186,.622,'gold'),
        (5.536,.281,'iron')],20,caps=False)
    m.lathe(0,0,[(4.716,.217,'black'),(4.573,.967,'black'),
             (2.726,1.289,'shadow'),(1.615,1.919,'black'),
             (1.424,2.151,'copper'),(1.39,2.354,'gold')],20,caps=False)
    m.lathe(0,0,[(.732,.089,'iron'),(.872,.272,'copper'),
                 (1.134,.361,'iron'),(1.462,.156,'copper'),(5.21,.081,'iron')],8)
    if heavy:
        for i in range(14):
            with m.at(0,0,0,tau*i/14):
                m.pipe((0,2.594,1.593),(0,4.04,1.314),.032,'gold',5)
                for side in (-1,1):
                    end=(.234*side,3.697,1.34)
                    m.span((0,2.814,1.514),end,.037,.054,'gold')
                    m.span(end,(0,4.013,1.321),.031,.057,'gold')
        for s in (-1,1):
            m.pipe((s*1.568,6.025,.485),(s*2.827,.207,1.626),.04,'wood',6)


def cage(heavy):
    m=Patina()
    chime(m,heavy)
    # Set the lamps behind the ropes so the unlit bell and its projecting
    # bearing blocks remain dark against warm light from the inner gallery.
    for sign in (-1,1):
        x=sign*1.972
        m.pipe((x,5.931,.622),(x,3.876,.621),.026,'iron',6)
        m.span((x,5.926,.641),(x*.663,5.791,.412),.122,.096,'wood')
        m.lathe(x,.622,[(3.089,.036,'copper'),(3.213,.283,'lead'),
             (3.327,.357,'gold'),(3.869,.329,'amber' if heavy else 'red'),
             (3.934,.361,'lead'),(4.152,.031,'copper')],6)
    if heavy:
        m.lathe(0,0,[(1.794,2.089,'gold'),(1.881,2.054,'ember'),
                (1.944,1.969,'lead')],20,caps=False)
    for i in range(8):
        with m.at(0,0,0,tau*i/8):
            m.arch(0,.841,1.243,4.44,6.42,[(0,3.226,'shadow'),
                (0,4.063,'moss'),(.083,4.211,'stone'),(.161,4.228,'ivory'),
                (.277,4.062,'shadow'),(.389,4.19,'stone'),(.406,3.966,'moss')],6)
            m.box((0,.963,4.121),(3.178,.127,.493),'stone')
            m.box((0,1.429,4.097),(3.366,.089,.147),'lead')
            for j in range(7):
                m.box(((j-3)*.417,1.208,4.059),(.087,.416,.143),'iron')
            for x in (-1.239,-.618,0,.618,1.239):
                m.box((x,6.974,4.242),(.239,.439,.271),'shadow')
        with m.at(0,0,0,tau*(i+.5)/8):
            m.lathe(0,4.392,[(.639,.653,'shadow'),(.978,.674,'stone'),
                    (1.576,.527,'stone'),(1.722,.614,'ivory'),(1.792,.432,'shadow'),
                    (4.132,.389,'stone'),(4.341,.562,'moss'),(4.443,.627,'stone'),
                    (4.688,.639,'ivory'),(4.79,.511,'shadow'),(6.582,.478,'stone')],7)
            for x in (-.297,.297):
                m.pipe((x,.823,4.732),(x,4.367,4.732),.114,'ivory',6)
            fleche(m,0,4.681,4.668,.473,4.977,'stone',7)
    for y,r in ((.632,4.877),(6.398,4.671),(7.037,4.914)):
        m.lathe(0,0,[(y,r-.133,'shadow'),(y+.105,r,'stone'),(y+.228,r,'ivory'),
                    (y+.324,r-.178,'moss')],8,caps=False)
    return m


def dial_base():
    m=Ashlar()
    m.lathe(0,0,[(-.015,4.611,''),(.611,4.411,''),(6.839,4.411,''),(7.4,4.871,'')])
    for i in range(4):
        with m.at(0,0,0,i*pi/2):
            m.box((0,3.732,3.411),(5.263,6.653,1.714))
            for s in (-1,1):
                m.box((s*2.531,3.629,3.744),(.469,6.336,1.559))
    return m


def dial(m):
    """The eclipse has jammed the gilded calendar part way through a turn."""
    h,z=3.756,4.316
    m.disk(0,h,z,2.477,'black',40)
    # A thin band of backlit horn around the astronomical calendar.
    # The hour hand crosses in front of it and takes a silhouette.
    m.ring(0,h,[(1.718,z+.016,'black'),(1.871,z+.018,'amber')],48)
    m.ring(0,h,[(.361,z+.015,'black'),(.676,z+.016,'red')],32)
    for i in range(24):
        a=tau*i/24
        x,y=sin(a),cos(a)
        m.span((x*1.719,h+y*1.719,z+.048),(x*1.904,h+y*1.904,z+.042),
               .092 if i%2 else .054,.042,'iron')
    for s in (-1,1):
        m.disk(s*2.224,h+2.227,z,.263,'lead',10)
        m.disk(s*2.224,h+2.227,z+.043,.195,'amber' if s<0 else 'moon',10)
        halo(m,s*2.224,h+2.227,z+.061,.218,'gold',12)
    m.ring(0,h,[(2.252,z+.047,'lead'),(2.294,z+.146,'gold'),
           (2.39,z+.172,'copper'),(2.482,z+.106,'stone'),
           (2.542,z+.248,'ivory'),(2.676,z+.252,'stone'),(2.761,z-.131,'shadow')],48)
    for r in (.341,.697,1.412,1.753,1.931,2.253):
        m.ring(0,h,[(r,z+.011,'shadow'),(r,z+.081,'gold'),
              (r+.039,z+.089,'gold'),(r+.069,z+.001,'copper')],40)
    for j in range(60):
        a=tau*j/60
        s,c=sin(a),cos(a)
        if j%5:
            m.span((s*2.111,h+c*2.111,z+.04),(s*2.224,h+c*2.224,z+.042),.044,.034,'copper')
            continue
        def spot(r,ds=0):
            return (s*r+c*ds,h+c*r-s*ds,z+.096)
        for side in (-1,1):
            m.span(spot(2.223),spot(2.072,.107*side),.053,.042,'gold')
            m.span(spot(2.072,.107*side),spot(1.946),.053,.043,'gold')
            m.span(spot(.423),spot(1.384,.172*side),.042,.059,'stone')
        end=spot(1.616)
        m.disk(*end,.142,'ember' if j%15==0 else 'red',8)
        m.disk(*spot(1.126),.047,'ember',7)
        m.span(spot(.681),spot(1.511),.039,.061,'copper')
    for a,l in ((-.726,2.26),(1.691,1.734)):
        def point(r,k=0):
            return (r*sin(a)+k*cos(a),h+r*cos(a)-k*sin(a),z+.236)
        m.span(point(-.547),point(l-.103),.122,.094,'gold')
        for side in (-1,1):
            m.face([point(l),point(l-.561,side*.206),point(l-.48)],'ivory')
            m.span(point(l-.651),point(l-.51,side*.188),.083,.047,'copper')
    m.pipe((0,h,z),(0,h,z+.343),.373,'gold',14,tip=.259)
    m.disk(0,h,z+.358,.217,'red',12)


def calendar():
    m=Patina()
    for i in range(4):
        with m.at(0,0,0,i*pi/2):
            if i in (0,1):dial(m)
            else:
                for x in (-1.383,0,1.383):
                    window(m,x,1.367,4.271,.477,4.489,'black' if x else 'red',1)
            for s in (-1,1):
                m.lathe(s*2.541,4.503,[(.114,.397,'shadow'),(.677,.393,'stone'),
                        (.819,.359,'ivory'),(1.14,.271,'moss'),(6.112,.236,'stone'),
                        (6.451,.383,'ivory'),(6.777,.463,'stone'),(6.929,.449,'shadow')])
                fleche(m,s*2.541,6.81,4.503,.617,4.231,'stone',6)
            for y in (.607,6.652):
                m.box((0,y,4.291),(5.748,.241,.518),'stone')
                m.box((0,y+.144,4.318),(5.869,.099,.621),'ivory')
        with m.at(0,0,0,tau*(i+.5)/4):
            fleche(m,0,6.273,4.131,.756,4.729,'slate',6)
            m.lathe(0,4.121,[(.127,.787,'shadow'),(.653,.842,'stone'),
                (6.471,.66,'stone'),(6.578,.798,'ivory')])
    m.lathe(0,0,[(6.783,4.366,'shadow'),(6.874,4.911,'stone'),
        (7.026,4.954,'ivory'),(7.229,4.872,'shadow'),(7.391,5.028,'stone')])
    return m


def crown():
    """Open stone crown, a dark bell and an unfinished northern rib."""
    m=Patina()
    m.lathe(0,0,[(-.162,4.994,'moss'),(.193,5.239,'stone'),
            (.381,5.323,'ivory'),(.619,5.049,'copper'),(.744,4.668,'lead')])
    for i in range(8):
        with m.at(0,0,0,tau*i/8):
            for j in range(3):
                x=(j-1)*1.233
                m.arch(x,.551,.419,.823,1.574,[(0,3.966,'shadow'),(0,4.367,'stone'),
                      (.117,4.399,'ivory'),(.174,3.963,'stone')],4)
            m.box((0,1.669,4.234),(3.778,.207,.584),'stone')
            m.box((0,1.781,4.249),(3.864,.123,.646),'ivory')
        with m.at(0,0,0,tau*(i+.5)/8):
            damaged=i in (4,5)
            m.lathe(0,4.412,[(.366,.826,'shadow'),(1.364,.707,'stone'),
                    (1.472,.784,'ivory'),(1.741,.786,'shadow'),(2.061,.618,'stone'),
                    (3.341,.594,'stone'),(3.681,.754,'moss'),(3.839,.762,'ivory')],7)
            if damaged:
                for j in range(3):
                    m.box(((j-1)*.234,3.927+.09*j,4.381),(.393,.221,.518),'moss')
            else:
                fleche(m,0,3.772,4.428,.746,6.178 if i%2 else 4.641,'stone',7)
            # Five pegged timber courses temporarily shore the broken arch.
            def node(t,d=0):
                return (0.,2.057+7.86*t,4.211-4.166*t**2.341+d)
            start,stop=(9,14) if damaged else (0,14)
            for j in range(start,stop):
                a=j/14
                b=(j+1)/14
                m.span(node(a),node(b),.598-.104*a,.631,'stone' if j%4 else 'shadow')
                m.span(node(a,.274),node(b,.274),.229,.286,'ivory')
                if j%2==0:
                    m.pipe(node(a,.317),node(b,.667),.147,'moss',5,tip=.063)
            if damaged:
                bottom=node(0)
                upper=node(9/14)
                m.span(bottom,upper,.297,.229,'wood')
                m.span((0,2.526,4.52),(-.931,7.237,2.912),.229,.192,'wood')
                for j in range(5):
                    y=3.325+.764*j
                    m.box((-.192,y,4.741-.24*j),(2.138,.134,1.603),'wood')
                for s in (-1,1):
                    m.pipe((s,1.751,5.11),(s,7.191,4.724),.067,'wood',6)
    m.lathe(0,0,[(6.893,.087,'gold'),(7.996,.744,'copper'),(8.537,.84,'lead'),
        (9.014,1.229,'stone'),(9.699,1.461,'stone'),(9.897,1.592,'ivory'),
        (10.182,1.383,'moss'),(11.614,1.134,'stone'),(11.832,1.336,'gold')])
    for i in range(6):
        with m.at(0,0,0,tau*i/6):
            fleche(m,0,10.786,1.152,.391,2.628,'stone',6)
    fleche(m,0,11.771,0,1.836,7.121,'copper',8)
    return m


def needle():
    """A ribbed slate spire and canted roof lanterns above the open belfry."""
    m=Patina()
    foot=[(-.113,4.981,'shadow'),(.263,5.314,'stone'),(.466,5.422,'ivory'),
          (.621,5.313,'lead'),(1.073,4.812,'copper')]
    m.lathe(0,0,foot,8)
    slopes=[(1.023,4.819),(3.811,3.644),(6.247,3.149),(8.683,2.701),
            (11.119,2.208),(13.555,1.706),(15.991,1.118),(18.427,.724),(20.902,.163)]
    def corner(angle,j):
        y,r=slopes[j]
        return radial(0,0,y,r,angle)
    for i in range(8):
        a,b=tau*(i-.5)/8,tau*(i+.5)/8
        for j in range(len(slopes)-1):
            m.face([corner(a,j),corner(b,j),corner(b,j+1),corner(a,j+1)],'slate')
            m.span(corner(a,j),corner(a,j+1),.115,.137,'lead')
        with m.at(0,0,0,a):
            m.lathe(0,4.68,[(-.36,.349,'shadow'),(.674,.921,'stone'),(.981,.782,'ivory'),
                (3.266,.674,'stone'),(3.574,.829,'shadow'),(3.742,.866,'stone')])
            fleche(m,0,3.643,4.698,1.009,6.298 if i%2 else 9.168,'slate',8)
            m.span((0,2.047,4.446),(0,5.135,3.166),.294,.211,'stone')
            if i%2:
                window(m,0,1.286,5.379,.229,1.483,'black',0)
        with m.at(0,0,0,tau*i/8):
            m.box((0,2.413,3.678),(1.557,2.869,1.483),'shadow')
            window(m,0,1.537,4.419,.461,1.991,'amber' if i in (0,5,7) else 'black',1)
            fleche(m,0,3.621,3.741,1.193,3.481,'copper',6)
    for j in (1,3,6):
        y,r=slopes[j]
        m.lathe(0,0,[(y-.123,r,'slate'),(y-.008,r+.136,'lead'),
                (y+.131,r+.126,'copper'),(y+.214,r-.072,'iron')],caps=False)
    m.lathe(0,0,[(20.771,.346,'lead'),(21.118,.477,'gold'),
        (21.716,.131,'gold'),(24.456,.073,'iron'),(24.721,.151,'gold'),(25.946,.013,'copper')])
    m.pipe((0,24.002,0),(-1.019,24.117,0),.098,'iron',6)
    def streamer(u,t):
        return (-.173-u*(3.624-1.583*(1-abs(2*t-1)))-.156*t,
                24.117-t*1.416-.583*u+.137*sin(7.3*u),.239*sin(u*6.831+t))
    cloth(m,streamer,18,6)
    return m


def build(keep,group,floors):
    side=group[0]
    def add(name,h,model,spin=0,glow=0):
        keep._emit(group,(0,h,0),'march_'+name,model,spin,glow)
    add('tribune',0,plinth)
    add('mourners',0,plinth_trim,glow=.643)
    h=19.8
    for i in range(floors):
        if i==floors-1:
            add('loft',h,opening)
            add('bell' if side<0 else 'treble',h,lambda:cage(side<0),i*pi/4,.614)
        else:
            add('orrery',h,dial_base)
            add('dial',h,calendar,i*pi/4,.83)
        h+=7.4
    add('crown' if side<0 else 'needle',h,crown if side<0 else needle,glow=.654)
