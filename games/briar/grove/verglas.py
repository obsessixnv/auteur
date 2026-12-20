"""Dirt and leaves held in the thin ice of the Graft Stair."""

from math import cos, pi, sin, tau
from random import Random

from authoring.architecture.space import X, Y, Z, add, cross, mul, seed_for

from .bank import BEARD
from .carve import LEAF, Surface, lerp, radial, stem
from .fallen import DUFF
from .massif import noise
from .spurs import CARMINE
from .thaw import THAW

# The split outer grain of the white tree doubles as the fibrous coat
# of a frozen spur. Its cool side catches the reflected sky.
GLAZE = Surface('bark', 2.45, (.836,.953,1))
BRUISED = Surface('crimson',.18,(.596,.793,.822))
SPENT = Surface('autumn',.24,(.585,.592,.551))
SLUSH = Surface('thaw',.912,(.643,.711,.742))


def cast(yard, rng, at, size, mat, *, lift=0, angle=None, flat=False):
    """Whole pear leaf, damp at the heel and curled up at either edge.
    Turn the tip away from the stem as the thin parts of the leaf dry.
    """
    axis = radial(X,Z,rng.uniform(0,tau) if angle is None else angle)
    side = cross(axis,Y)
    lean = rng.uniform(-.286,.375)
    twist = rng.uniform(-.839,.732)
    bend = rng.uniform(-.228,.142)
    width = rng.uniform(.224,.367)
    slope = rng.uniform(-.109,.162)
    phase = rng.uniform(0,tau)
    narrow = ((-.188,.051),(.196,.766),(.526,1),(1,.039))
    low = ((-.188,.035),(.028,.114),(.254,.889),(.475,1),(.771,.62),(1,.028))
    high = ((-.188,.033),(-.052,.049),(.036,.212),(.136,.654),(.28,.906),
            (.462,1),(.614,.91),(.736,.632),(.923,.253),(1,.019))
    grid, uv = [], []
    outline = (narrow if yard.draft else low) if flat else (low if yard.draft else high)
    for t,w in outline:
        rise = .011+lift + size*(.112*sin(pi*t)+slope*t*t)
        if flat:
            rise = .007+lift+size*(.077*sin(pi*t)+.64*slope*t*t)
        if t<0:
            rise = -.029 if t<-.11 else .002+.311*lift
        x = bend*t*(t-.21)
        c = add(at,add(mul(axis,t*size),mul(side,x*size)))
        c = add(c,(0,rise,0))
        roll = lean+twist*t+.116*sin(phase+12*t)
        if flat:
            roll *= .713
        lateral = radial(side,Y,roll)
        up = radial(Y,side,-roll)
        def wing(sign):
            curl = .071+.086*sin(phase+6*t+sign)+.074*cos(t*13.9-sign)
            reach = width*(.941+.081*cos(t*21+sign))
            return add(c,mul(add(mul(lateral,reach*sign),mul(up,curl)),size*w))
        grid.append((wing(-1),c,wing(1)))
        uv.append(((.5-w*.49,t),(.5,t),(.5+w*.49,t)))
    yard.patch(mat,grid,uv,'blown leaf',both=not flat)


