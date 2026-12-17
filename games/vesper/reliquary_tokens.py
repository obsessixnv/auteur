"""Portable keepsakes from the Keep. Their place, light and motion belong to the game."""
from math import atan2, cos, hypot, pi, sin, tau

from reliquary_metal import Goldsmith


FACETS = 12
GLASS = {'carafe': (-.132,.033), 'stopper': (.167,.211)}


class Enamel(Goldsmith):
    """Continue a single glaze across the entire front or back of a curved flask."""
    def face(self,points,mat='steel',flip=False,normals=None,uvs=None):
        if mat in GLASS:
            # Both red surfaces are half revolutions of the same cabochon.
            lo,hi=GLASS[mat]
            x,_,z=points[0]
            half=FACETS//2
            panel=(round(FACETS*atan2(x,z)/tau+.5)+half//2)%half
            uvs=[((panel+k)/half,(hi-p[1])/(hi-lo))
                 for k,p in zip((0,1,1,0),points)]
            mat='ruby'
        super().face(points,mat,flip,normals,uvs)


def medicine(m):
    """A red glass flask. Both handles return to the collar beneath its stopper."""
    heel,shoulder=GLASS['carafe']
    neck,crown=GLASS['stopper']
    m.lathe(0,0,[(-.323,.004,'gold'),(-.256,.039,'bronze'),(-.237,.043,'gold'),
        (-.219,.027,'steel'),(-.194,.062,'bronze'),(-.168,.097,'gold'),
        (-.142,.111,'steel'),(heel,.112,'ember'),(-.086,.126,'carafe'),
        (-.042,.134,'carafe'),(shoulder,.127,'carafe'),(.064,.102,'gold'),
        (.077,.098,'steel'),(.111,.065,'bronze'),(.123,.067,'ember'),
        (.141,.078,'dial'),(.154,.071,'gold'),(neck,.052,'black'),
        (.188,.06,'stopper'),(crown,.053,'stopper'),(.226,.045,'gold'),
        (.236,.013,'ember')],FACETS)
    for side in (-1,1):
        m.reed(side*pi/2,[(-.151,.095,.013,'bronze'),(-.106,.151,.02,'gold'),
            (-.042,.222,.016,'bronze'),(.021,.224,.019,'gold'),
            (.066,.194,.015,'bronze'),(.103,.133,.012,'gold'),
            (.112,.054,.014,'bronze')],6)
    # Fine brass straps clasp the lower half of the glass.
    for i in range(4):
        m.reed(pi*(i+.5)*.5,[(-.157,.101,.008,'gold'),(-.088,.126,.006,'gold'),
            (-.042,.131,.006,'bronze'),(.019,.126,.006,'gold'),(.052,.109,.008,'gold')])
    for turn in (0,pi):
        with m.at(0,0,0,turn):
            m.button(0,-.047,.131,.069,'voices')


def streamers(m):
    """Two notched ribbons trail from the seal, one on each face."""
    for turn in (pi,0):
        with m.at(0,0,0,turn):
            points=[(-.031,-.018,.034),(.033,-.027,.034),(.062,-.134,.042),
                    (.095,-.221,.063),(.064,-.208,.058),(.046,-.25,.056),
                    (.008,-.136,.045)]
            for a,b,c in ((0,6,1),(1,6,2),(2,6,4),(2,4,3),(6,5,4)):
                tri=[points[a],points[b],points[c]]
                m.face(tri,'ruby')
                m.face(tri[::-1],'ruby')


def letter(m):
    """An unopened note with folded paper, brass edging and a blood-red seal."""
    m.box((0,.017,0),(.356,.232,.048),'wax')
    m.lathe(0,0,[(-.325,.004,'gold'),(-.26,.029,'bronze'),(-.243,.032,'gold'),
        (-.214,.018,'steel'),(-.098,.013,'gold'),(-.061,.026,'bronze')],8)
    for side in (-1,1):
        x=.177*side
        m.pipe((x,-.097,0),(x,.133,0),.026,'bronze',8,tip=.024)
        for y in (-.097,.133):
            m.pipe((x,y-.012,0),(x,y+.012,0),.03,'gold',8)
        with m.at(0,0,0,0 if side==1 else pi):
            # A paper flap tucks under the seal on each side.
            flap=[(-.174,.132,.022),(0,-.053,.052),(.174,.132,.022)]
            m.face(flap,'wax')
            for sign in (-1,1):
                m.pipe((sign*.173,.131,.025),(0,-.055,.052),.005,'gold',5)
                m.pipe((sign*.173,-.091,.021),(0,.041,.028),.004,'bronze',5)
            m.button(0,-.024,.053,.065)
            m.pipe((0,-.041,.067),(0,-.005,.067),.005,'bronze',5,tip=.003)
            m.pipe((-.169,.121,.024),(.169,.121,.024),.004,'gold',5)
            for sign in (-1,1):
                m.pipe((sign*.026,-.012,.067),(0,-.041,.067),.004,'gold',5)
                m.pipe((0,-.021,.067),(sign*.014,-.007,.067),.004,'gold',5,tip=.0025)
    streamers(m)
    m.ring(0,.177,[(.039,-.013,'gold'),(.039,.012,'gold'),
                     (.059,.009,'bronze'),(.057,-.014,'gold'),(.039,-.013,'bronze')],16)


def quill(m,i):
    """Each folded feather has a rolled edge, a central crease and a pointed tip."""
    x,y=.023,.032-.019*i
    dx=.226-.022*i-.013*max(0,1-i)
    dy=.206-.055*i
    r=hypot(dx,dy)
    ex,ey=-dy/r,dx/r
    last=None
    for t,width in ((0,.009),(.34,.026),(.72,.023),(1,.001)):
        rise=.023*sin(t*pi)
        z=.011*cos(1.71*i)*t
        row=[(x+dx*t+ex*(rise+width*u),y+dy*t+ey*(rise+width*u),z+width*v)
             for u,v in ((1,0),(0,.61),(-1,0),(0,-.61))]
        if last:
            for j in range(4):
                k=(j+1)%4
                a,b=(1,.5,0,.5)[j],(1,.5,0,.5)[k]
                mat='feather' if i in (0,5) else 'wax' if j in (0,2) else 'gold'
                m.face([last[j],last[k],row[k],row[j]],mat,
                       uvs=[(a,1-prev),(b,1-prev),(b,1-t),(a,1-t)])
        if t==0:
            m.face(row[::-1],'bronze')
        if t==1:
            m.face(row,'gold')
        last,prev=row,t


def blessing(m):
    """A winged pin. Each of its twelve feathers springs from one heart."""
    m.lathe(0,0,[(-.327,.003,'gold'),(-.236,.034,'gold'),(-.211,.022,'steel'),
        (-.162,.041,'bronze'),(-.089,.032,'gold'),(-.018,.054,'gold'),
        (.031,.053,'bronze'),(.079,.042,'gold'),(.137,.024,'steel'),
        (.159,.037,'gold'),(.183,.044,'ember'),(.209,.025,'gold'),(.233,.003,'gold')],8)
    for turn in (0,pi):
        with m.at(0,0,0,turn):
            for i in range(6):
                quill(m,i)
            m.button(0,-.006,.041,.076,'voices')


def token(name):
    m=Enamel()
    if name=='flask':
        medicine(m)
    elif name=='boon':
        blessing(m)
    else:
        letter(m)
    return m
