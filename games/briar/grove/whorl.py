"""Old fruiting spurs on the outside of the living crown."""

from math import tau
from random import Random

from authoring.architecture.space import Z, add, cross, length, mul, seed_for, sub, unit
from .boughs import ARMS, HEART, OFFERINGS
from .canopy import VERMILION, last_leaf
from .carve import RAW, cubic, lerp, orthogonal, radial, stem
from .elder import SERE
from .spurs import CARMINE, CLARET, blade


# Long laterals, each measured back to one bud on its parent. The youngest
# wood leans into the light above, and the heavier laden shoots bow down.
LATERALS = [
    ('consecration', 6, 0.084, [
        (0.607, -0.101, 0.49), (0.992, 0.458, 0.87),
        (1.248, 0.135, 1.3), (1.851, 0.667, 1.7),
        (2.211, 0.365, 2.23), (2.554, 0.446, 2.8),
        (2.821, -0.039, 3.08)]),
    ('heart', 18, 0.171, [
        (0.38, -0.034, 0.897), (0.907, -0.028, 1.447),
        (1.052, -0.027, 1.987), (1.163, -0.518, 2.577),
        (1.427, -0.683, 3.127), (1.827, -0.29, 3.477)]),
    ('upper', 4, 0.119, [
        (0.524, 0.273, -0.137), (1.176, 0.122, 0.233),
        (1.531, 0.198, 1.077), (1.747, -0.038, 1.694),
        (2.296, -0.146, 2.174), (3.061, -0.397, 2.096)]),
    ('upper', 6, .109, [
        (.672,.152,-.25), (1.63,.281,-.743), (2.188,.863,-1.166),
        (2.985,.961,-1.609)]),
    ('third', 2, .101, [
        (.154,-.469,.449), (.594,-.55,.609),
        (.967,-1.279,.998), (1.406,-1.206,1.295)]),
    ('third', 4, 0.147, [
        (0.705, 0.347, -0.067), (1.216, 1.013, -0.294),
        (1.717, 1.006, -0.407), (2.661, 1.816, -0.857),
        (3.478, 2.119, -1.364), (4.417, 2.911, -1.747),
        (5.477, 3.206, -2.088)]),
    # The lightest crop hangs just beyond the iron band.
    ('third', 10, .048, [
        (-.104,-.514,.35), (-.437,-.918,.718), (-.312,-1.228,.856)]),
    ('plume', 6, 0.069, [
        (0.255, -0.066, 0.494), (0.54, -0.313, 0.68),
        (0.88, -0.23, 0.911), (1.193, -0.636, 1.13),
        (1.421, -0.584, 1.408), (1.657, -1.027, 1.82)]),
    ('scion', 2, .033, [
        (-.039,.093,.295), (-.262,.123,.622), (-.287,.088,.993)]),
    ('stair', 18, .066, [
        (.162,-.498,.134), (.303,-.682,.527), (.113,-1.214,1.055),
        (.031,-1.329,1.746), (-.064,-1.584,2.142)]),
    ('finger', 3, 0.079, [
        (.825,.216,-.307), (1.541,.172,-.663), (2.146,.435,-.919)]),
    ('finger', 5, 0.048, [
        (.176,-.321,.33), (.294,-.505,.68),
        (.227,-.921,1.043), (.37,-1.162,1.17)]),
    ('spur', 2, 0.12, [
        (0.229, -0.584, 0.55), (0.133, -1.163, 0.94),
        (0.524, -1.555, 1.608), (0.617, -2.205, 1.862),
        (1.039, -2.113, 2.447), (1.282, -2.516, 2.653)]),
    ('rake', 2, 0.111, [
        (0.234, -0.245, 0.555), (0.448, -0.798, 0.954),
        (0.717, -1.205, 1.38), (0.786, -1.5, 1.897),
        (0.698, -2.027, 2.275), (0.856, -2.307, 2.605)]),
]

# Leave the old hinges at the roots of these arms intact.
FIRST_BUD = {'third': 1, 'upper': 2, 'finger': 1, 'plume': 1, 'spur': 1,
             'reach': 2, 'crown': 3, 'rake': 1}


def burrs(path, rng, first=0, strain=1, cinch=None):
    """The annual shoot narrows, then swells around a dormant bud.

    Wind and the pull of each new bud impart a twist to the cane. Keep
    the old fork and graft positions fixed as the grain rolls past them.
    """
    result = []
    angle = rng.uniform(0,tau)
    prev = None
    for i,(p,q) in enumerate(zip(path,path[1:])):
        result.append(p)
        if i < first or (cinch and i in (cinch-1,cinch)):
            continue
        along = sub(q,p)
        tangent = unit(along)
        axis = orthogonal(tangent,prev)
        prev = axis
        side = cross(tangent,axis)
        angle += rng.uniform(2.16,2.95)
        span = length(along)
        sweep = min(.127,span*rng.uniform(.057,.143))*strain
        before = path[max(i-1,0)]
        after = path[min(i+2,len(path)-1)]
        heel = rng.uniform(.397,.598)
        for t,turn,wobble,scale in (
                (heel-.192,-.613,.736,.916),(heel,.0,1.0,1.163),
                (heel+.177,1.151,.714,.844)):
            centre = cubic(before,p,q,after,t)
            wave = radial(axis,side,angle+turn)
            delta = add(centre,mul(wave,sweep*wobble))
            result.append((*delta,centre[3]*(1+(scale-1)*strain)))
    result.append(path[-1])
    return result


def articulate(seed,name,path):
    if name not in FIRST_BUD:
        return path
    rng = Random(seed_for(seed,'burred '+name))
    tied = next((k for arm,k,_,_ in OFFERINGS if arm==name),None)
    return burrs(path,rng,FIRST_BUD[name],.68,tied)


