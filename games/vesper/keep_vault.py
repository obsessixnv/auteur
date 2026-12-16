"""Six-metre nave bays, pointed arcades and groin vaults."""
from math import cos, pi, sin, sqrt, tau

from workshop import art
from keep_mesh import Mason, lancet, pointed, radial


def wall():
    m = Mason(True)
    m.box((0,5.935,-.417),(6,12.13,.834))
    return m


def shaft(m, x, z, y, r):
    """Octagonal footing below a shaft with a foliated capital."""
    m.lathe(x,z,[(-.07,1.53*r,'shadow'),(.236,1.53*r,'shadow'),
            (.362,1.216*r,'ivory'),(.455,1.296*r,'stone'),(.512,1.006*r,'shadow'),
            (y-.467,r,'stone'),(y-.414,1.218*r,'ivory'),
            (y-.292,1.158*r,'shadow'),(y-.144,1.412*r,'stone'),
            (y-.097,1.602*r,'ivory'),(y,1.602*r,'shadow')])


def bay(blind=False, glass='red'):
    m = Mason()
    # A deep paired light and carved circular tympanum under one hood.
    m.arch(0,.84,2.126,7.53,10.971,[(0,.023,'black'),(0,.151,'iron'),
         (.149,.204,'stone'),(.21,.262,'ivory'),(.269,.228,'stone'),
         (.331,.309,'ivory'),(.372,-.022,'shadow')])
    for s in (-1,1):
        lancet(m,s*1.034,.009,1.535,.782,6.259,'black' if blind else glass)
        for y in (3.143,4.76,6.256):
            m.box((1.034*s,y,.092),(1.546,.072,.126),'iron')
        shaft(m,s*2.694,.169,8.7,.177)
        for i in range(3):
            lancet(m,s*(.42+.818*i),.024,.151,.239,.691,'black',False)
        m.ring(s*1.361,7.934,[(.259,.023,'black'),(.303,.142,'stone'),
                (.42,.153,'ivory'),(.489,-.02,'shadow')],16)
    m.disk(0,8.793,.018,1.196,'black' if blind else 'rose',32)
    m.ring(0,8.793,[(1.171,.003,'iron'),(1.171,.261,'shadow'),
           (1.25,.337,'ivory'),(1.381,.278,'stone'),(1.416,-.01,'shadow')],32)
    for i in range(8):
        a=tau*i/8
        m.span((0,8.793,.118),(1.188*sin(a),8.793+1.188*cos(a),.118),.127,.074,'iron')
    for y,h,d,mat in ((.102,.241,.374,'moss'),(.964,.13,.329,'stone'),
                      (1.102,.137,.413,'ivory'),(1.255,.165,.337,'shadow')):
        m.box((0,y,d*.44),(5.994,h,d),mat)
    return m


def arcade(half=2.2):
    """The two sides have the same finish and share one stone intrados."""
    m = Mason(True)
    arc = [(half,-.12)]+pointed(half,4.7,8.2)
    for sign in (-1,1):
        for (u,y),(v,h) in zip(arc,arc[1:]):
            for side in (-1,1):
                z = side*.312
                outer = [(sign*u,y,z),(sign*3,y,z),(sign*3,h,z),(sign*v,h,z)]
                m.face(outer[::sign*side])
        m.face([(sign*3,-.12,.312),(sign*3,-.12,-.312),
                (sign*3,8.2,-.312),(sign*3,8.2,.312)][::sign])
    m.arch(0,-.12,half,4.7,8.2,[(0,-.312,''),(0,.312,'')])
    m.box((0,10.1,0),(6,3.8,.624))
    return m


def impost(half=2.2):
    m = Mason()
    for a in (0,pi):
        with m.at(0,0,0,a):
            section = [(0,.306,'stone'),(.071,.376,'stone'),(.151,.437,'ivory'),
                (.21,.441,'stone'),(.338,.317,'shadow'),(.459,.411,'stone'),
                (.533,.458,'ivory'),(.631,.286,'shadow')]
            ratio = (3-half)/.8
            m.arch(0,-.09,half,4.7,8.2,[(w*ratio,z,mat) for w,z,mat in section])
            for s in (-1,1):
                for x in (2.426,2.777):
                    shaft(m,s*(3-(3-x)*ratio),.372,4.672,.111*ratio)
                m.box((s*(3-.389*ratio),4.691,.39),(.75*ratio,.146,.281),'ivory')
                m.box((s*(3-.389*ratio),.275,.357),(.731*ratio,.576,.322),'shadow')
                m.lathe(s*2.857,.346,[(4.71,.136,'stone'),(4.912,.157,'ivory'),
                     (5.074,.12,'shadow'),(8.121,.12,'stone'),(8.229,.154,'ivory'),
                     (8.516,.134,'shadow'),(8.668,.178,'stone')],6)
            m.lathe(0,.434,[(8.257,.038,'stone'),(8.81,.237,'stone'),
                    (8.938,.25,'ivory'),(9.091,.134,'shadow')],6)
            m.ring(0,10.04,[(.673,.316,'iron'),(.703,.41,'gold'),
                   (.806,.432,'stone'),(.937,.31,'shadow')])
            m.disk(0,10.04,.319,.69,'lead',16)
            m.ring(0,10.04,[(.234,.324,'iron'),(.236,.457,'iron'),
                   (.335,.46,'gold'),(.382,.332,'iron')],16)
            for i in range(12):
                a=tau*i/12
                m.span((.346*sin(a),10.04+.346*cos(a),.358),
                       (.638*sin(a),10.04+.638*cos(a),.358),.077,.059,'gold')
            for s in (-1,1):
                for i in range(3):
                    lancet(m,s*(1.261+.631*i),.318,9.133,.244,1.973,'black',False)
    return m