def fringe(yard, seed, at, axis, span, reach, nap, count, *, moss=False, frozen=THAW):
    """A torn lip of snow following a damp joint. The oldest growth pushes
    up through it, twisting towards the light as the tips ice over.
    """
    rng = Random(seed)
    material = BEARD if moss else frozen
    out = cross(Y,axis)

    def point(u,v,h):
        return add(add(at,(0,h,0)),add(mul(axis,span*.5*u),mul(out,reach*v)))

    # Keep two folds of the crust buried. The broken front breaks up
    # into disconnected clods where the stone has warmed.
    rows, coords = [], []
    phase = rng.random()
    m = 4 if yard.draft else 6
    n = max(7,round(span/(.083 if yard.draft else .049)))
    for j in range(m+1):
        v = j/m
        row, uv = [], []
        for i in range(n+1):
            u = 2*i/n-1
            spur = noise(u*3.47,1,seed)
            frost = noise(u*12.23,v*3.7,seed+7)
            bud = noise(u*8.15,v*2.67,seed-51)
            t = u+.296*frost/n
            a = -.2+v*(1.124+.424*spur+.219*bud-.38*u*u)+.056*frost
            puff = .527+.352*spur+.457*bud+.256*frost-.491*u**4
            y = nap*.794*(puff-2.833*(v-.343)**2)
            if j in (0,m) or i in (0,n):
                y = -.025
            row.append(point(t,a,max(y,-.029)))
            uv.append((phase+t*span*.5/.74,.123+v*.374+.047*frost))
        rows.append(row)
        coords.append(uv)
    yard.patch(material,rows,coords,'icy ledge')

    def ear(p,q,r,wide,roll,mat):
        a = radial(axis,out,roll)
        b = radial(axis,out,roll+.649)
        grid = []
        for c,d in ((p,mul(a,wide)),(q,mul(b,.833*wide)),(r,mul(a,.134*wide))):
            grid.append((add(c,mul(d,-1)),add(c,d)))
        yard.patch(mat,grid,(((.587,.52),(.621,.52)),((.59,.334),(.617,.334)),
                            ((.605,.243),(.609,.243))),'frosted frond',both=True)

    for i in range(count):
        u = rng.uniform(-.951,.932)
        v = rng.uniform(.048,.617)
        length = rng.uniform(.63,1.226)*nap
        turn = rng.uniform(-1.199,2.733)
        tilt = rng.uniform(-1.194,.749)
        pitch = rng.uniform(.078,.989)
        w = rng.uniform(.0051,.0129)
        buried = point(u,v,-.033)
        tip = add(point(u,v,length),mul(axis,length*tilt))
        top = add(tip,mul(out,pitch*length))
        elbow = add(point(u,v,.583*length),mul(axis,length*.257*tilt))
        elbow = add(elbow,mul(out,.517*pitch*length))
        if yard.draft and i%3==2:
            continue
        mat = BEARD if moss and i%3==1 else frozen
        ear(buried,elbow,top,w,turn,mat)
        if not yard.draft and i%3:
            fork = add(elbow,mul(axis,(.028 if i%2 else -.034)))
            spur = add(fork,(0,.361*length,0))
            ear(elbow,add(fork,(0,.137*length,0)),spur,w*.631,turn+.426,mat)


def heap(yard, rng, at, axis, span, reach, count, size):
    """Deep red amongst the brown, twisted over the needles and the grit."""
    out = cross(Y,axis)
    bearing = rng.uniform(0,tau)
    twist = rng.uniform(-.652,.636)
    for i in range(count):
        u,v = rng.uniform(-.491,.488),rng.uniform(-.514,.559)
        p = add(at,add(mul(axis,u*span),mul(out,reach*(v+twist*u))))
        mat = DUFF if i<count*.552 else CARMINE if i%3==1 else LEAF
        length = size*rng.uniform(.617,1.18)
        lift = rng.uniform(-.008,.003)+length*(.137*i/count+.091)
        turn = bearing+rng.uniform(-1.16,1.763)+(pi if i%4==0 else 0)
        if not yard.draft or i%3 or i>count*.713:
            cast(yard,rng,p,length,mat,lift=lift,angle=turn)


