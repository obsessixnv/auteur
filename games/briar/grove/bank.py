"""Winter plants along the masonry. The exposed face of a wall is +Z."""

from math import cos, pi, sin, tau
from random import Random

from authoring.architecture.space import X, Y, Z, add, cross, mul, seed_for, sub, unit
from .carve import LAC, Surface, lerp, orthogonal, radial, stem
from .fallen import HAY, REED, soil
from .winter import DARK, RUSSET, cluster, cork


BEARD = Surface('lichen', .326)
MOSS = Surface('lichen', .377, (.816,.771,.641))
SPORE = Surface('straw', .301, (.731,.696,.575))


def cushion(yard, rng, x, width, height):
    """The back edge dies into the coping. The front rolls over the nose."""
    guide = [(-.142,-.014),(-.116,.62),(-.078,.87),(-.032,1),
             (.48,.83),(.78,.32),(.68,-.042),(.48,-.093),(-.013,-.156)]
    rows, coords = [], []
    n = 7 if yard.draft else 11
    phase = rng.random()*tau
    for i,(y,z) in enumerate(guide):
        row, uv = [], []
        for j in range(n+1):
            u = 2*j/n-1
            # Keep a small, buried cross-section at each end. Collapsing
            # the two outer rows to a point also collapses the UV basis.
            r = 1-.869*u*u
            scale = r*height*(1+.19*sin(phase+u*5.61)+rng.uniform(-.19,.17))
            y0 = y*scale-.006 if y>0 else y*(1.06+rng.uniform(-.21,.19))
            z0 = z*scale-.011 if z>0 else z*rng.uniform(.8,1.24)
            a = x+width*(u+rng.uniform(-.051,.051))
            row.append((a,y0,z0))
            uv.append((a/BEARD.span,phase+i*.122))
        rows.append(row)
        coords.append(uv)
    yard.patch(BEARD,rows,coords,'cushion')


def frond(yard,rng,p,reach,width,side,mat):
    """Wet, snapped fibres branch at the outer edge of the curtain."""
    phase = rng.uniform(0,tau)
    sway = rng.uniform(-.051,.049)
    turn = rng.uniform(-.84,.77)
    u = rng.random()
    def ribbon(start,run,wide,roll,bend,n):
        centres, rows, coords = [], [], []
        for k in range(n+1):
            t = k/n
            x = bend*t+.009*sin(phase+t*6)*t
            c = add(start,(x,-run*t,.017*sin(pi*t)+.009*t))
            strip = radial(X,Z,roll+turn*t+.17*sin(phase+13*t))
            span = wide*(.061+.93*sin((t*.84+.16)*pi)**.76)
            a,b = span*rng.uniform(.52,1.44),span*rng.uniform(.836,1.31)
            centres.append(c)
            rows.append((add(c,mul(strip,-a)),add(c,mul(strip,b))))
            v = start[1]/mat.span-run*t/mat.span
            coords.append(((u-a/mat.span,v),(u+b/mat.span,v)))
        yard.patch(mat,rows,coords,'lichen frond',both=True)
        return centres
    axis = ribbon(p,reach,width,side,sway,6)
    for i in (2,4):
        r = rng.uniform(.26,.64)
        sign = -1 if i==2 else 1
        ribbon(axis[i],reach*r,width*.49,side+turn,r*.031*sign,3)


