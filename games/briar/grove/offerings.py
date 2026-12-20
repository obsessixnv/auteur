"""Votive cages hung from the live boughs of the Mother Tree."""

from math import atan2, cos, hypot, sin, tau

from authoring.architecture.space import X, Y, Z, add, length, mul, sub
from .carve import GILT, Surface, radial, stem
from .spurs import BRASS, collar

IRON = Surface('gilt', .516, (.259, .294, .36))
AMBER = Surface('honey', .861, emission=(2.492, 1.45, .511))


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
    """The brightest part lies beneath the pear's broad shoulder."""
    profile = [(.353,.019),(.448,.074),(.561,.116),(.738,.164),(.866,.246),
               (.951,.292),(1.074,.304),(1.181,.285),(1.248,.242),
               (1.326,.149),(1.344,.092),(1.311,.008)]
    sides = 12 if yard.draft else 18
    rows, coords = [], []
    for i,(t,r) in enumerate(profile):
        row = []
        for j in range(sides):
            a = tau*j/sides + phase + t*.14
            q = point(t, r*(1+.051*sin(a*5-.43+t)), a)
            row.append(add(q,(size*.028*cos(t*4.8),0,size*.014*sin(t*4))))
        rows.append(row)
        v = (t-.346) if i<len(profile)-1 else 1.015
        coords.append([(j/sides,v) for j in range(sides+1)])
    yard.patch(AMBER,rows,coords,'amber',wrap=True)
    # The little bent stalk is clamped into the bearing above.
    path = [(0,.106,.017,.041),(.042,.194,.013,.028),(.061,.32,.01,.021),
            (.026,.359,.003,.026),(-.012,.415,.006,.02)]
    stem(yard,[(*add(point(t), (x*size,0,z*size)),r*size) for x,t,z,r in path],
         6,GILT,'stalk')


def votive(yard, limb, p, drop, size, phase):
    """The pear is caged in a turned cup with eight open ribs."""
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
    profile = [(.131,.139),(.273,.171),(.529,.204),(.756,.31),(.885,.417),
               (.999,.48),(1.128,.487),(1.237,.453),(1.334,.366),(1.403,.242)]
    for j in range(8):
        path = []
        for t,r in profile:
            a = phase+tau*j/8+.126*sin(t*4.79)
            width = size*(.023+.008*abs(1-t))
            path.append((*point(t,r,a),width))
        stem(yard,path,4 if yard.draft else 5,BRASS if j in (1,3,5) else IRON,'votive rib')
    for t,r,w,mat in ((.035,.079,.023,GILT),(.14,.155,.029,GILT),(.327,.184,.023,BRASS),
                      (1.063,.486,.023,BRASS),(1.338,.363,.029,GILT),(1.409,.255,.036,IRON)):
        collar(yard,point(t),r*size,w*size,mat,12 if yard.draft else 17)
    post(BRASS,[(1.36,.231),(1.389,.285),(1.437,.211),(1.486,.11),
                (1.523,.083),(1.551,.104),(1.676,.012)],'calyx')
    if not yard.draft:
        for j in range(8):
            a = phase+tau*j/8-.098
            # Small gilt lozenges at the widest binding.
            path = [(1.003,.014),(1.061,.043),(1.122,.013)]
            stem(yard,[(*point(t,.492,a),w*size) for t,w in path],5,GILT,'stud')
