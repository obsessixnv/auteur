"""The blue flame. A winged clock protects three strands of luminous glass."""
from math import cos, pi, sin, tau

from workshop import art
from keep_mesh import radial
from reliquary_metal import Goldsmith


def flame(m,profile,n):
    """Draw the hot glass to a bent point and follow its grain around the bends."""
    rings = []
    for k,(x,y,z,r) in enumerate(profile):
        ring = []
        for j in range(n):
            angle = tau*j/n
            twist = angle+.052*k
            r0 = r*(1+.072*sin(3*angle-.57*k))
            ring.append((x+r0*sin(twist),y,z+.84*r0*cos(twist)))
        rings.append(ring)
    normals = []
    for i,ring in enumerate(rings):
        ends = rings[max(0,i-1)],rings[min(len(rings)-1,i+1)]
        line = []
        for j in range(n):
            tangent = art.sub(ring[(j+1)%n],ring[j-1])
            rise = art.sub(ends[1][j],ends[0][j])
            line.append(art.unit(art.cross(tangent,rise)))
        normals.append(line)
    def v(i):
        return (profile[-1][1]-profile[i][1])/(profile[-1][1]-profile[0][1])
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        p,q = normals[i:i+2]
        for j in range(n):
            k = (j+1)%n
            u,t = j/n,(j+1)/n
            m.face([a[j],a[k],b[k],b[j]],'fire',normals=[p[j],p[k],q[k],q[j]],
                   uvs=[(u,v(i)),(t,v(i)),(t,v(i+1)),(u,v(i+1))])
    for i,order in ((0,-1),(-1,1)):
        ring = rings[i][::order]
        for j in range(n):
            m.face([profile[i][:3],ring[j-1],ring[j]],'fire')


def plume(m,sign,i):
    """A folded feather. Both rims are turned down over the bronze backing."""
    foot = .216-i*.047
    tip = .509-i*.094
    height = .669-i*.111
    def point(v,u,front):
        y = 1.325+height*v
        x = foot+(tip-foot)*v+.049*sin(pi*v)+u*(.003+.039*sin(pi*v)**.75)
        z = .187-.126*v+.039*i
        z += (.008 if u else .026) if front else -.014
        return (sign*x,y,z)
    rows = (0,.27,.54,.79,1)
    for a,b in zip(rows,rows[1:]):
        for left in (-1,0):
            corners = [(a,left),(a,left+1),(b,left+1),(b,left)]
            for front in (True,False):
                order = sign if front else -sign
                points = [point(v,u,front) for v,u in corners]
                uv = [(.5*u+.5,1-v) for v,u in corners]
                m.face(points[::order],'feather',uvs=uv[::order])
        for u in (-1,1):
            side = [point(a,u,True),point(a,u,False),point(b,u,False),point(b,u,True)]
            m.face(side[::u*sign],'gold')
    for v in (0,1):
        for u in (-1,0):
            cap = [point(v,u,True),point(v,u+1,True),point(v,u+1,False),point(v,u,False)]
            m.face(cap[::sign*(2*v-1)],'gold')


def wax(m,x,z,h,index):
    """The wind has driven the drips to one side. One wick has gone out."""
    wick = [(0,.269,.046,'wax'),(0,.307,.041,'wax'),(0,h-.016,.037,'wax'),
            (0,h,.04,'wax'),(0,h-.004,.026,'wax'),(0,h-.017,.009,'wax'),
            (.001,h-.01,.004,'black'),(.005,h+.024,.003,'black')]
    if index!=5:
        wick += [(.006,h+.026,.013,'candle'),(.008,h+.043,.016,'candle'),
                 (.021,h+.091,.001,'candle')]
    prev = None
    n = 6
    for i,(shift,y,r,mat) in enumerate(wick):
        ring = []
        for j in range(n):
            angle = tau*j/n
            p = angle*3+index*2.7
            t = y+.009*sin(p) if i in (2,3,4) else y
            ring.append(radial(x+shift,z,t,r,angle))
        if prev:
            for j in range(n):
                m.face([prev[j-1],prev[j],ring[j],ring[j-1]],mat)
        if i in (0,len(wick)-1):
            end = ring[::-1] if i==0 else ring
            for j in range(1,n-1):
                m.face([end[0],end[j],end[j+1]],mat)
        prev = ring
    if h>.394:
        m.pipe((x+.017,h-.007,z+.03),(x+.023,h-.067,z+.031),.009,'wax',5,tip=.004)