def moss(yard, seed):
    """1.6 m of coping. Set the origin on its exposed upper edge."""
    rng = Random(seed_for(seed,'beards'))
    surface = Random(seed_for(seed,'lappets'))
    for j in range(7):
        x = (j-3)*.204+rng.uniform(-.081,.087)
        width = rng.uniform(.058,.192)
        height = rng.uniform(.026,.054)
        mass = rng.uniform(.092,.287) if j%3 else rng.uniform(.315,.494)
        cushion(yard,surface,x,width,height)
        for k in range(rng.randint(2,4)):
            u = rng.uniform(-.86,.86)
            start = x+width*u
            z = height*.43*(1-u*u)
            p = (start,-.024,z)
            extent = mass*rng.uniform(.46,1.13)
            r = rng.uniform(.007,.025)
            path = []
            bend = rng.uniform(-.079,.054)
            for i,(t,w) in enumerate(((0,.531),(.12,1),(.29,.746),(.45,.928),
                                       (.65,.498),(.82,.53),(1,.114))):
                dx = bend*t+rng.uniform(-.012,.013)*t
                dz = t*(.06-.049*t+rng.uniform(-.011,.013))
                v = add(p,(dx,-t*extent,dz))
                path.append((*v,r*w))
            mat = MOSS if k%3 else BEARD
            stem(yard,path,5,mat,'hanging moss',flutes=1.45,twist=.243,phase=rng.random())
            for i in (1,2,4,5):
                origin = path[i][:3]
                frond(yard,surface,origin,extent*rng.uniform(.248,.434),r*rng.uniform(.26,.68),
                      rng.uniform(-.784,.82),BEARD if i%2 else MOSS)
                if not yard.draft and i in (2,4):
                    # Individual grey hairs emerge below the darker veil.
                    q = add(origin,(surface.uniform(-.026,.028),-.064,.027))
                    a = add(q,(surface.uniform(-.024,.016),-surface.uniform(.057,.168),-.008))
                    stem(yard,[(*origin,.0047),(*q,.0036),(*a,.0009)],3,BEARD,
                         'lichen fibre',phase=surface.random())


def thorn(yard,rng,root,axis,size):
    # A claw, swollen at the heel and curled back towards the sun.
    spine = unit(add(axis, (rng.uniform(-.22,.22),0,.41)))
    p = add(root,mul(spine,size*.269))
    q = add(root,mul(add(spine,(0,.127,0)),size*.74))
    tip = add(root,mul(add(spine,(0,.461,0)),size))
    stem(yard,[(*root,.135*size), (*p,.189*size),(*q,.072*size),(*tip,.0011)],
         5,RUSSET,'claw',phase=rng.random())


def vine(yard,seed):
    """A wall foot, roughly 2.3 m wide. The root follows a mortar bed."""
    rng = Random(seed_for(seed,'bramble'))
    relief = Random(seed_for(seed,'bur'))
    base = rng.uniform(-.319,.311)
    tall = rng.choice((-1,1))
    for sign in (-1,1):
        nodes = []
        rise = rng.uniform(.68,.967) if sign==tall else rng.uniform(.36,.74)
        for i,(t,h,r) in enumerate(((0,-.041,.057),(.073,.092,.062),(.209,.149,.046),
                                    (.322,.131,.043),(.358,.276,.039),(.531,.323,.037),
                                    (.742,.371,.032),(.761,.534,.029),(.633,.691,.024),
                                    (.721,.807,.023),(.857,.887,.017),(.941,.96,.011),
                                    (1,1.046,.003))):
            x = base*(1-t) + sign*t + rng.uniform(-.061,.059)
            y = h*rise + rng.uniform(-.03,.026) if i else -.082
            z = .029 + rng.uniform(-.009,.041) if i else .111
            nodes.append((x,y,z,r*rng.uniform(.84,1.09)))
        limb = stem(yard,nodes,7 if yard.draft else 9,DARK,'hedge',
                    step=.093,twist=1.29,flutes=1.21,phase=rng.random())
        cork(yard,limb,relief,5 if yard.draft else 11)
        # A low strand passes in front of the thicker root, then disappears
        # in the mortar. Use the same centre line where they twist together.
        echo = []
        for i,node in enumerate(nodes[:7]):
            t = i/6
            delta = (.04*sin(i*1.3), .043*cos(i*1.1)-t*t*.338,.026+.029*sin(i*1.7))
            echo.append((*add(node,delta),.024*(1.1-.73*t)))
        stem(yard,echo,6,RUSSET,'twining stem',step=.077,
             twist=.96,flutes=1.08,phase=rng.random())
        for i in range(1,len(nodes)-1):
            p = nodes[i][:3]
            axis = unit(sub(nodes[i+1],nodes[i-1]))
            side = unit(cross(axis,Z))
            span = rng.uniform(.068,.137)
            for hand in (-1,1):
                direction = add(mul(side,hand),mul(axis,rng.uniform(-.83,.08)))
                thorn(yard,rng,p,direction,span)
            if i%2:
                # The lateral can be dead at the tip, still red, or bearing
                # a single shrivelled dark fruit.
                a = rng.uniform(-.97,.955)
                v = unit((sign*a,rng.uniform(.37,1),.124))
                q = add(p,mul(v,rng.uniform(.067,.124)))
                tip = add(q,mul(add(v,(-sign*.51,.17,-.28)),rng.uniform(.051,.166)))
                path = [(*p,.017),(*q,.011),(*tip,.0026)]
                stem(yard,path,5,DARK,'lateral',step=.071,phase=rng.random())
                thorn(yard,rng,q,mul(side,-sign),span*.69)
                if rng.random()<.54:
                    cluster(yard,rng,path,.436)
                elif rng.random()<.42:
                    stem(yard,[(*add(tip,(0,-t,0)),r) for t,r in
                         ((0,.0036),(.029,.006),(.057,.019),(.082,.024),(.096,.003))],
                         6,LAC,'winter hip',cap=True,flutes=.61)


