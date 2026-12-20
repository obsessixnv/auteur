"""Black firs on the hanging ledges and a small bell house across the gorge."""

from math import cos, sin, tau
from random import Random

from authoring.architecture.space import add, cross, dot, mul, sub, unit

from .carve import Surface, lerp


FIR = Surface('fir', 1.37)
WALL = Surface('scree', 4.15, (.778,.781,.809))
ASH = Surface('drift', 3.78, (.515,.49,.474))
SLATE = Surface('scree', 3.13, (.121,.163,.252))
TALLOW = Surface('drift', 1.62, (.35,.23,.09), emission=(.99,.336,.081))


def face(yard, material, points, name):
    a,b,c = points[:3]
    n = unit(cross(sub(b,a),sub(c,a)))
    i = max(range(3),key=lambda j: abs(n[j]))
    u,v = (i+1)%3,(i+2)%3
    scale = material.span
    local = [sub(p,yard.origin) for p in points]
    yard.face(material,local,(n,)*len(local),[(p[u]/scale,p[v]/scale) for p in local],name)


def girth(yard, material, rings, name):
    count = len(rings[0])
    for lower,upper in zip(rings,rings[1:]):
        for i in range(count):
            j = (i+1)%count
            face(yard,material,(lower[i],lower[j],upper[j],upper[i]),name)


def tuft(yard, start, end, skirt):
    """A pair of fans sharing a radial field of needles. Split only where
    the branch kinks tightly enough to expose the underside of a shoot.
    """
    count = len(skirt)
    points = [sub(p,yard.origin) for p in (*skirt,start,end)]
    caps = []
    sums = [(0,0,0) for _ in points]
    for i in range(count):
        j = i-1 if i else count-1
        for a,b,c in ((count,i,j), (count+1,j,i)):
            u = sub(points[b],points[a])
            v = sub(points[c],points[a])
            n = unit(cross(u,v))
            for k in (a,b,c):
                sums[k] = add(sums[k],n)
            caps.append(((a,b,c),n))
    shade = [unit(n) if dot(n,n)>1e-8 else (0,0,0) for n in sums]
    chart = [(i/count,.5) for i in range(count)]+[(.5,0),(.5,1)]
    for tri,n in caps:
        uv = [chart[k] for k in tri]
        if abs(tri[1]-tri[2])>1:
            uv[tri.index(0)] = (1,.5)
        normals = [shade[k] if dot(n,shade[k])>.113 else n for k in tri]
        yard.face(FIR,[points[k] for k in tri],normals,uv,'fir')


def fringe(yard,a,b,c):
    """Light both sides of the fine, hanging end of a fir spray."""
    face(yard,FIR,(a,b,c),'sprays')
    face(yard,FIR,(a,c,b),'sprays')


