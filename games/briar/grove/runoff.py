"""Moss rooted in the channels at the feet of the west arcade.

Distances along a channel are measured on the dressed stone. A damp centre
breaks into ochre fans where the channel runs into a ledge.
"""

from math import cos, floor, sin, tau
from random import Random

from authoring.architecture.space import Y, add, cross, mul, seed_for, sub, unit

from .bank import BEARD
from .carve import Surface, lerp, stem
from .massif import noise


MOSS = Surface('lichen', .182, (.981,.912,.543))
THREAD = Surface('straw', .174, (1,.867,.381))


def rind(yard, seed, stone, centre, width, reach, nap, spores):
    """A cushion wrapping the moulding. Stone maps two coordinates and the
    thickness of the moss to a point on the curved masonry."""
    rng = Random(seed)
    u,h = centre
    salt = rng.randrange(65536)
    phase = rng.random()
    vein = rng.uniform(-.56,.54)
    m = (5 if yard.draft else 7)+min(18,int(reach*32))
    n = 4 if yard.draft else 6
    rows, coords = [], []
    for i in range(m+1):
        y = 2*i/m-1
        drift = .391*noise(0,y*3.1,salt)+.212*noise(0,y*7,salt+8)+vein*y
        row, tex = [], []
        for j in range(n+1):
            x = 1-2*j/n
            tuft = noise(x*2.7,y*4.77,salt+18)
            fibre = noise(x*5.7,y*9.44,salt+81)
            a = u+width*(drift+(1-.376*y*y)*x+.12*tuft)
            b = h+reach*(y+.038*fibre+.08*noise(x*2,y,salt+14))
            thick = nap*(.64+.912*tuft+.582*fibre-.811*x*x-y**4)
            if i in (0,m) or j in (0,n):
                thick = -.013
            row.append(stone(a,b,thick))
            tex.append((phase+a/MOSS.span,phase-b/MOSS.span))
        rows.append(row)
        coords.append(tex)
    yard.patch(MOSS,rows,coords,'water moss')

    for i in range(spores):
        side = -1 if i%2 else 1
        x = rng.uniform(-.71,.739)
        a = u+width*(rng.uniform(-.61,.62)+vein*x)
        b = h+reach*x
        foot = stone(a,b,-.018)
        head = stone(a,b,nap*.631)
        out = unit(sub(head,foot))
        along = cross(out,Y)
        length = rng.uniform(.017,.068)
        if i%5==1:
            length *= 1.682
        rise = -.89 if i%7 in (3,4) else .813
        def point(d, height, spread):
            p = add(head,mul(out,d*length))
            return add(add(p,mul(along,spread*length)), (0,rise*height*length,0))
        def frill(p, q, tip, w, mat):
            right = mul(along,w)
            r = mul(add(along,mul(out,.573)),w*.683)
            s = mul(along,w*.176)
            shape = ((sub(p,right),add(p,right)),(sub(q,r),add(q,r)),(sub(tip,s),add(tip,s)))
            yard.patch(mat,shape,(((0,.414),(.09,.414)),((0,.24),(.08,.24)),((0,.13),(.057,.13))),
                       'tuft',both=True)
        slip = side*rng.uniform(.135,.672)
        branch = point(.181,.47,.28*slip)
        end = point(.22,.91,slip)
        frill(foot,branch,end,.0058,BEARD if i%2 else THREAD)
        if i%4==0:
            # Sporophyte curved towards the light with a drooping capsule.
            neck = point(.374,1.117,.381*slip)
            bud = point(.421,1.208,.687*slip)
            ear = point(.45,1.192,slip)
            stem(yard,[(*foot,.0028),(*branch,.0019),(*neck,.0013),(*bud,.0037),(*ear,.0018)],
                 3,THREAD,'spore case',cap=True)
        if i%2 or not yard.draft:
            fork = lerp(foot,branch,.514)
            frill(fork,point(.242,.431,-slip*.233),point(.379,.658,-slip*.874),
                  .0046,THREAD if i%4==1 else BEARD)


def shaft(u, y, depth):
    """Fluted drum profile including the narrow mouldings above the foot."""
    from castle import stonefruit
    moulding = stonefruit.COLLAR + stonefruit.NECK
    band = moulding[0][1] <= y <= moulding[-1][1]
    section = moulding if band else stonefruit.DRUM
    for (r,lo),(s,hi) in zip(section,section[1:]):
        if y<=hi:
            radius = r+(s-r)*(y-lo)/(hi-lo)
            break
    angle = u/.289
    def spoke(i):
        a = i*tau/stonefruit.SHAFT_SIDES
        d = radius*(1-stonefruit.GROOVE*(.5+.5*cos(stonefruit.FLUTES*a)))+depth
        return d*cos(a),y,d*sin(a)
    if band:
        r = radius+depth
        return r*cos(angle),y,r*sin(angle)
    a = angle*stonefruit.SHAFT_SIDES/tau
    j = floor(a)
    return lerp(spoke(j),spoke(j+1),a-j)


def square(u, y, depth):
    return .26+depth,y,u


def face(u, y, depth):
    return -u,y,.566+depth


def shoulder(u, y, depth):
    a = u/.196
    j = floor(a*24/tau)
    def spoke(i):
        theta = i*tau/24
        r = (.196 if y<1.239 else .181)*(1-.091*(.5+.5*cos(6*theta)))+depth
        return -.095+r*cos(theta),y,.314+r*sin(theta)
    return lerp(spoke(j),spoke(j+1),a*24/tau-j)


def heel(yard, seed):
    """The rain follows one flute from the middle drum, thickens at the
    upper lip and spills onto the paired square feet."""
    rng = Random(seed)
    channel = rng.choice((.143,.223,.238,.289))+rng.uniform(-.036,.022)
    def bed(stone, c, w, h, depth, spores):
        rind(yard,seed_for(seed,str(c)),stone,c,w,h,depth,spores)
    bed(shaft,(channel,1.319),.043,rng.uniform(.528,.792),.019,15)
    bed(shaft,(channel+.049,.961),.036,.196,.012,5)
    bed(shaft,(channel,.632),.128,.155,.021,9)
    bed(shaft,(channel-.087,.316),.111,.347,.013,6)
    bed(shaft,(-.107,.194),.148,.201,.024,8)
    bed(shaft,(.158,.122),.128,.168,.021,11)
    for side in (-1,1):
        z = side*rng.uniform(.339,.42)
        bed(square,(z,.423),.083,.116,.019,6)
        bed(square,(z-.061*side,.143),.142,.172,.025,9)
        bed(square,(z-.018,.281),.047,.201,.014,5)
    x = rng.uniform(-.119,.061)
    bed(face,(x,.209),.092,.271,.022,10)
    bed(face,(x-.059,.076),.125,.114,.019,6)
    bed(face,(x-.051,.414),.057,.069,.014,5)
    a = rng.uniform(.163,.22)
    bed(shoulder,(a,1.311),.043,rng.uniform(.637,.944),.021,18)
    bed(shoulder,(a+.051,.906),.036,.28,.014,8)
    bed(shoulder,(a-.037,1.679),.034,.596,.013,10)
