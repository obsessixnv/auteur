"""The living ends of the Mother's three upper forks."""

from math import copysign, cos, sin, tau
from random import Random

from authoring.architecture.space import Z, add, cross, length, mul, seed_for, sub, unit
from .boughs import ARMS
from .carve import SHOOT, Surface, lerp, orthogonal, radial, stem
from .spurs import CLARET, blade


SCARLET = Surface('crimson', .163, emission=(.524,.027,.014))
VERMILION = Surface('crimson', .171, (.868,.985,.91), emission=(.512,.142,.094))

# Each spray grows from a bend in the old wood. The wider gaps between
# them admit the light and keep the openwork of the cages in silhouette.
# Station, sweep, rise, lean, thickness at the heel and number of laterals.
SPRAYS = {
    'stair': [
        (3,.86,1.51,-1.34,.104,3), (4,-.471,1.267,.871,.111,5),
        (8,1.325,.124,-.78,.086,5), (11,.62,-1.09,-.243,.052,3),
        (13,.9,.919,-.524,.083,5), (19,.473,.571,-.614,.054,3),
        (24,.472,-.837,.214,.048,2), (22,-.264,.314,-.531,.038,2),
        (21,.541,-.472,.136,.045,2),
        (12,.856,-.601,.827,.039,4)],
    'spur': [(2,.961,-1.116,-.249,.063,5), (4,.847,-.523,.115,.029,3)],
    'scion': [(2,.511,-.21,.434,.038,2), (4,-.34,.38,.081,.029,2)],
    'third': [
        (3,.72,.47,.74,.089,4), (5,.526,.983,-.682,.062,5),
        (6,.619,-.563,.916,.073,4), (7,-.417,1.071,.526,.067,6),
        (8,.359,.791,-.804,.055,4), (10,1.042,.427,.151,.041,5),
        (11,.798,.21,.526,.017,3),(4,-.677,-.599,.482,.054,3)],
    'plume': [
        (2,-.69,.67,.851,.075,4), (4,.346,1.402,.753,.08,6),
        (6,-.668,.796,-.333,.039,3), (7,.984,.16,.344,.024,3)],
    'finger': [
        (2,-.521,-.864,.736,.058,4), (3,.436,.317,-.747,.058,4),
        (5,.851,-.441,.507,.045,4), (6,.9,.224,-.174,.044,4),
        (8,.689,-.266,.517,.022,4),(3,-.567,-1.158,.23,.041,4)],
    'upper': [
        (4,-.438,1.247,-.22,.093,4), (6,1.074,.527,.928,.067,5),
        (8,1.013,-.254,.684,.053,4), (11,.58,-.32,.972,.023,3)],
    'crook': [
        (5,-.091,.764,.888,.066,2), (7,.63,-.424,-.349,.075,4),
        (11,1.035,-.711,-.297,.064,5), (12,1.138,-.282,.742,.046,5),
        (14,.496,-1.292,.729,.037,5)],
    'rake': [(2,.991,.471,.831,.062,4),(3,.157,-1.147,.134,.061,4)],
    'west': [
        (2,-1.472,.64,.861,.063,5), (5,-.536,-.968,-.534,.079,4),
        (6,-1.083,.72,-.574,.086,6), (7,-1.417,.382,.803,.062,6),
        (8,-1.004,-.326,.81,.046,5), (9,-1.586,.656,-.231,.03,5)],
}


def last_leaf(yard, seat, axis, broad, size, plump, curl, material, angle, fold=False):
    """Keep the leaves of a spray in one gust but let each turn on its stalk."""
    x,y,z = seat
    # Only the small folded leaves survived on the exposed windward spur.
    windward = x>14.8 and y>15 and z>3.4
    if windward:
        size *= .524
        plump *= .846
    if x>13.7 and 11.6<y<14.2 and z>5.38:
        size *= .812
    if y<11 or windward:
        blade(yard,seat,axis,broad,size,plump,curl,material,fold)
        return
    # Where the long chain swings the nearest shoot has been stripped bare.
    dx,dy,dz = sub(seat,ARMS['stair'][6][:3])
    if -4.54<dy<-.87 and ((dx-.84)/1.07)**2+(dz/.74)**2<1:
        return
    drift = sin(1.47*x+.89*y-.74*z)
    bend = cos(angle*1.231-.817*x+.913*z)
    # Strip whole patches on the windward side. The shaded west fork
    # retains its longer, closer sprays.
    sparse = .61 if x>8 and y<17 else .757
    if x>.2 and cos(1.893*x-1.391*y+.938*z)>sparse:
        return
    vein = unit(add(axis,(.177+.133*drift,-.153+.163*bend,.169*drift)))
    width = orthogonal(vein,broad)
    across = radial(width,cross(vein,width),.844*bend+.467*drift)
    plump *= .956+.133*drift
    size *= 1.055+.112*bend
    if yard.draft or fold:
        # A flatter six-corner approximation exposes slightly more blade.
        if yard.draft:
            size *= .911 if x>11 and y<16 else .971
        blade(yard,seat,vein,across,size,plump,curl,material,fold)
        return
    rib = cross(across,vein)
    twist = .511*bend+.313*drift
    edge = .464+.034*bend

    def point(t,w):
        side = radial(across,rib,twist*(t-.43))
        along = add(vein,mul(rib,2*curl*t))
        along = add(along,mul(cross(side,vein),twist*w*plump))
        normal = yard.frame.turn(unit(cross(side,along)))
        spine = add(mul(vein,t),mul(rib,curl*t*t))
        p = yard.point(add(seat,mul(add(spine,mul(side,w*plump)),size)))
        # Stretch the veins out to the bronze margin.
        u = .5+copysign(edge,w) if w else .5
        return p,normal,(u,t)

    def front(*knots):
        p,n,uv = zip(*knots)
        yard.face(material,p,n,uv,'leaf')
        # Reverse the winding around the first corner. Both sides
        # of a twisted quad must use the same diagonal.
        p,n,uv = zip(knots[0],*knots[:0:-1])
        yard.face(material,p,[mul(v,-1) for v in n],uv,'leaf')

    lo,hi = point(.21,-.714),point(.21,.709)
    front(point(0,0),hi,lo)
    for t,r in ((.424,1.),(.698,.626+.129*drift)):
        left,right = point(t,-r),point(t,r)
        front(lo,hi,right,left)
        lo,hi = left,right
    front(lo,hi,point(1,0))