def pennant(yard,stem,h,spread,skirt,wind,seed,dead,near):
    """The windward branches are short and lifted at the tip. On the other
    side longer boughs trail almost vertical strings of dark needles.
    """
    rng = Random(seed+18)
    count = (24 if yard.draft else 36)+int(h*1.31)
    if near:
        count = int(count*1.68)
    if dead:
        count = int(count*.51)
    curl = rng.uniform(-.13,.14)
    turn = rng.uniform(0,tau)
    for j in range(count):
        twig = Random(seed*217+j)
        v = (j+rng.uniform(.12,.86))/count
        t = skirt+(1-(1-v)**1.11)*((.731 if dead else .984)-skirt)
        a = turn+2.39*j+rng.uniform(-.441,.67)
        axis = (cos(a),0,sin(a))
        side = (-sin(a),0,cos(a))
        scale = rng.uniform(.62,1.31)*(1+.29*cos(a-wind))*(1-v*.983)**.706
        reach = h*spread*scale*(.774 if dead else 1)
        fall = reach*rng.uniform(.349,.651)
        rise = rng.uniform(-.36,.1)+.46*v
        attach = stem(t)

        def grow(x,y,z):
            return add(attach,add(mul(axis,x*reach),
                    add(mul(side,reach*(z+curl*x*x)),(0,fall*(y+x*rise),0))))
        # A concave shoulder and a slightly lifted tip. Fine cross-shoots
        # share the two edges below the spine, including on the crown.
        width = rng.uniform(.124,.261) if not dead else rng.uniform(.033,.092)
        shaft = stem(t+min(.028,.44*fall/h))
        tip = grow(1,rng.uniform(-.419,.073),rng.uniform(-.084,.093))
        left = grow(.327,-.167,width)
        right = grow(.352,-.197,-width)
        ridge = grow(.391,.173,.013)
        low = grow(.339,rng.uniform(-.68,-.424),.018)
        tuft(yard,shaft,tip,(right,ridge,left,low))

        # A few broken branches keep only the bare spine.
        if dead and rng.random()<.54:
            continue
        n = 4 if yard.draft else 6
        if near:
            n += 2
        for k in range(n):
            sign = 1 if (k+j)%2 else -1
            edge = left if sign > 0 else right
            along = (k+twig.uniform(.16,1.7))/(n+1)
            along = .995*along**1.017
            p = lerp(edge,tip,along)
            q = lerp(ridge,tip,along+twig.uniform(.133,.308)*(1-.63*along))
            dx = twig.uniform(.073,.317)*reach*(1-.452*along)
            dz = twig.uniform(.086,.311)*reach*sign*(1-.641*along)
            dy = -twig.uniform(.624,1.349)*fall*(1-.481*along)
            end = add(lerp(p,q,.82),add(mul(axis,dx),add(mul(side,dz),(0,dy,0))))
            fringe(yard,p,q,end)
            if (near or not yard.draft) and k%2 == 0 and v < .912:
                # Split the blade into a longer weeping tip.
                r = lerp(q,end,.475)
                tail = add(end,add(mul(axis,-.442*dx),add(mul(side,dz*.137),(0,.528*dy,0))))
                fringe(yard,r,end,tail)
        if near or not yard.draft:
            point = lerp(low,tip,.344)
            for edge in (left,right):
                tail = add(lerp(point,edge,.43),mul(axis,-.144*reach))
                fringe(yard,low,point,add(tail,(0,-1.121*fall,0)))


