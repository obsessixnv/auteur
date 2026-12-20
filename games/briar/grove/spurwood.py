"""Short fruit wood on the old espalier and pruning wounds at the elbows."""

from math import cos, sin, tau
from random import Random

from authoring.architecture.space import Y, add, cross, mul, seed_for, sub, unit
from .bearing import annual, leaf
from .canopy import SCARLET
from .carve import lerp, orthogonal, radial, stem
from .spurs import CARMINE, CLARET
from .winter import DARK, LIGHT, PITH, RUSSET


def pollard(yard, p, radius, axis, rng):
    """Raised callus around a short, obliquely cut spur. The dark core is
    recessed into the wood. Wind and rain have opened one side of the lip."""
    normal = unit(axis)
    a = orthogonal(normal, Y)
    b = cross(normal, a)
    n = 8 if yard.draft else 12
    phase = rng.random()*tau
    old, uv = None, None
    angle_scale = .974+.291*cos(phase)
    for level, width, material in (
            (.45,.33,None), (1.09,.57,RUSSET), (1.392,.426,RUSSET),
            (1.565,.477,LIGHT), (1.604,.349,LIGHT), (1.506,.269,PITH),
            (1.47,.226,DARK), (1.488,.034,RUSSET)):
        row, tex = [], []
        for i in range(n):
            t = i*tau/n
            angle = t + phase
            v = radial(a, mul(b,angle_scale), t)
            crack = max(0,cos(angle))**18
            lift = level + width*(.36*sin(t+.43) - .22*crack)
            shape = width*(1+.082*cos(4*angle)+.121*cos(3*t+.32)-.23*crack)
            row.append(add(p, mul(add(mul(v,shape),mul(normal,lift)), radius)))
            tex.append((.421+.061*cos(t)*shape,.795+.074*sin(t)*shape+.052*level))
        if old is not None:
            yard.patch(material, [old,row], [uv+[uv[0]],tex+[tex[0]]],
                       'pollard scar', wrap=True)
        old, uv = row, tex
    c = yard.point(add(p,mul(normal,1.488*radius)))
    front = yard.frame.turn(normal)
    for i in range(n):
        j = (i+1)%n
        yard.face(RUSSET,(c,yard.point(row[i]),yard.point(row[j])),(front,)*3,
                  ((.421,.872),tex[i],tex[j]),'pollard scar')


def autumn(yard, rng, shoot, amount):
    """Petiole tips turn alternately down and out, exposing the backs of a
    few leaves. Very little foliage remains on last year's bearing wood."""
    turn = rng.random()*tau
    for j in range(amount):
        f = (.29+.637*(j+.514)/amount)*(len(shoot)-1)
        i = int(f)
        a,b = shoot[i:i+2]
        p = lerp(a,b,f-i)
        axis = unit(sub(b,a))
        side = orthogonal(axis)
        normal = cross(axis,side)
        turn += rng.uniform(2.18,2.77)
        direction = radial(side,normal,turn)
        d = unit(add(add(direction,mul(axis,rng.uniform(.31,1.161))),mul(Y,rng.uniform(-1.3,.12))))
        width = radial(side,normal,turn+rng.uniform(.88,2.132))
        size = rng.uniform(.066,.133)*(1-.18*j/amount)
        heel = add(p,mul(d,.279*size))
        q = add(heel,(0,-.013*size,0))
        stem(yard,[(*p,.00184),(*lerp(p,heel,.59),.0014),(*q,.0011)],4,DARK,'petiole',cap=True)
        span = rng.uniform(.218,.324)
        droop = rng.uniform(-.374,.317)
        shade = rng.choice((CLARET,SCARLET,CARMINE,SCARLET))
        twist = rng.uniform(-.976,.896)
        blade = Random(seed_for(p,'margin'))
        leaf(yard,q,d,width,size,shade,blade,(twist,turn,droop,span))