def rime(yard, seed, at, size, number):
    """Rime on the old wood of the hedge. The thin lateral spurs freeze
    before the thicker stems, leaving a dark line at the base."""
    for i in range(number):
        rng = Random(seed+i*11)
        if yard.draft and i%3==2:
            continue
        x,y,z = at
        p = x+rng.uniform(-.041,.039),y-.027,z+rng.uniform(-.108,.112)
        lean = rng.uniform(-.31,-.021)
        spread = rng.uniform(-.264,.226)
        height = rng.uniform(.117,.204)-.198*abs(spread)
        tip = add(p,mul((lean,height,spread),size))
        q = add(lerp(p,tip,.344),mul((.026,.041,-.021),size))
        kink = mul((rng.uniform(-.025,.024),rng.uniform(-.023,.022),.019),size)
        r = add(lerp(q,tip,.63),kink)
        rad = size*rng.uniform(.0041,.008)
        mat = THAW if i%2 else GLAZE
        stem(yard,[(*p,rad),(*q,.914*rad),(*r,.643*rad),(*tip,.0011)],4,
             mat,'iced stem',phase=rng.uniform(.652,.708))
        for j in range(4):
            root = lerp(q,r,(j+rng.uniform(.031,.847))*.25)
            side = 1 if j%2 else -1
            width = size*rng.uniform(.039,.099)
            twig = (rng.uniform(-.911,.32),rng.uniform(-.212,1.06),rng.uniform(.32,.969)*side)
            elbow = add(root,mul(twig,rng.uniform(.391,.706)*width))
            hook = (rng.uniform(-.243,.277),rng.uniform(-.288,.49),rng.uniform(-.307,.188))
            end = add(root,mul(add(twig,hook),width))
            material = THAW if i%4==1 and j==2 else GLAZE
            stem(yard,[(*root,.0048*size),(*elbow,.0031*size),(*end,.0008)],3,
                 material,'frozen thorn',phase=rng.uniform(.254,.297))
            if not yard.draft and j%2!=i%2:
                bud = add(elbow,mul((-.57,.368,-.28*side),width))
                stem(yard,[(*elbow,.0033*size),(*bud,.0008)],3,
                     GLAZE,'rime bud',phase=.658)


def lower(yard, seed):
    """Broken strips of ice hanging on the lee side of the parapet.
    Rain has washed tongues of grit into the cross joints of the walkway.
    """
    from castle import joinery, site
    street = site.FOOT+7
    kerb = site.RIGHT-.313
    for z,span,reach,nap in (
            (10.532,1.04,.213,.086), (11.389,.706,.348,.061),
            (12.817,1.765,.219,.067), (14.129,1.117,.391,.089),
            (15.021,.651,.194,.073), (15.636,.701,.256,.068),
            (16.337,.723,.177,.045), (17.074,1.079,.312,.095),
            (17.998,1.213,.272,.128), (18.852,.619,.319,.113),
            (19.673,1.166,.177,.082), (20.368,.713,.303,.104),
            (21.393,1.164,.331,.089), (22.421,.671,.143,.074)):
        text = seed_for(seed,str(z))
        p = kerb,0,z-street
        axis = mul(Z,-1)
        fringe(yard,text,p,axis,span,reach,nap,round(25*span))
        if reach>.208:
            p = kerb-.016,0,z+.147-street
            fringe(yard,text+37,p,axis,span*.811,reach*.43,nap*1.172,
                   round(16*span),moss=True)

    for z,scale,count in ((10.39,.86,6),(11.473,.74,4),(12.189,1.041,8),
                          (13.482,.647,6),(14.675,.858,7),(15.32,.93,6),
                          (16.486,.694,4),(16.985,.994,9),(17.449,.618,4),
                          (17.969,1.179,11),(18.753,.819,7),(19.204,1.147,10),
                          (19.87,.641,3),(20.268,.85,6),(21.731,.964,5)):
        rime(yard,seed_for(seed,str(z)),(kerb-.078,0,z-street),scale,count)

    # The west piers shelter shorter, darker clumps.
    for i,bank in ((1,.397),(2,.616),(3,.789),(4,.376)):
        x,y,z = joinery.drum(i)
        p = x+.251,0,max(z,site.FOOT+.236)-street
        fringe(yard,seed+57*i,p,Z,bank,.172,.078,13)
        p = x+.212,0,z+.27-street
        fringe(yard,seed+19*i,p,Z,.511,.142,.096,14,moss=True)

    for x,z,span,count in [
            (2.766,10.743,.413,6), (3.191,11.377,.802,8),
            (3.189,12.681,.922,9), (3.264,14.279,.709,7),
            (2.724,15.383,.312,3), (3.031,15.997,.779,4),
            (3.186,17.316,.926,14), (3.291,18.103,.667,7),
            (2.812,18.762,.662,5), (3.213,19.574,.87,8),
            (3.019,20.281,.624,4), (-2.742,11.381,.612,6),
            (-2.991,13.512,.566,6), (-2.629,14.267,.631,4),
            (-2.406,17.319,.469,5), (-2.929,18.759,.473,4)]:
        salt = seed_for(seed,str(x))
        p = x,0,z-street
        fringe(yard,salt,p,X,span,.083,.024,6,moss=count%4==0)
        heap(yard,Random(salt),p,X,span,.244,count,.146)

    # Diagonal break in the stone just east of the blade. The deep part
    # holds a small amount of wet grit and the stem of a curled leaf.
    rng = Random(seed)
    crack = .497,0,.868
    p = 1.902,-.008,18.521-street
    fringe(yard,seed,p,crack,.349,.041,.018,8,moss=True)
    cast(yard,rng,(1.944,-.007,18.598-street),.171,CARMINE,lift=.001,angle=.707)
    cast(yard,rng,(2.087,-.004,18.754-street),.093,LEAF,lift=.003,angle=-.316)
    for x,z,n in ((2.373,19.248,4),(1.781,17.326,3),(-1.899,16.996,3)):
        heap(yard,rng,(x,0,z-street),crack,.236,.137,n,.149)
    for x,z,angle in ((2.238,18.033,.275), (2.424,18.407,-.562), (2.698,19.147,.661),
                      (2.411,17.338,1.877), (-2.386,17.025,-.316)):
        cast(yard,rng,(x,0,z-street),.177,CARMINE,lift=.009,angle=angle)

    sill(yard,seed,street)