def fir(yard, p, h, seed, far):
    """Flag trees. Short, shed limbs into the wind, long pendant sprays in
    the lee. A single tapered leader joins the irregular whorls to the rock.
    """
    rng = Random(seed)
    wind = rng.uniform(-.24,.71)
    bend = rng.uniform(.043,.221)
    shift = (h*bend*cos(wind),0,h*bend*sin(wind))
    spread = rng.uniform(.141,.226)
    skirt = rng.uniform(.146,.331)
    dead = rng.random() < .08
    if dead:
        skirt += .13

    def stem(t):
        return add(p,add(mul(shift,t*(1.73-.73*t)),(0,t*h,0)))

    trunk = []
    for t,r in ((-.09,.019),(.42,.014),(.77,.009),(.976,.003)):
        # Carry the first straight segment exactly through the point on
        # the ledge. Even on a steep face the foot is set into solid rock.
        e = stem(t) if t>=0 else lerp(p,stem(.42),t/.42)
        trunk.append([add(e,(r*h*cos(a),0,-r*h*sin(a))) for a in (0,tau/3,2*tau/3)])
    girth(yard,FIR,trunk,'fir')

    # The leading shoot and subordinate shoots directly under it make a
    # tight crown. Older limbs below them open out into hanging scallops.
    neck = stem(.646 if not dead else .57)
    peak = stem(.977 if not dead else .701)
    radius = h*spread*.264
    cap = [add(neck,(radius*cos(a),-h*rng.uniform(0,.175),-radius*sin(a)))
           for a in (0,1.31,2.4,3.98,5.08)]
    tuft(yard,stem(skirt-.02),peak,cap)
    # The east pass and the upper cloister are close enough for the fine
    # lateral shoots to be visible against the snow and the sky.
    close = (60<p[0]<77 and -66<p[2]<12) or (0<p[0]<83 and -86<p[2]<-66)
    far = far or p[0]<-24 or p[2]<-83 or p[2]>53
    if close:
        near = (60<p[0]<71 and -52<p[2]<-7) or (10<p[0]<40 and -77<p[2]<-66)
        pennant(yard,stem,h,spread,skirt,wind,seed,dead,near)
        return
    count = (15 if yard.draft else 20) + int(h*.93)
    if far:
        count = int(count*.706)
    if dead:
        count = int(count*.64)
    phase = rng.random()*tau
    for j in range(count):
        v = 1-(1-(j+rng.random())/count)**1.083
        t = skirt + v*((.721 if dead else .984)-skirt)
        a = phase + 2.4*j + rng.uniform(-.47,.47)
        reach = h*spread*(1-v*.981)**.64*rng.uniform(.68,1.36)
        reach *= 1 + .35*cos(a-wind)
        if dead:
            reach *= .69
        axis = (cos(a),0,sin(a))
        side = (sin(a),0,-cos(a))
        branch = stem(t)
        drape = rng.uniform(.31,.67)*reach

        def spray(x,y,z):
            return add(add(branch,mul(axis,x*reach)),add(mul(side,z*reach),(0,y*drape,0)))

        lead = stem(t+min(.139,.87*drape/h))
        tip = spray(1,rng.uniform(-.46,.21),rng.uniform(-.194,.194))
        width = rng.uniform(.19,.39)
        left = spray(.39,rng.uniform(-.27,.14),width)
        right = spray(.41,rng.uniform(-.33,.16),-width)
        ridge = spray(.381,.37,.09)
        low = spray(rng.uniform(.18,.45),rng.uniform(-1.06,-.57),.02)
        if far:
            tuft(yard,lead,tip,(left,right,low))
            ridge = lead
        else:
            tuft(yard,lead,tip,(left,ridge,right,low))

        # Trains of short lateral twigs hang from each branch. The shapes
        # share a root along its upper surface, with narrow, torn edges.
        tips = 2 if not far else 1
        for i in range(tips):
            sign = 1 if (i+j)%2 else -1
            edge = left if sign>0 else right
            along = rng.uniform(.02,.43) if i<2 else rng.uniform(.36,.71)
            a = lerp(edge,tip,along)
            b = lerp(ridge,tip,along+rng.uniform(.16,.29))
            c = add(lerp(a,b,.38), add(
                mul(side,sign*rng.uniform(.12,.39)*reach),
                add(mul(axis,reach*rng.uniform(.04,.34)),(0,-rng.uniform(.62,1.57)*drape,0))))
            fringe(yard,a,b,c)


class Mason:
    """Work in the axes of a building set obliquely to the ridge."""

    def __init__(self,yard,at,angle=0):
        self.yard = yard
        self.at = at
        self.x = (cos(angle),0,sin(angle))
        self.z = (-sin(angle),0,cos(angle))

    def place(self,x,y,z):
        return add(add(self.at,mul(self.x,x)),add((0,y,0),mul(self.z,z)))

    def loft(self,mat,x,z,levels,lean=0):
        rings = []
        for y,w,d in levels:
            rings.append([self.place(x+i*w*.5+lean*y,y,z+j*d*.5)
                          for i,j in ((-1,1),(1,1),(1,-1),(-1,-1))])
        girth(self.yard,mat,rings,'chapel')
        face(self.yard,mat,rings[-1],'chapel')
        face(self.yard,mat,rings[0][::-1],'chapel')

    def block(self,mat,x,z,lo,hi,w,d,lean=0):
        self.loft(mat,x,z,((lo,w,d),(hi,w,d)),lean)

    def steeple(self,mat,x,z,levels):
        rings = []
        for y,r in levels:
            rings.append([self.place(x+cos(a*tau/8)*r,y,z-sin(a*tau/8)*r)
                          for a in range(8)])
        girth(self.yard,mat,rings,'spire')
        face(self.yard,mat,rings[0][::-1],'spire')
        face(self.yard,mat,rings[-1],'spire')

    def light(self,x,y,z,w,h,side=0,candle=False):
        def pane(offset,width,height,material):
            points = []
            for u,v in ((-1,0),(1,0),(1,.68),(.73,.852),(0,1),(-.73,.852),(-1,.68)):
                dx,dz = (offset*side,-.5*u*width*side) if side else (.5*u*width,offset)
                points.append(self.place(x+dx,y+v*height,z+dz))
            face(self.yard,material,points,'lancet')

        pane(.022,w,h,SLATE)
        if candle:
            pane(.052,w*.63,h*.834,TALLOW)

    def eye(self):
        # A smaller relative of the wheel behind the altar. One pane is
        # dark, in the same part of the wheel as the missing bronze fruit.
        for r,z,m in ((1.046,4.431,ASH),(.928,4.455,SLATE),(.218,4.493,TALLOW)):
            ring = [self.place(r*cos(tau*i/18),5.438+r*sin(tau*i/18),z) for i in range(18)]
            face(self.yard,m,ring,'rose')
        for i in range(1,9):
            sine,cosine = sin(i*tau/9),cos(i*tau/9)
            petal = [self.place(sine*v+cosine*u,5.438+cosine*v-sine*u,4.489)
                     for u,v in ((0,.248),(.159,.523),(.147,.711),
                                 (0,.863),(-.147,.711),(-.159,.523))]
            face(self.yard,TALLOW,petal,'rose')