def pier():
    m=Mason()
    shaft(m,0,0,8.692,.448)
    for i in range(8):
        a = i*tau/8
        m.lathe(.413*sin(a),.413*cos(a),[(.371,.17,'shadow'),(.679,.167,'stone'),
             (.741,.19,'ivory'),(.855,.127,'shadow'),(7.5,.129,'stone'),
             (7.611,.169,'ivory'),(7.923,.161,'shadow'),(8.339,.229,'stone')],6)
    return m


def ceiling(x,z,r):
    # Intersect two pointed barrels. Adjacent spans share the same end
    # curve over the arcade, regardless of the central aisle's width.
    k = min(abs(x)/r,abs(z)/3)
    return 8.67+3.33*sqrt(max(0,(1-k)*(1+.36*k)))


def web(width):
    m = Mason(True)
    r = width*.5
    steps = 8
    for s in (-1,1):
        for t in (-1,1):
            def point(i,j):
                x = r*s*sin(i*pi/(2*steps))
                z = 3*t*sin(j*pi/(2*steps))
                return x,ceiling(x,z,r),z
            for i in range(steps):
                for j in range(steps):
                    # The diagonal must follow each groin exactly.
                    pts = [point(i,j),point(i+1,j),point(i+1,j+1),point(i,j+1)]
                    for tri in ([pts[0],pts[1],pts[2]],[pts[0],pts[2],pts[3]]):
                        tri = tri[::s*t]
                        m.face(tri,uvs=[(x/5.73,z/4.541) for x,y,z in tri])
    # A sun-facing cap keeps the exterior key out of the closed vault.
    m.box((0,12.048,0),(width,.085,6))
    return m


def rib(m, points, width):
    """Carry a carved section along the curve with its bead facing down."""
    prev = None
    section = ((-.87,-.57,'shadow'),(-.87,.5,'shadow'),(-.43,.83,'stone'),
               (-.31,1.08,'ivory'),(.31,1.08,'gold'),(.43,.83,'ivory'),
               (.87,.5,'stone'),(.87,-.57,'shadow'))
    for i,point in enumerate(points):
        tangent = art.unit(art.sub(points[min(i+1,len(points)-1)],points[max(i-1,0)]))
        side = art.unit(art.cross((0,1,0),tangent))
        down = art.cross(side,tangent)
        edge = [art.add(point,art.add(art.mul(side,width*a),art.mul(down,width*b)))
                for a,b,_ in section]
        if prev:
            for j in range(1,len(edge)):
                m.face([prev[j-1],prev[j],edge[j],edge[j-1]],section[j][-1])
        prev = edge


def ribs(width):
    m = Mason()
    r = width*.5
    steps = [sin(i*pi/20) for i in range(11)]
    for s in (-1,1):
        for t in (-1,1):
            for x,z,kind in ((s*r,t*3,'groin'),(s*r,t*2.897,'arch')):
                curve=[]
                for k in steps:
                    u,v = x*k,z*k if kind=='groin' else z
                    curve.append((u,ceiling(u,3 if kind=='arch' else v,r)-.071,v))
                rib(m,curve,.142 if kind=='groin' else .106)
            # Narrowing lines return from the ridge to the main diagonals.
            shoulder = [(s*r*k,ceiling(r*k,3*(1-k),r)-.026,3*t*(1-k))
                        for k in (0,.125,.25,.375,.5,.625,.75,.875,1)]
            rib(m,shoulder,.069)
    m.lathe(0,0,[(11.458,.107,'gold'),(11.589,.272,'gold'),(11.671,.272,'shadow'),
            (11.782,.492,'stone'),(11.866,.547,'ivory'),(12.13,.493,'shadow')],12)
    for i in range(12):
        a = tau*i/12
        m.span(radial(0,0,11.754,.339,a),radial(0,0,11.818,.923,a),.078,.086,'gold')
        m.lathe(.667*sin(a),.667*cos(a),[(11.701,.023,'gold'),(11.822,.122,'gold'),
                (11.913,.121,'shadow')],6)
    return m


def chandelier():
    """Two bronze tires, wax, iron drops and a chain rising to the vault boss."""
    m = Mason()
    m.lathe(0,0,[(-1.046,.027,'gold'),(-.469,.168,'iron'),(-.211,.191,'gold'),
            (-.033,.132,'iron'),(.176,.173,'gold'),(.416,.097,'iron'),
            (1.491,.095,'iron'),(1.704,.222,'gold'),(1.83,.067,'lead')])
    m.pipe((0,1.803,0),(0,5.943,0),.044,'iron',6)
    for i in range(12):
        a = tau*i/12
        for y in (-.211,-.041):
            m.span(radial(0,0,y,1.413,a),radial(0,0,y,1.413,a+tau/12),.096,.074,'gold')
        with m.at(0,0,0,a):
            if i%2==0:
                m.span((0,-.163,0),(0,-.026,1.383),.051,.078,'iron')
                m.pipe((0,-.121,1.398),(0,1.676,.128),.022,'iron',5)
            m.lathe(0,1.418,[(-.617,.019,'iron'),(-.213,.094,'iron'),
                  (.011,.097,'gold'),(.089,.182,'iron'),(.134,.181,'gold'),
                  (.171,.078,'iron'),(.393,.068,'ivory'),(.488,.039,'ember'),
                  (.562,.009,'ember')],6)
    return m