def swept(yard):
    """Keep stems out of the oak doors and the iron tyres behind them."""
    from castle import joinery, site
    x,y,z = add(yard.origin,yard.point((0,0,0)))
    if site.LEFT < x < site.LEFT+1.09:
        if abs(z-joinery.DOOR_Z)<joinery.WIDTH:
            return 'sill'
        if site.SOUTH-5 < z < site.SOUTH:
            return 'wheel'


def tyre(yard, seed):
    """The narrow strip of frost between the iron rim and the arcade."""
    rng = Random(seed)
    for i in range(7):
        x = (i-3)*.249+rng.uniform(-.082,.071)
        p = x,-.006,.418+rng.uniform(-.056,.039)
        fringe(yard,seed+7*i,p,X,rng.uniform(.197,.442),.118,.042,6,moss=i%3==1)
        for j in range(6):
            point = (x+rng.uniform(-.162,.154),-.006,p[2]+rng.uniform(-.064,.073))
            cast(yard,rng,point,rng.uniform(.069,.127),LEAF if j==4 else DUFF,flat=True)


def pinned_leaf(yard, rng, p, mat):
    """Press the blade into a crevice and lift just the midrib."""
    axis = radial(X,Z,rng.uniform(0,tau))
    side = cross(axis,Y)
    length = rng.uniform(.071,.161)
    width = rng.uniform(.222,.342)*length
    curl = rng.uniform(-.004,.003)
    pressure = rng.uniform(.002,.0068)
    grid, uv = [], []
    narrow = ((-.111,.082),(.094,.512),(.432,1),(.796,.587),(1,.043))
    full = ((-.117,.057),(.032,.219),(.125,.705),(.249,.973),(.477,1),
            (.561,.862),(.816,.475),(.951,.163),(1,.027))
    phase = length*187
    for t,w in narrow if yard.draft else full:
        h = pressure if t>0 else -.029
        c = add(add(p,mul(axis,t*length)),(0,h,0))
        c = add(c,mul(side,width*t*t*.527*sin(phase)))
        wings = []
        for sign in (-1,1):
            fold = sin(phase+.91*sign+21*t)
            edge = add(c,mul(side,sign*w*width*(1+.11*fold)))
            wings.append(add(edge,(0,w*(curl*sign+.00237*fold),0)))
        grid.append((wings[0],add(c,(0,.004*w,0)),wings[1]))
        uv.append(((.5-w*.49,t),(.5,t),(.5+w*.49,t)))
    yard.patch(mat,grid,uv,'pressed leaf')


