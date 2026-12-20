"""Frostbitten fruit and last autumn growth on the low espalier."""

from math import cos, pi, sin, tau
from random import Random

from authoring.architecture.space import X, Y, Z, add, cross, length, mul, seed_for, sub, unit
from .canopy import SCARLET
from .carve import LAC, cubic, lerp, orthogonal, radial, stem
from .fallen import DUFF
from .spurs import CARMINE, CLARET
from .winter import DARK, LIGHT, RUSSET


RED = (CLARET, DUFF, CARMINE, CARMINE, SCARLET, CLARET, SCARLET, SCARLET)


def annual(path,seed,index,strength=1):
    """The grain veers towards a bud, then a late frost turns it back."""
    rng = Random(seed_for(seed,f'cambium {index}'))
    phase = rng.random()*tau
    cane = []
    for i,(p,q) in enumerate(zip(path,path[1:])):
        cane.append(p)
        if i==0:
            continue
        axis = unit(sub(q,p))
        side = orthogonal(axis)
        along = cross(axis,side)
        phase += rng.uniform(2.16,2.77)
        run = strength*min(.029,length(sub(q,p))*.118)*rng.uniform(.376,1.032)
        next_tip = path[min(i+2,len(path)-1)]
        for t,turn,bend,height in ((.271,-.42,.78,.901),(.481,.04,1,1.119),(.647,.68,.827,.947)):
            c = cubic(path[i-1],p,q,next_tip,t)
            wave = radial(side,along,phase+turn)
            tip = add(c,mul(wave,bend*run))
            cane.append((*tip,c[3]*height))
    return cane+[path[-1]]


def leaf(yard,p,axis,broad,size,shade,rng,shape=None):
    """The midrib bows under the load of frost. The two sides of the
    blade have dried and buckled separately, especially at the margins."""
    side = orthogonal(axis,broad)
    normal = cross(side,axis)
    if shape is None:
        turn = rng.uniform(-1.33,1.13)
        phase = rng.random()*tau
        droop = rng.uniform(-.448,.23)
        span = rng.uniform(.228,.337)
    else:
        turn,phase,droop,span = shape
    arc = rng.uniform(-.171,.157)
    profile = ((0,.036),(.196,.726),(.427,1),(.689,.812),(.853,.398),(1,.013)) if yard.draft else (
        (0,.021),(.087,.503),(.193,.763),(.397,1),(.514,.946),(.692,.743),
        (.816,.491),(.932,.176),(1,.009))
    if p[2]<-2.316 and p[1]>1.37 and not yard.draft:
        # A few windbeaten leaves hang just above the stair landing.
        profile = ((0,.018),(.041,.301),(.088,.506),(.173,.732),(.256,.866),
                   (.343,.976),(.445,.991),(.583,.886),(.687,.741),(.773,.569),
                   (.844,.393),(.921,.162),(.965,.079),(1,.008))
    ribs = (-1,0,1) if yard.draft else (-1,-.56,0,.517,1)
    rows, coords = [], []
    for t,width in profile:
        bend = turn*t+.223*sin(t*6.817)
        spoke = radial(side,normal,bend)
        ridge = radial(normal,side,-bend)
        sweep = sin(t*pi)
        tip = add(p,mul(axis,size*t))
        tip = add(tip,mul(side,arc*size*sweep*t))
        tip = add(tip,mul(normal,size*(.102*sweep+droop*t*t)))
        tip = add(tip,mul(Y,-.167*size*t*t))
        row, uv = [], []
        for u in ribs:
            w = phase+13.613*t+1.332*u
            margin = .106*sin(w)+.063*sin(t*28.97+phase*.38)
            across = width*span*u*(1+margin*abs(u))
            roll = .091*cos(w)+.035*sin(1.72*w)
            lip = roll*u*u+.053*abs(u) - .051*abs(sin(pi*u))
            offset = add(mul(spoke,across),mul(ridge,lip*width))
            row.append(add(tip,mul(offset,size)))
            uv.append((.5+.494*u*width,t))
        rows.append(row)
        coords.append(uv)
    yard.patch(shade,rows,coords,'curled leaf',both=True)


def spray(yard,rng,twig,size,count):
    phase = rng.uniform(0,tau)
    for i in range(count):
        u = (len(twig)-1)*(.139+.84*(i+rng.uniform(.31,.91))/count)
        j = int(u)
        a,b = twig[j:j+2]
        p = lerp(a,b,u-j)
        tip = unit(sub(b,a))
        side = orthogonal(tip)
        across = cross(tip,side)
        phase += rng.uniform(2.231,2.631)
        ray = radial(side,across,phase)
        direction = unit(add(add(ray,mul(tip,rng.uniform(.24,1.164))),
                             (-.061,rng.uniform(-.84,.216),.181)))
        width = radial(side,across,phase+rng.uniform(.983,2.19))
        reach = size*rng.uniform(.661,1.128)
        start = add(p,mul(direction,reach*.176))
        seat = add(add(p,mul(direction,reach*.301)),(0,-.079*reach,0))
        stem(yard,[(*p,.0018),(*start,.0015),(*seat,.0012)],4,DARK,'petiole',cap=True)
        leaf(yard,seat,direction,width,reach,rng.choice(RED),rng)


