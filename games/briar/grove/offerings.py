"""Votive cages hung from the live boughs of the Mother Tree."""

from math import atan2, cos, hypot, sin, tau

from authoring.architecture.space import X, Y, Z, add, length, mul, sub
from .carve import GILT, Surface, radial, stem
from .spurs import BRASS, collar

IRON = Surface('gilt', .516, (.259, .294, .36))
AMBER = Surface('honey', .861, emission=(1.847, .954, .321))


def link(yard, centre, angle, radius, height, wire, metal):
    """Elliptical links. Neighbouring planes are a quarter-turn apart."""
    side, facing = radial(X,Z,angle), radial(Z,X,-angle)
    rows, coords = [], []
    n = 9 if yard.draft else 13
    for j in range(n+1):
        a = tau*(j%n)/n
        axis = radial(side,Y,a)
        p = add(centre, add(mul(side,radius*cos(a)), (0,height*sin(a),0)))
        rows.append([add(p,mul(radial(facing,axis,tau*k/4),wire)) for k in range(4)])
        coords.append([(k/8,j/n) for k in range(5)])
    yard.patch(metal,rows,coords,'link',wrap=True)


def station(limb,p):
    return min(range(len(limb.skin)),key=lambda i: length(sub(limb.stations[i].p, p)))


def cinch(limb, p, size):
    """Press loose bark under the straps before adding raised fibres."""
    i = station(limb,p)
    span = limb.stations[i+1].run-limb.stations[i-1].run
    limb.wounds.append((i,0,.68+.23*size/span,8))


def sling(yard, limb, p, drop, size, phase):
    """A pair of flat iron straps follow the actual, twisted cross-section."""
    k = station(limb,p)
    ring = limb.stations[k]
    down = atan2(-ring.side[1],-ring.axis[1])/tau
    bottom = limb.rind(k,down)
    # Carry the lug past the sloping underside. On a near-vertical
    # spur that is several radii below the strap's centre.
    slope = max(.336, hypot(ring.tangent[0],ring.tangent[2]))
    fall = min(drop*.79, max(1.31*ring.radius/slope**1.78,p[1]-bottom[1])+.148*size)
    lug = add(p,(0,-fall,0))
    for sign in (-1,1):
        n = 15 if yard.draft else 25
        width = .036*size
        path = [(*lug,width*.76)]
        for j in range(n+1):
            angle = down + .055 + .89*j/n
            at = k+sign*min(.35,.051*size/(ring.run-limb.stations[k-1].run))
            q = limb.offset(at,angle,.024*size)
            path.append((*q,width))
        path.append((*lug,width*.82))
        stem(yard,path,5,BRASS if sign<0 else IRON,'sling')
    # The pitch is set by the clear distance, avoiding half-links at the
    # pear and giving a strong suspension silhouette even over the stair.
    collar(yard,lug,.081*size,.036*size,IRON,9)
    span = drop-fall
    count = max(2, round(span/(.158*size)))
    for i in range(count):
        pitch = span/count
        centre = add(lug,(0,-(i+.5)*pitch,0))
        link(yard,centre,.39+phase+i*tau*.25, pitch*.381, pitch*.618,
             pitch*.144, GILT if i%4==1 else BRASS)