def threshold(yard, seed):
    """The oak doors push a few brittle leaves over the sill. The bottom
    edge passes nineteen millimetres above the flags.
    """
    rng = Random(seed)
    # Silt is frozen into the seam where the arcade meets the flags.
    # Keep an interruption between each pair of dirty ice patches.
    for i,x in enumerate((-.704,-.215,.153,.787)):
        p = x,-.006,.572-.089*x+rng.uniform(-.041,.042)
        fringe(yard,seed+7*i,p,X,rng.uniform(.276,.418),.114,.006,19,moss=i==2,frozen=SLUSH)
    for j in range(69):
        p = rng.uniform(-.899,.946),-.006,rng.uniform(-.327,.432)
        if j>=35:
            p = rng.uniform(-.97,.944),-.006,rng.uniform(.31,.581)
        mat = BRUISED if j%9 in (0,5) else SPENT if j%3==1 else DUFF
        pinned_leaf(yard,rng,p,mat)


def sill(yard, seed, street):
    """The doors brush the middle clear. Broken ice clings to the ends
    and a few leaves have frozen through under the straps.
    """
    from castle import joinery, site
    rng = Random(seed_for(seed,'sill'))
    end = joinery.DOOR_Z - street
    start = joinery.PINTLE_X
    for i,(dz, width, reach, nap, leaves) in enumerate((
            (-1.481,.463,.139,.009,14), (-1.09,.307,.077,.007,4),
            (-.693,.229,.096,.008,3), (.481,.198,.064,.006,2),
            (1.021,.39,.142,.008,8), (1.452,.46,.184,.009,11))):
        x = start+.062+rng.uniform(-.031,.057)
        z = end+dz
        salt = seed_for(seed, 'jamb'+str(i))
        fringe(yard,salt,(x,.002,z),Z,width,reach,nap,9,frozen=SLUSH)
        if leaves>=8:
            fringe(yard,salt+7,(site.LEFT-.089,.001,z+.091),Z,width*.54,.079,.008,19)
        for j in range(leaves):
            p = rng.uniform(start+.02,site.LEFT-.006),.001,z+rng.uniform(-width*.55,width*.55)
            mat = BRUISED if j%11==1 else SPENT if j%3!=1 else DUFF
            pinned_leaf(yard,rng,p,mat)
    for dz, w in [(-1.04,.739),(-.417,.256),(.604,.419),(1.389,.517)]:
        fringe(yard,rng.randrange(1<<24),(site.LEFT-.035,0,end+dz),Z,w,.085,.007,13,frozen=SLUSH)
    for j in range(19):
        # The frozen crust breaks into beads either side of the foot line.
        sign = -1 if j%2 else 1
        z = end+sign*rng.uniform(.274,1.495)
        x = start+.082 if j%4<2 else site.LEFT-.054
        p = x+rng.uniform(-.041,.081),.001,z
        fringe(yard,seed+21*j,p,Z,rng.uniform(.07,.166),.055,.007,3)


def stairs(yard, seed):
    """Ice in the joint below a lip, and one last drift pressed into
    the bend between the west foot of the stairs and the arcade.
    """
    from castle import site
    axis = mul(X,-1)
    for side,marks in (
            (1, ((0,1.92,12), (1,1.56,6), (2,1.131,6), (3,1.46,5), (5,.93,6),
                 (6,1.557,6), (7,.712,4), (9,1.019,5), (11,1.34,5), (14,1.542,7))),
            (-1,((0,1.141,7), (1,.619,3), (3,.984,6), (4,.816,4),
                 (6,1.079,4), (10,.618,4), (13,.739,4), (15,.681,6)))):
        for i,span,n in marks:
            salt = seed_for(seed,str((side,i)))
            rng = Random(salt)
            edge = site.LEFT+.232 if side<0 else site.RIGHT-.302
            x,y,z = edge-side*.5*span,site.STEP*i,-i*site.RUN
            p = x,y,z+.016
            fringe(yard,salt,p,axis,span,.164,rng.uniform(.038,.081),17)
            if i in (0,1,3,6,9,10,14):
                root = edge-side*.167,y,z+.023
                fringe(yard,salt+13,root,axis,.544,.068,.091,11,moss=True)
                if side>0:
                    rime(yard,salt+29,(edge-.097,y,z+.151),.629,5)
            p = x-side*.118,y,z+.161
            heap(yard,rng,p,axis,span*.837,.131,n,rng.uniform(.105,.142))