def tip(yard, rng, foot, reach, size, colour, *, fruit=0, trailing=False):
    """Uneven buds and a dry point on a single short lateral."""
    a = orthogonal(unit(reach))
    k = rng.uniform(-.051,.051)
    points = [(*foot[:3],size)]
    bends = ((.26,.59,.79),(.49,.81,.68),(.68,.53,.78),(.856,.392,.43),(1,0,.142))
    if trailing:
        bends = ((.11,.039,1.079),(.208,.391,.861),(.369,.549,.783),
                 (.526,.729,.897),(.68,.53,.713),(.856,.392,.43),(1,0,.142))
    for t,w,r in bends:
        v = add(mul(reach,t),mul(a,k*w))
        lift = .022*sin(t*7)
        if trailing:
            lift = -.042*sin(t*8.15)*(1-t)
        q = add(foot,add(v,(0,lift,0)))
        points.append((*q,size*r))
    stem(yard,points,4 if yard.draft else 5,colour,'fruit spur',phase=rng.random(),
         step=.071 if yard.draft else .047,flutes=.931)
    base = points[4 if trailing else 2]
    h = rng.uniform(.229,.504)
    branch = add(mul(reach,h),mul(a,rng.choice((-.072,.064))))
    curl = cross(a,unit(reach))
    t = add(add(base,mul(branch,.671)),mul(curl,.011))
    end = add(base,add(branch,(0,.021,0)))
    elbow = add(lerp(base,t,.559),mul(a,.009))
    stem(yard,[(*base[:3],size*.52),(*elbow,size*.511),(*t,size*.331),
               (*lerp(t,end,.698),.0023),(*end,.0011)],4,DARK,'bud')
    if fruit:
        autumn(yard,rng,points[1:],fruit)


# The upper and lower courses carry old fruiting wood at different depths.
# Each entry starts on a tier, then traces the elbows away from its union.
SPURS = {
    3: [
        (4,2,[(.063,.045,-.081),(.122,.17,-.146),(.109,.241,-.214),(.148,.324,-.319)]),
    ],
    4: [
        (1,1,[(-.034,.108,.072),(-.012,.194,.091),(-.036,.218,.173),
              (-.066,.324,.214),(-.024,.396,.292)]),
        (3,3,[(-.084,-.041,.035),(-.153,-.034,.125),(-.189,-.106,.201),
              (-.185,-.211,.244),(-.233,-.286,.321),(-.284,-.278,.474)]),
        (5,0,[(.094,.019,.066),(.212,.108,.12),(.297,.091,.198),(.331,.167,.278)]),
    ],
    6: [
        (5,0,[(.067,.068,-.057),(.059,.19,-.108),(.124,.264,-.206),(.112,.332,-.349)]),
    ],
    7: [
        (3,2,[(-.069,-.011,.092),(-.171,-.08,.129),(-.195,-.139,.238),
              (-.238,-.154,.342),(-.216,-.211,.433),(-.248,-.325,.541)]),
        (5,0,[(.013,.031,.083),(-.019,.117,.127),(-.084,.15,.231),
              (-.098,.23,.234),(-.029,.358,.301)]),
        (7,2,[(-.096,-.058,.09),(-.19,-.068,.13),(-.276,-.161,.179),
              (-.294,-.26,.169),(-.363,-.352,.281)]),
    ],
    11: [
        (4,0,[(-.063,.037,-.09),(-.069,.125,-.17),(-.125,.177,-.198),
              (-.142,.268,-.31),(-.209,.361,-.341)]),
    ],
    12: [
        (2,1,[(-.054,.108,.06),(-.107,.181,.143),(-.153,.199,.261),(-.151,.278,.303)]),
    ],
}