def blade(yard,rng,p,side,reach,tilt,width,mat):
    # A dry blade changes from a vertical fold to a curling flat ribbon.
    angle = rng.uniform(-.71,.86)
    fold = rng.uniform(.38,.93)
    lean = rng.uniform(.073,.21)*reach
    uv = rng.random()
    rows, coords, path = [], [], []
    n = 4 if yard.draft else 6
    for i in range(n+1):
        t = i/n
        x = t*t*tilt*(1.13-.52*t)
        y = t-t**3*tilt*fold
        path.append(add(add(p,mul(side,reach*x)),(lean*t*t,reach*y,0)))
    guide = cross(side,Y)
    for i,c in enumerate(path):
        t = i/n
        axis = unit(sub(path[min(n,i+1)],path[max(0,i-1)]))
        guide = orthogonal(axis,guide)
        across = radial(guide,cross(axis,guide),angle+t*.971)
        w = width*(1-.944*t**3)
        rows.append([add(c,mul(across,w*j)) for j in (-1,1)])
        coords.append(((uv,1-t),(uv+.041,1-t)))
    yard.patch(mat,rows,coords,'reed blade',both=True)


def panicle(yard,rng,p,height):
    lean = rng.uniform(.067,.289)
    s = rng.uniform(-.144,.083)
    q = add(p,(lean*.18,height*.47,s*.27))
    a = add(p,(lean,height*.87,s))
    direction = unit(sub(a,q))
    tip = add(a,mul(direction,height*.214))
    stem(yard,[(*p,.0061),(*q,.0047),(*a,.0031),(*tip,.0011)],
         4,HAY,'culm',phase=rng.random())
    side = orthogonal(direction)
    for k in range(8):
        t = (k+.31)/8
        root = lerp(a,tip,t)
        axis = radial(side,cross(direction,side),k*2.39)
        branch = add(direction,mul(axis,.39+.744*(1-t)))
        end = add(root,mul(branch,.058*(1.26-.6*t)))
        husk = lerp(root,end,.43)
        stem(yard,[(*root,.002),(*husk,.0061),(*end,.0011)],
             3,SPORE if k%3 else REED,'seed husk')


def reeds(yard,seed):
    """A clump of last summer's reeds, about a metre across at the tips."""
    rng = Random(seed_for(seed,'fen'))
    for i in range(5):
        x,z = rng.uniform(-.218,.136),rng.uniform(-.228,.194)
        h = rng.uniform(.47,.778)
        soil(yard,rng,x,z,.131,.116,.024)
        for j in range(20):
            p = (x+rng.uniform(-.11,.092),-.034,z+rng.uniform(-.111,.087))
            side = radial(X,Z,rng.random()*tau)
            tilt = rng.uniform(.16,1.21)
            reach = h*rng.uniform(.54,1.119)
            blade(yard,rng,p,side,reach,tilt,rng.uniform(.0047,.0123),
                  rng.choice((SPORE,REED,REED,HAY)))
        for j in range(2):
            p = (x+rng.uniform(-.057,.05),-.024,z+rng.uniform(-.066,.054))
            panicle(yard,rng,p,h*rng.uniform(.975,1.273))