def chapel(yard):
    """A narrow mortuary church on a stone terrace. Its bell is framed
    in the right-hand lancet when approaching the wheel in the oratory."""
    yard.begin((44,6,-78))
    a = Mason(yard,(45.208,6.45,-77.91),.257)
    b = Mason(yard,(44.1,6.46,-77.94))
    b.block(WALL,0,0,-1.69,-.058,17.13,11.12)
    b.block(ASH,0,0,-.17,.007,17.39,11.41)
    for sign in (-1,1):
        b.block(WALL,8.48*sign,0,-.26,.841,.48,11.23)
        b.block(ASH,8.48*sign,0,.812,.944,.59,11.34)
    b.block(WALL,0,-5.43,-.56,.86,17.18,.494)

    # Project the gable through the edge of the roof. A narrow, lit eye
    # looks down the old approach, now cut short by the landslide.
    a.block(WALL,0,0,-.21,4.32,5.75,8.05)
    a.block(ASH,0,0,.008,.481,5.98,8.19)
    a.loft(WALL,0,0,[(4.042,5.91,8.812),(4.56,5.483,8.796),(7.635,.09,8.671)])
    a.block(ASH,0,0,3.892,4.173,6.037,8.873)
    a.loft(SLATE,0,0,[(4.14,6.51,8.73),(4.36,6.51,8.73),
                       (4.72,5.44,8.66),(7.88,.184,8.53)])
    a.block(ASH,0,0,7.83,7.939,.22,8.63)
    for sign in (-1,1):
        for z in (-3.81,-1.26,1.26,3.8):
            a.loft(ASH,sign*2.88,z,[(.19,1.21,.56),(1.6,.894,.49),(3.72,.44,.416)])
        for i,z in enumerate((-2.54,0,2.54)):
            a.light(2.88*sign,1.06,z,.863,2.61,sign,i==1 or (i==2 and sign<0))
        a.light(sign*1.72,1.53,4.03,.582,2.17,candle=sign<0)
        a.loft(ASH,sign*2.53,4,[(.11,.47,1.15),(3.96,.372,.61),(4.59,.094,.1)])
    a.light(0,.29,4.03,1.81,3.37)
    a.eye()
    for sign in (-1,1):
        # Raking stone verge, with two narrow pinnacles left at the spring.
        a.loft(ASH,sign*6.183,4.388,[(4.213,.257,.244),(7.816,.153,.149)],-.785*sign)
        a.steeple(WALL,sign*2.886,4.011,[(4.211,.233),(4.754,.186),(5.317,.031)])
        a.block(ASH,sign*1.028,4.103,.014,2.526,.16,.34)
        a.loft(ASH,sign*2.979,4.104,[(2.476,.18,.33),(3.721,.13,.162)],-.791*sign)
    a.steeple(WALL,0,4.107,[(7.63,.196),(8.061,.193),(8.284,.092),(8.762,.026)])
    a.block(WALL,-3.836,-1.21,.052,2.482,2.32,4.31)
    a.loft(SLATE,-3.836,-1.21,[(2.24,2.95,4.93),(2.38,2.95,4.93),(4.08,.16,4.48)])
    a.block(ASH,-3.836,-1.21,3.989,4.132,.22,4.66)
    a.light(-3.872,.814,.947,.76,1.263,candle=True)

    # The shoulders of the belfry are hollow. A lip hangs below the bell
    # mouth and a small pear carved in pale stone serves as a finial.
    x,z = 2.691,1.56
    a.loft(WALL,x,z,[(-.29,3.411,3.41),(4.85,3.06,3.05),(7.16,2.791,2.782)])
    a.block(ASH,x,z,6.988,7.311,3.17,3.19)
    a.light(x,3.681,z+1.566,.69,2.321,candle=True)
    a.light(x+1.567,3.712,z,.69,2.294,1)
    for i in (-1,1):
        for j in (-1,1):
            a.loft(ASH,x+i*1.104,z+j*1.097,[(7.21,.78,.782),(7.732,.484,.485),
                                            (8.789,.416,.419),(9.63,1.454,1.452)])
            a.steeple(SLATE,x+i*1.34,z+j*1.342,[(9.93,.285),(11.68,.041)])
    a.steeple(SLATE,x,z,[(7.75,.655),(7.842,.676),(7.966,.482),(8.631,.315),
                          (8.834,.114),(9.778,.098)])
    a.steeple(SLATE,x,z,[(7.378,.067),(7.524,.134),(7.716,.095),(7.819,.061)])
    a.block(SLATE,x,z,9.365,9.644,3.588,3.589)
    a.block(ASH,x,z,9.522,9.94,3.481,3.48)
    a.steeple(SLATE,x,z,[(9.812,2.518),(10.07,2.538),(10.862,1.467),
                          (14.792,.074)])
    for i in range(8):
        angle = tau*i/8
        edge = []
        for y,r,w in ((10.033,2.56,.087),(10.864,1.489,.083),(14.782,.093,.041)):
            edge.append([a.place(x+cos(angle)*r-sin(angle)*u,y,z+sin(angle)*r+cos(angle)*u)
                         for u in (-w,w)])
        for lower,upper in zip(edge,edge[1:]):
            face(yard,WALL,(lower[1],lower[0],upper[0],upper[1]),'ridge')
    a.steeple(ASH,x,z,[(14.71,.079),(14.99,.233),(15.318,.116),(15.693,.024)])

    # Charnel wall. A section has fallen down the face, leaving a gap
    # between two crow-stepped posts on the forward edge of the burial yard.
    for sign in (-1,1):
        b.block(WALL,sign*5.22,5.39,-1.131,.912,6.416,.721)
        b.block(ASH,sign*5.22,5.39,.902,1.017,6.71,.827)
        b.loft(WALL,sign*2.013,5.44,[(-1.677,.954,1.135),(1.328,.724,.884),
                                    (2.426,.102,.136)])
        for x in (4.166,6.281,8.331):
            b.loft(WALL,sign*x,5.57,[(-3.76,1.119,1.761),(.41,.693,.981),
                                     (1.239,.41,.682)])

    for j in range(7):
        z = 5.13+j*.43
        w = max(1.09,3.291-j*j*.053)
        b.block(WALL,-.097*j,z,-3.76,-j*.204,w,.496)
        b.block(ASH,-.097*j,z,-j*.204-.061,-j*.204+.023,w+.04,.486)

    rng = Random(8652)
    for row in range(2):
        for j in range(5):
            x = 6.12 + row*1.354 + rng.uniform(-.14,.14)
            z = -4.17 + j*1.82 + rng.uniform(-.27,.27)
            tilt = rng.uniform(-.23,.27)
            h = rng.uniform(1.11,2.031)
            b.block(WALL,x,z,-.022,.32,1.037,1.36)
            if (j+row)%3:
                b.block(ASH,x,z,.26,h,.194,.23,tilt)
                b.block(ASH,x,z-.007,.68*h,.68*h+.178,.792,.29,tilt)
            else:
                b.loft(ASH,x,z,[(.23,.742,.257),(.83*h,.679,.225),(h,.18,.198)],tilt)