def foot(m):
    m.lathe(0,0,[(-.29,.732,'stone'),(.018,.732,'stone'),(.056,.694,'silver'),
        (.072,.677,'gold'),(.092,.623,'black'),(.176,.618,'dial'),
        (.199,.641,'gold'),(.218,.631,'steel'),(.254,.551,'stone'),
        (.284,.552,'bronze'),(.309,.426,'steel')],12)
    m.lathe(0,0,[(.253,.437,'steel'),(.331,.422,'gold'),(.377,.33,'bronze'),
        (.419,.284,'steel'),(.452,.264,'gold'),(.511,.217,'bronze'),
        (.519,.219,'gold'),(.552,.216,'steel'),(1.071,.188,'chapel'),
        (1.102,.201,'gold'),(1.164,.176,'bronze'),(1.219,.248,'silver'),
        (1.314,.359,'steel'),(1.372,.382,'dial'),(1.403,.365,'gold'),
        (1.437,.292,'bronze'),(1.438,.183,'black')],8)
    for i in range(8):
        a = (i+.5)*tau/8
        m.pipe(radial(0,0,.389,.286,a),radial(0,0,.553,.218,a),.027,'gold',5,tip=.018)
        m.pipe(radial(0,0,.535,.218,a),radial(0,0,1.116,.188,a),.019,'silver',5)
        wax(m,.483*sin(a),.483*cos(a),.431+.091*sin(2.31*i),i)


def clock(m):
    cy = 1.707
    m.halo(0,cy,[(.507,-.089,'steel'),(.501,-.019,'bronze'),
        (.511,.004,'gold'),(.589,.004,'dial'),(.601,-.005,'gold'),
        (.599,-.082,'bronze'),(.588,-.094,'gold'),(.507,-.089,'dial')])
    for side in (-1,1):
        m.button(side*.548,cy,.024,.052)
        with m.at(0,0,0,pi):
            m.button(side*.548,cy,.109,.047)
        for i in range(3):
            plume(m,side,i)
    # The front of the cage opens like two hands around the visible flame.
    for angle in (.315,.685,1.315,1.685):
        m.reed(pi*angle,[(1.337,.309,.021,'bronze'),(1.414,.351,.031,'gold'),
            (1.476,.382,.018,'bronze'),(1.675,.408,.017,'gold'),
            (1.861,.386,.017,'gold'),(1.929,.351,.023,'bronze'),
            (1.952,.329,.024,'gold'),(2.074,.243,.017,'bronze'),
            (2.207,.126,.014,'gold'),(2.29,.061,.019,'bronze')])
    m.lathe(0,0,[(2.248,.066,'gold'),(2.268,.091,'gold'),(2.319,.072,'steel'),
                 (2.332,.106,'gold'),(2.381,.046,'bronze'),(2.394,.016,'gold')],8)
    m.button(0,2.29,.088,.058,'ember')


def lamp():
    m = Goldsmith()
    foot(m)
    clock(m)
    flame(m,[(0,1.392,0,.134),(-.012,1.474,0,.187),(-.031,1.572,.019,.204),
             (-.023,1.669,.024,.174),(.028,1.782,.01,.147),(.062,1.883,-.019,.125),
             (.059,1.957,-.019,.102),(.009,2.053,-.013,.064),(-.043,2.125,0,.031),
             (-.034,2.217,-.003,.003)],12)
    flame(m,[(-.11,1.461,.031,.071),(-.183,1.592,.049,.083),(-.204,1.723,.063,.071),
             (-.175,1.832,.092,.057),(-.126,1.912,.104,.033),(-.131,2.047,.098,.002)],7)
    flame(m,[(.087,1.46,.06,.076),(.172,1.552,.094,.069),(.227,1.659,.09,.055),
             (.23,1.776,.073,.043),(.193,1.902,.074,.002)],7)
    return m