def amber(yard, point, size, phase):
    """Five lobes swell around the spindle. The neck bends to follow the
    woody stem and the blossom end has folded in on itself."""
    profile = [(.282,.019),(.303,.068),(.364,.089),(.49,.117),(.615,.155),
               (.727,.199),(.848,.277),(.937,.328),(1.055,.359),(1.171,.316),
               (1.251,.263),(1.307,.193),(1.347,.116),(1.334,.063),(1.311,.009)]
    sides = 15 if yard.draft else 22
    rows, coords = [], []
    for i,(t,r) in enumerate(profile):
        row = []
        for j in range(sides):
            a = tau*j/sides+phase+t*.263
            lobe = sin(a*5-.43+t+.27*phase)
            bulge = .044*lobe+.063*sin(a*2-.49*phase)+.013*sin(a*7-t*.72)
            flex = t + .079*r*cos(a+.713*phase) + .016*lobe*t*t
            q = point(flex,r*(1+bulge),a)
            row.append(add(q,(size*.041*sin(t*5.08),0,size*.021*sin(t*3.4+phase))))
        rows.append(row)
        v = (.024+.809*(t-.282)) if i<13 else .954+.033*(i-13)
        coords.append([(j/sides+phase*.47,v) for j in range(sides+1)])
    yard.patch(AMBER,rows,coords,'amber',wrap=True)
    path = [(0,.083,.01,.044),(-.039,.176,.015,.037),(-.007,.215,.012,.026),
            (.037,.241,.001,.024),(.061,.263,.004,.03),(.052,.37,.017,.029)]
    stem(yard,[(*add(point(t), (x*size,0,z*size)),r*size) for x,t,z,r in path],
         6,BRASS,'stalk',flutes=1.28)


def clasp(yard, point, size, angle, metal):
    """Pressed leaves curl up from the cup, each on a single pin."""
    rows, coords, spine = [], [], []
    guide = [(1.479,.116,.016),(1.409,.267,.041),(1.347,.337,.057),
             (1.289,.406,.063),(1.193,.474,.048),(1.129,.484,.024),(1.06,.493,.002)]
    for j,(t,r,w) in enumerate(guide):
        th = angle+.11*sin(t*7.9)
        row, uv = [], []
        for u in (-1,-.28,0,.28,1):
            rad = r+(.006 if not u else -.009*abs(u))
            row.append(point(t,rad,th+u*w/r))
            uv.append((angle+.131*u,.27*j))
        rows.append(row)
        coords.append(uv)
        spine.append((*point(t,r+.004,th),size*(.006+.011*(1-j/7))))
    yard.patch(metal,rows,coords,'pressed leaf',both=True)
    if not yard.draft:
        stem(yard,spine,4,GILT,'midrib')


def votive(yard, limb, p, drop, size, phase):
    """A six-ribbed clutch closes round a piece of living amber."""
    size *= 1.076
    sling(yard,limb,p,drop,size,phase)
    crown = add(p,(0,-drop,0))
    def point(t,r=0,a=0):
        return add(crown,(size*r*cos(a),-size*t,size*r*sin(a)))
    def post(mat, profile, name):
        stem(yard,[(*point(t),size*r) for t,r in profile],
             12 if yard.draft else 16,mat,name,cap=True)
    post(IRON,[(-.037,.018),(.002,.076),(.044,.094),(.079,.081),
               (.129,.168),(.155,.145)],'bearing')
    amber(yard,point,size,phase)
    profile = [(.131,.139),(.243,.184),(.392,.176),(.529,.231),(.722,.331),
               (.88,.446),(.999,.5),(1.128,.503),(1.237,.453),(1.334,.366),(1.403,.242)]
    for j in range(6):
        path = []
        for t,r in profile:
            a = phase+tau*j/6+.21*sin(t*4.79)
            width = size*(.019+.013*abs(1-t)+.006*sin(7*t))
            path.append((*point(t,r,a),width))
        stem(yard,path,4 if yard.draft else 5,BRASS if j%2 else IRON,'votive rib')
        clasp(yard,point,size,phase+tau*(j+.21)/6,GILT if j%2 else BRASS)
        stud = ((1.205,.013),(1.243,.046),(1.291,.016))
        stem(yard,[(*point(t,.456-1.024*(t-1.243),phase+tau*j/6-.046),r*size)
                   for t,r in stud],5,GILT,'stud')
    for t,r,w,mat in ((.035,.079,.023,GILT),(.14,.155,.029,GILT),(.222,.176,.014,BRASS),
                      (1.325,.367,.028,GILT),(1.409,.255,.036,IRON)):
        collar(yard,point(t),r*size,w*size,mat,12 if yard.draft else 17)
    post(BRASS,[(1.371,.211),(1.389,.27),(1.437,.211),(1.486,.11),
                (1.523,.067),(1.551,.081),(1.633,.019)],'calyx')