def spurs(yard,seed,tier,rack):
    rng = Random(seed_for(seed,f'bearing arm {tier}'))
    direction = 1 if rack[-1][2]>0 else -1
    if tier == 11:
        crown(yard,seed,rack[7])
    for k,fruit,bends in SPURS[tier]:
        p = rack[k]
        start = min(.023,p[3]*.683)
        path = [(*p[:3],start)]
        for i,offset in enumerate(bends,1):
            size = start*(1-.79*i/len(bends))*rng.uniform(.886,1.227)
            path.append((*add(p,offset),size))
        spur = annual(path,seed,f'spur {tier} {k}',strength=.684)
        stem(yard,spur,5 if yard.draft else 7,RUSSET,'old fruit wood',
             step=.071 if yard.draft else .052,phase=rng.random(),flutes=1.16,twist=.381,cap=True)
        for j in range(1,len(path)):
            sign = 1 if j%2==0 else -1
            if j == len(bends):
                reach = (.027,rng.uniform(.081,.158),direction*rng.uniform(.094,.189))
                count = fruit
            else:
                reach = (rng.uniform(.029,.121),rng.uniform(.021,.164),sign*rng.uniform(.027,.162))
                count = rng.choice((0,0,0,1,2))
            tip(yard,rng,path[j],reach,min(.009,path[j][3]*.781),
                DARK if j%3 else RUSSET,fruit=count,
                trailing=j==len(bends) and bends[-1][1]<0)
        pollard(yard,path[1][:3],path[1][3],(-.78,.53,.27*direction),rng)
    for index in ((2,4,7) if tier in (6,12) else (2,7)):
        p = rack[index]
        axis = (rng.uniform(-1,-.38),rng.uniform(.06,1),direction*rng.uniform(-.68,.64))
        pollard(yard,p[:3],p[3],axis,rng)


def crown(yard,seed,heel):
    """The last northern lateral has sprung above its wire and forks into
    two short sprays where the steps turn up beneath it."""
    rng = Random(seed_for(seed,'untied crown'))
    path = [(*heel[:3],.014),(-.132,1.738,-2.132,.019),
            (-.163,1.819,-2.199,.015),(-.206,1.831,-2.373,.017),
            (-.276,1.774,-2.521,.014),(-.282,1.721,-2.669,.012),
            (-.311,1.751,-2.781,.011),(-.286,1.829,-2.864,.01),
            (-.338,1.84,-2.982,.007),(-.344,1.921,-3.083,.004)]
    stem(yard,path,6,RUSSET,'loose lateral',step=.083,flutes=1.22,cap=True)
    for j,axis,n in ((2,(-.033,.19,.05),1),(3,(.123,.067,-.031),0),
                     (4,(-.057,-.117,-.169),3),(6,(-.163,.031,-.112),1),
                     (7,(.036,.207,.084),0),(9,(-.042,.131,-.167),3)):
        tip(yard,rng,path[j],axis,min(.009,path[j][3]*.71),DARK,fruit=n)
    fork = [(*path[3][:3],.013),(-.213,1.948,-2.409,.014),
            (-.173,2.009,-2.502,.01),(-.142,2.149,-2.611,.008),
            (-.051,2.207,-2.756,.006),(-.06,2.291,-2.847,.003)]
    stem(yard,fork,5,RUSSET,'loose lateral',step=.083,flutes=1.04,cap=True)
    tip(yard,rng,fork[2],(-.024,.119,-.202),.008,DARK,fruit=2)
    tip(yard,rng,fork[4],(.051,.114,.036),.004,DARK,fruit=1)
    autumn(yard,rng,fork[-3:],4)


def hinge(yard,seed,leader):
    rng = Random(seed_for(seed,'heel'))
    for j,axis in ((3,(-.84,.12,.91)),(5,(-.65,.8,.67)),(7,(-1,.53,.12)),(9,(.86,.37,.09))):
        p = leader[j]
        pollard(yard,p[:3],p[3],axis,rng)
    mark = [(*leader[3][:3],.038),(-.025,.365,-.477,.043),
            (-.054,.459,-.393,.031),(-.106,.463,-.303,.017),
            (-.098,.507,-.246,.009),(-.066,.502,-.114,.004)]
    stem(yard,mark,7,RUSSET,'graft shoulder',step=.059,flutes=1.32,cap=True)
    tip(yard,rng,mark[2],(-.041,.141,.029),.011,LIGHT)
    tip(yard,rng,mark[-1],(-.064,-.096,.128),.003,DARK,fruit=2)
