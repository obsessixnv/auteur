"""Votive cages hung from the live boughs of the Mother Tree."""

from math import atan2, cos, hypot, sin, tau

from authoring.architecture.space import X, Y, Z, add, length, mul, sub, unit
from .carve import GILT, Surface, lerp, radial, stem
from .spurs import BRASS, collar

IRON = Surface('gilt', .516, (.259, .294, .36))
AMBER = Surface('honey', .861, emission=(.839, .558, .187))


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


def buckle(yard, a, b, centre, size):
    """A domed rivet on the short casting that holds the straps apart."""
    middle = lerp(a,b,.5)
    normal = unit(sub(middle,centre))
    bar = [(-.12,.018),(.019,.046),(.5,.057),(.981,.046),(1.12,.018)]
    stem(yard,[(*lerp(a,b,t),size*w) for t,w in bar],
         5 if yard.draft else 7,BRASS,'sling')
    dome = [(.034,.042),(.061,.039),(.079,.014)]
    stem(yard,[(*add(middle,mul(normal,h*size)),size*w) for h,w in dome],
         5 if yard.draft else 7,GILT,'sling',cap=True)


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
    straps = []
    n = 15 if yard.draft else 25
    for sign in (-1,1):
        width = .036*size
        path = [(*lug,width*.76)]
        at = k+sign*min(.35,.051*size/(ring.run-limb.stations[k-1].run))
        for j in range(n+1):
            angle = down + .055 + .89*j/n
            q = limb.offset(at,angle,.024*size)
            path.append((*q,width))
        path.append((*lug,width*.82))
        straps.append(path)
        stem(yard,path,5,BRASS if sign<0 and not yard.draft else IRON,'sling')
    i = round(.163*n)
    for j in (1+i,1+n-i):
        a,b = (path[j][:3] for path in straps)
        buckle(yard,a,b,ring.p,size)
    # The pitch is set by the clear distance, avoiding half-links at the
    # pear and giving a strong suspension silhouette even over the stair.
    collar(yard,lug,.081*size,.036*size,IRON,9)
    span = drop-fall
    count = max(2, round(span/(.158*size)))
    for i in range(count):
        pitch = span/count
        centre = add(lug,(0,-(i+.5)*pitch,0))
        link(yard,centre,.39+phase+i*tau*.25, pitch*.381, pitch*.637,
             pitch*.144, GILT if i%4==1 else BRASS)


def amber(yard, point, size, phase):
    """Five lobes swell around the spindle. The neck bends to follow the
    woody stem and the blossom end has folded in on itself."""
    profile = [(.342,.019),(.358,.053),(.408,.063),(.519,.082),(.622,.116),
               (.748,.153),(.881,.226),(.979,.281),(1.087,.303),(1.198,.288),
               (1.289,.233),(1.342,.171),(1.364,.102),(1.351,.061),(1.338,.009)]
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
        v = (.027+.842*(t-.342)) if i<13 else .954+.033*(i-13)
        coords.append([(j/sides+phase*.47,v) for j in range(sides+1)])
    yard.patch(AMBER,rows,coords,'amber',wrap=True)
    path = [(0,.083,.01,.044),(-.039,.176,.015,.037),(-.007,.227,.012,.026),
            (.037,.278,.001,.024),(.061,.318,.004,.03),(.052,.417,.017,.029)]
    stem(yard,[(*add(point(t), (x*size,0,z*size)),r*size) for x,t,z,r in path],
         6,BRASS,'stalk',flutes=1.28)


def clasp(yard, point, angle, metal):
    """Pressed leaves curl up from the cup, each on a single pin."""
    rows, coords = [], []
    guide = [(1.479,.092,.012),(1.442,.202,.031),(1.389,.311,.047),
             (1.334,.394,.052),(1.268,.461,.037),(1.196,.488,.018),(1.142,.497,.003)]
    for j,(t,r,w) in enumerate(guide):
        th = angle+.055*sin(t*7.9)
        row, uv = [], []
        for u in (-1,-.28,0,.28,1):
            rad = r+(.013 if not u else -.009*abs(u))
            row.append(point(t,rad,th+u*w/r))
            uv.append((angle+.131*u,.27*j))
        rows.append(row)
        coords.append(uv)
    yard.patch(metal,rows,coords,'pressed leaf',both=True)


def tracery(yard, point, size, angle, metal):
    """A pair of ogees spring from the bars to meet beneath the cap."""
    for sign in (-1,1):
        arch = [(.622,.349,.391,.014),(.52,.305,.366,.015),
                (.441,.286,.274,.013),(.382,.275,.109,.011),
                (.317,.266,.036,.012),(.273,.259,0,.013)]
        stem(yard,[(*point(t,r,angle+sign*a+.047*sin(4*t)),size*w)
                   for t,r,a,w in arch],3 if yard.draft else 4,metal,'ogee')
    if not yard.draft:
        bud = [(.243,.248,.013),(.285,.266,.029),(.317,.272,.017),(.374,.29,.003)]
        stem(yard,[(*point(t,r,angle+.044),size*w)for t,r,w in bud],
             5,BRASS,'pierced finial')


def votive(yard, limb, p, drop, size, phase):
    """Eight curved rails cradle a suspended amber pear."""
    size *= 1.076
    sling(yard,limb,p,drop,size,phase)
    crown = add(p,(0,-drop,0))
    def point(t,r=0,a=0):
        return add(crown,(size*r*cos(a),-size*t,size*r*sin(a)))
    def post(mat, profile, name):
        stem(yard,[(*point(t),size*r) for t,r in profile],
             12 if yard.draft else 16,mat,name,cap=True)
    post(IRON,[(-.037,.018),(.002,.076),(.044,.094),(.073,.082),
               (.11,.144),(.132,.129)],'bearing')
    amber(yard,point,size,phase)
    profile = [(.081,.091),(.129,.166),(.202,.231),(.312,.264),(.449,.289),
               (.611,.342),(.739,.402),(.884,.476),(1.016,.516),(1.145,.504),
               (1.255,.451),(1.348,.366),(1.427,.228),(1.451,.131)]
    for j in range(8):
        angle = phase+tau*j/8
        path = []
        for t,r in profile:
            a = angle+.047*sin(t*4)+.011*sin(8*t+phase)
            width = size*(.018+.008*abs(1-t)+.003*cos(11*t))
            path.append((*point(t,r,a),width))
        stem(yard,path,4,BRASS if j%2 else IRON,'votive rib')
        tracery(yard,point,size,angle+tau/16,BRASS if j%2 else GILT)
        if j%2:
            clasp(yard,point,angle+tau/16,GILT)
        if not yard.draft:
            stud = ((.849,.014),(.883,.034),(.913,.014))
            stem(yard,[(*point(t,.478+.38*(t-.883),angle-.025),r*size)
                       for t,r in stud],5,BRASS,'stud')
    for t,r,w,mat in ((.035,.079,.021,GILT),(.119,.151,.021,GILT),(.275,.258,.011,BRASS),
                      (.883,.477,.015,GILT),(1.333,.383,.017,BRASS),(1.429,.228,.027,IRON)):
        collar(yard,point(t),r*size,w*size,mat,16 if yard.draft else 24)
    post(BRASS,[(1.424,.17),(1.452,.204),(1.485,.11),(1.507,.05),
                (1.551,.032),(1.577,.046),(1.637,.009)],'calyx')