def curl(yard,rng,start,along,size,phase):
    tangent = unit(along)
    axis = orthogonal(tangent)
    side = cross(tangent,axis)
    spine = [(*start,size*.436)]
    for t,d,bend,r in ((.224,.044,.023,.83),(.436,.086,.687,.756),
                       (.511,.093,.953,.874),(.746,.041,1.441,.45),
                       (1.,.026,3.713,.122)):
        turn = radial(axis,side,phase+bend)
        v = add(mul(along,t),mul(turn,d))
        spine.append((*add(start,v),size*r))
    stem(yard,spine,4 if yard.draft else 5,RAW,'winter spur',phase=rng.random(),
         twist=.84,flutes=.931)
    return [p[:3] for p in spine]


def flare(yard,rng,twig,count,back,fold=False):
    """One side exposes the blade, the other catches just its folded lip."""
    phase = rng.uniform(0,tau)
    for i in range(count):
        u = (len(twig)-1)*(.219+.78*(i+rng.random())/count)
        j = int(u)
        a,b = twig[j:j+2]
        seat = lerp(a,b,u-j)
        tip = unit(sub(b,a))
        broad = orthogonal(tip)
        side = cross(tip,broad)
        phase += rng.uniform(2.16,2.71)
        spoke = radial(broad,side,phase)
        direction = add(add(spoke,mul(tip,rng.uniform(.17,1.03))),
                        (.231,rng.uniform(-.58,.13),.089))
        across = add(cross(Z,direction),mul(spoke,rng.uniform(-.638,.571)))
        size = rng.uniform(.148,.287)
        shade = rng.random()
        pigment = CLARET if shade<back else CARMINE if shade<back+.138 else VERMILION
        last_leaf(yard,seat,direction,across,size,rng.uniform(.243,.387),
                  rng.uniform(-.373,.361),pigment,phase,fold)


def winter_tip(yard,seed):
    """A two-year spur with a few short-lived buds on its bent tip."""
    rng = Random(seed_for(seed,'bare whip'))
    root = ARMS['stair'][-1][:3]
    whip = [(0,0,0,.042),(.344,.011,-.016,.038),(.606,.117,.033,.041),
            (.628,.199,.296,.028),(.992,.306,.258,.036),
            (1.409,.339,.032,.026),(1.687,.374,.052,.027),
            (2.064,.298,.041,.016)]
    fork = [(*whip[3][:3],.027),(.601,.369,.461,.021),
            (.835,.444,.484,.024),(.955,.658,.563,.021),
            (1.177,.671,.705,.017)]
    for path in (whip,fork):
        wood = [(*add(root,p),r) for *p,r in path]
        stem(yard,burrs(wood,rng,strain=.846),5 if yard.draft else 7,
             SERE,'winter spur',cap=True,twist=.713,phase=rng.random(),flutes=.931)
    for p,axis,r in ((whip[4],(.031,-.331,.109),.027),
                     (whip[5],(.154,.25,-.101),.024),
                     (whip[6],(.403,.281,.059),.022),
                     (whip[6],(-.028,-.419,.218),.018),
                     (fork[2],(-.082,.194,.078),.019)):
        curl(yard,rng,add(root,p),axis,r,rng.uniform(0,tau))
    for p in (whip[2],whip[4],whip[6],fork[2],fork[3]):
        v = (rng.uniform(.26,.86),rng.uniform(-1,1),rng.uniform(-.51,.49))
        blade(yard,add(root,p),v,cross(Z,v),rng.uniform(.094,.14),.306,-.26,CLARET)


def whorls(yard,seed):
    winter_tip(yard,seed)
    for name,k,radius,path in LATERALS:
        rng = Random(seed_for(seed,f'{name} lateral {k}'))
        root = (HEART if name=='heart' else ARMS[name])[k][:3]
        spine = [(*root,radius*.861)]
        for i,p in enumerate(path):
            width = radius*(1.07-.958*(i+1)/len(path))
            if name=='third' and k==10:
                width = max(.021,width)
            spine.append((*add(root,p),width))
        nodes = burrs(spine,rng)
        stem(yard,nodes,5 if yard.draft else 7,SERE,'winter spur',cap=True,
             twist=rng.uniform(-.781,.671),phase=rng.random(),flutes=1.179)
        phase = rng.uniform(0,tau)
        dark = rng.uniform(.067,.321)
        fold = not yard.draft and name in ('finger','spur','rake')
        for i in range(1,len(path)+1):
            anchor = spine[i][:3] if i<len(path) else lerp(spine[i],nodes[-2],.631)[:3]
            tangent = unit(sub(anchor,spine[i-1]))
            phase += rng.uniform(2.117,2.661)
            side = orthogonal(tangent)
            out = radial(side,cross(tangent,side),phase)
            extent = rng.uniform(.443,.983)*(1.12-.374*i/len(path))
            if name in ('scion','stair'):
                extent *= .608
            aim = unit(add(out,mul(tangent,rng.uniform(.31,1.24))))
            r = min(.047,.479*spine[i][3]+.013)
            twig = curl(yard,rng,anchor,mul(aim,extent),r,phase)
            if i>1 or rng.random()>.43:
                flare(yard,rng,twig,rng.randint(3,7),dark,fold)
            if extent>.6:
                fork = unit(add(aim,mul(tangent,-1.071)))
                vane = curl(yard,rng,twig[3],mul(fork,extent*.719),r*.491,-phase)
                flare(yard,rng,vane,rng.randint(2,6),dark)
        flare(yard,rng,[p[:3] for p in nodes[-6:]],rng.randint(4,8),dark)