def shoot(yard,rng,p,extent,direction,radius,*,terminal=False):
    """Dry buds swell at the elbows before the sides split apart."""
    axis = unit(direction)
    a = orthogonal(axis)
    b = cross(axis,a)
    angle = rng.uniform(0,tau)
    scale = extent*rng.uniform(.073,.158)
    bend = radial(a,b,angle)
    drift = radial(a,b,angle+2.013)
    path = [(*p[:3],radius*.57)]
    for t,w,s,r in ((.192,.57,.181,1.023),(.341,.834,.541,.852),(.473,.602,.911,.864),
                    (.672,.067,.381,.564),(.843,-.461,.526,.47),(1,-.773,.135,.141)):
        knot = add(p,mul(axis,extent*t))
        delta = add(mul(bend,w*scale),mul(drift,s*scale))
        path.append((*add(knot,delta),max(.00117,radius*r)))
    stem(yard,path,4 if yard.draft else 6,DARK,'pruned spur',phase=rng.random(),
         twist=3.12,flutes=1.006,cap=True)
    if terminal or rng.random()<.552:
        spray(yard,rng,path[2:],.117,rng.choice((2,2,3,4) if terminal else (1,1,2,3)))
    foot = path[3][:3]
    side = radial(a,b,angle+rng.uniform(1.03,1.633))
    arm = mul(unit(add(side,mul(axis,.387))),extent*rng.uniform(.32,.626))
    fork = [(*foot,radius*.314)]
    for t,k,h in ((.28,.301,.51),(.61,.627,.431),(.786,.11,.286),(1,-.037,.094)):
        end = add(add(foot,mul(arm,t)),mul(bend,-k*scale))
        fork.append((*end,max(.00112,radius*h)))
    stem(yard,fork,4,DARK,'pruned spur',phase=rng.random(),flutes=.844)
    if rng.random()<(.487 if terminal else .25):
        spray(yard,rng,fork[1:],.091,rng.choice((1,2,3)))


def release(yard,seed,tier,rack):
    """Unbound side shoots rise over the tiers, away from the straps."""
    starts = {
        3:(4,(.123,.191,-.351)), 4:(7,(-.137,.183,.296)),
        6:(5,(.164,.286,-.374)), 7:(2,(-.127,.211,.357)),
        11:(5,(-.086,.263,-.311)), 12:(3,(-.116,.426,.212)),
    }
    rng = Random(seed_for(seed,f'bent tip {tier}'))
    i,span = starts[tier]
    root = rack[i][:3]
    phase = rng.random()*tau
    axis = unit(span)
    side = orthogonal(axis)
    normal = cross(axis,side)
    path = [(*root,.01)]
    for t,bend,r in ((.172,.28,.016),(.29,.531,.011),(.43,.64,.014),
                     (.607,.29,.011),(.853,.861,.007),(1,.598,.002)):
        offset = radial(side,normal,phase+3.671*t)
        p = add(add(root,mul(span,t)),mul(offset,bend*.087))
        path.append((*p,r))
    stem(yard,path,6,RUSSET,'unpruned arm',step=.059,flutes=1.293,phase=phase)
    direction = (.351,1,-.38) if tier in (3,6) else (-.47,.621,.37)
    shoot(yard,rng,path[3][:3],.19,direction,.006)
    spray(yard,rng,path[3:],.104,rng.choice((2,3,4)))