def tuft(yard, rng, nodes, count, colour):
    """Several blades nearly flat to the wind and a few rolled backs."""
    angle = rng.uniform(0,tau)
    span = len(nodes)-1
    for i in range(count):
        t = span * (.19+.797*(i+rng.uniform(.18,.93))/count)
        j = int(t)
        p,q = nodes[j:j+2]
        seat = lerp(p,q,t-j)
        stem_axis = unit(sub(q,p))
        side = orthogonal(stem_axis)
        normal = cross(stem_axis,side)
        angle += rng.uniform(2.16,2.77)
        wing = radial(side,normal,angle)
        axis = add(add(wing,mul(stem_axis,rng.uniform(.04,.89))),(.2,rng.uniform(-.48,.61),0))
        broad = add(cross(Z,axis),mul(wing,rng.uniform(-.64,.52)))
        size = rng.uniform(.151,.281)*(1.08 if i==0 else .93)
        material = CLARET if rng.random()<colour else VERMILION
        last_leaf(yard,seat,axis,broad,size,rng.uniform(.26,.374),rng.uniform(-.34,.28),material,angle)


def cane(yard, rng, root, direction, radius, count):
    """Diminishing segments with stiff elbows at the fruiting spurs."""
    axis = unit(direction)
    u = orthogonal(axis)
    v = cross(axis,u)
    line = []
    for j in range(count+1):
        t = j/count
        wave = radial(u,v,rng.uniform(0,tau))
        drift = length(direction)/count*rng.uniform(.089,.337) if j else 0
        p = add(root,add(mul(direction,t),mul(wave,drift)))
        radius_here = radius*(1.025-.792*t)
        line.append((*p,radius_here))
    stem(yard,line,4 if radius<.04 else 6,SHOOT,
         'pear whip',phase=rng.random(),flutes=.53)
    return [p[:3] for p in line]


def scion(yard,seed,seat,normal):
    """An old graft has struck, low on the underside of the long arm."""
    rng = Random(seed_for(seed,'returning sap'))
    path = [(*seat,.045),(*add(seat,mul(normal,.151)),.056),
            (*add(seat,mul(normal,.286)),.043)]
    for dx,dy,dz,r in ((.179,-.432,.142,.03),(.136,-.623,.277,.022),
                       (.037,-.756,.334,.015),(.064,-.917,.473,.007)):
        path.append((*add(seat,(dx,dy,dz)),r))
    stem(yard,path,6,SHOOT,'new scion',step=.13,phase=rng.random(),flutes=1.04)
    for j,direction,count in (
            (2,(-.237,-.006,.214),3),(3,(.252,-.117,.214),4),
            (4,(-.482,-.114,.213),5),(5,(.296,-.231,.173),2)):
        whip = cane(yard,rng,path[j][:3],direction,.016,4)
        tuft(yard,rng,whip,count,.341)
    tuft(yard,rng,[p[:3] for p in path[-3:]],4,.43)


def sprays(yard, seed, name, arm):
    for j,(k,dx,dy,dz,radius,n) in enumerate(SPRAYS[name]):
        rng = Random(seed_for(seed,f'{name} spray {j}'))
        heading = dx,dy,dz
        shade = rng.uniform(.19,.62)
        bare = (name=='stair' and k>=18) or name=='scion'
        root = arm[k][:3]
        if name=='stair' and k==4:
            # The first lateral clears the raised bark at the crotch.
            root = add(root,(0,0,.79*arm[k][3]))
        main = cane(yard,rng,root,heading,radius,n+2)
        lean = unit(heading)
        axis = orthogonal(lean)
        side = cross(lean,axis)
        angle = rng.uniform(0,tau)
        for i in range(n):
            anchor = main[2+i]
            angle += rng.uniform(2.32,2.61)
            turn = radial(axis,side,angle)
            aim = unit(add(turn, mul(lean,rng.uniform(.073,.841))))
            span = rng.uniform(.218,.835)*(1.159-.54*i/n)
            minor = cane(yard,rng,anchor,mul(aim,span),min(.036,radius*.644),4)
            if not bare or rng.random()<.42:
                tuft(yard,rng,minor,rng.randint(3,8),shade)
            if not bare and span>.416:
                fork = unit(add(aim,mul(lean,-.87)))
                tip = cane(yard,rng,minor[2],mul(fork,span*.68),.018,3)
                tuft(yard,rng,tip,rng.randint(2,6),shade)
        if not bare:
            tuft(yard,rng,main[-3:],rng.randint(3,7),shade)