def head(yard,seed,leader):
    """The central whip split above its wire. The ragged red leaves are
    still attached to last summer's swollen buds, three to a knot."""
    rng = Random(seed_for(seed,'terminal spur'))
    main = [(*leader[15][:3],.019),(-.084,2.117,-.376,.019),
            (-.106,2.202,-.429,.019),(-.137,2.256,-.428,.015),
            (-.129,2.309,-.462,.011),(-.151,2.393,-.45,.009),
            (-.173,2.426,-.481,.007),(-.193,2.481,-.486,.003)]
    fork = [(*main[3][:3],.01),(-.09,2.289,-.381,.013),
            (-.051,2.295,-.296,.009),(-.038,2.368,-.237,.009),
            (.006,2.397,-.167,.005),(.023,2.422,-.071,.003)]
    spur = [(*main[2][:3],.011),(-.164,2.248,-.493,.012),
            (-.223,2.259,-.576,.008),(-.283,2.249,-.612,.004)]
    for sprig in (main,fork,spur):
        stem(yard,sprig,5 if yard.draft else 8,RUSSET,'terminal spur',
             step=.044,flutes=1.167,twist=.881,phase=rng.random(),cap=True)
    clusters = (
        (main,7,((-.71,.521,.19),(.201,.736,-.541),(.718,.36,-.408))),
        (main,5,((.593,-.462,.18),(-.21,-.631,.72))),
        (fork,3,((.114,.782,.152),(.741,.031,.2))),
        (fork,5,((.586,.73,.11),(.441,-.456,.426),(-.35,-.264,.649))),
        (spur,3,((-.411,.21,.317),(.019,-.464,.73),(-.441,-.729,.227))),
    )
    for shoot,i,directions in clusters:
        for j,axis in enumerate(directions):
            axis = unit(axis)
            p = lerp(shoot[i-1],shoot[i],.917-.163*j)
            heel = add(p,mul(axis,rng.uniform(.022,.039)))
            stem(yard,[(*p,.0023),(*heel,.0016)],4,RUSSET,'petiole',cap=True)
            breadth = (-axis[1],axis[0],rng.uniform(-.29,.34))
            size = rng.uniform(.081,.128)
            leaf(yard,heel,axis,breadth,size,SCARLET if j<2 else CARMINE,rng)


def winter_pear(yard,p,axis,size,phase):
    """A small pear left beyond the picker. The side facing the sun
    shrivelled first and the five-pointed calyx has turned to leather."""
    heel = p[:3]
    back = add(heel,add(mul(axis,size*.29),(0,-.023*size,0)))
    neck = add(back,add(mul(axis,size*.17),(0,-.398*size,0)))
    pit = add(neck,add(mul(axis,size*.031),(0,-.214*size,0)))
    stem(yard,[(*heel,.0032),(*lerp(heel,back,.51),.0037),(*back,.0033),
               (*neck,.0027),(*pit,.0042)],5,RUSSET,'pear stalk',flutes=.684)
    def surface(t,r,angle):
        w = angle+phase+t*.31
        wrinkle = 1+.06*sin(w*5)+.036*sin(w*7)+.035*sin(w*10)*t
        d = radial(X,Z,angle)
        c = add(neck,mul(axis,.127*size*sin(t*pi)))
        y = size*(t-.035*cos(w*5)*t*t-.088*sin(w)*r)
        return add(add(c,(0,-y,0)),mul(d,size*r*wrinkle))
    n = 9 if yard.draft else 15
    grid,uv = [],[]
    stations = ((.071,.023),(.05,.073),(.109,.117),(.276,.164),(.409,.237),
                (.51,.306),(.682,.355),(.83,.328),(.936,.261),
                (.981,.148),(.971,.073),(.941,.018))
    for t,r in stations:
        grid.append([surface(t,r,tau*j/n) for j in range(n)])
        uv.append([(phase+j/n,.041+t*.916) for j in range(n+1)])
    yard.patch(LAC,grid,uv,'winter pear',wrap=True)
    if not yard.draft:
        # Rough russet patches along a cheek where the skin has cracked.
        for i,j in ((5,2),(6,3),(7,4),(5,8),(6,9),(8,12),(8,11)):
            offset = int(phase*n)
            a,b = (j+offset)%n,(j+offset+1)%n
            p,q,r = grid[i][a],grid[i][b],grid[i+1][b]
            l = lerp(p,q,.149)
            h = lerp(p,r,.867)
            m = lerp(q,r,.751)
            colour = DARK if j in (3,8,11) else RUSSET
            stem(yard,[(*l,.00023),(*lerp(l,h,.639),.00081),
                       (*h,.00047),(*m,.00014)],4,colour,'russet scar')
    base = surface(.901,0,0)
    for j in range(5):
        a = phase+tau*j/5
        end = add(surface(1.013,.124,a),mul(radial(Z,X,a),.031*size))
        root = surface(.977,.054,a+.211)
        mid = surface(1.021,.094,a+.323)
        stem(yard,[(*base,.0027),(*root,.0034),(*mid,.0022),(*end,.00049)],
             4,DARK if j%2 else LIGHT,'calyx',flutes=.66)


def fruit(yard,tier,rack):
    pairs = {
        4: ((6,(-.94,-.209,.342),.096,.897),),
        7: ((3,(-.733,-.211,.574),.132,.549),),
        11: ((6,(-.214,-.283,.813),.104,.213),(6,(.291,-.323,-.687),.079,.842)),
        12: ((3,(-.117,-.309,.829),.11,.419),),
    }
    for i,direction,size,phase in pairs.get(tier,()):
        anchor = rack[i]
        start = add(anchor,mul(unit(direction),anchor[3]*.71))
        end = add(start,mul(unit(direction),.064))
        stem(yard,[(*anchor[:3],.005),(*start,.0086),(*lerp(start,end,.67),.007),
                   (*end,.0037)],6,RUSSET,'fruit spur',flutes=1.12)
        winter_pear(yard,end,unit(direction),size,phase)
