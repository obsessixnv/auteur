"""One wing winds the ropes. The other draws air through banks of cast-iron flues."""
from math import cos, sin, tau, pi
from random import Random



def plinth(m):
    """Splayed stone footings and irregular repairs between hard corner quoins."""
    rng=Random(477)
    for side in (-1,1):
        for x in (4.698,6.401,8.118,15.606,17.063):
            for i in range(7):
                low=-.16+i*.706
                high=low+.685
                wide=.351 if x<8 else .831
                u=side*x
                z=.038+rng.uniform(.016,.143)+(0 if x<8 else .231)
                if i==0:
                    z+=.032
                def lift(h):
                    return [(a,h,b) for a,b in (
                        (u-wide*.5,z-.231),(u+wide*.5,z-.231),
                        (u+wide*.5,z-.041),(u+wide*.5-.056,z),
                        (u-wide*.5+.056,z),(u-wide*.5,z-.056))]
                a,b=lift(low),lift(high)
                m.face(a)
                m.face(b[::-1])
                for j in range(1,6):
                    m.face([a[j],a[j-1],b[j-1],b[j]])
            if x<8:
                continue
            for y in (5.321,10.718,13.065):
                q=side*x
                m.box((q,y,.052),(1.172,.427,1.016))
                m.box((q,y+.247,.081),(1.287,.165,1.142))
                m.box((q,y+.415,.148),(1.049,.229,.841))
        # A collecting gutter and heavy stone aprons hide the lower jamb joints.
        m.box((5.347*side,.252,.073),(4.167,.607,.524))
        m.box((5.347*side,.621,.156),(4.396,.155,.487))
        m.box((12.756*side,.224,-.149),(9.114,.563,.797))
        for i in range(16):
            p=8.332+.557*i
            m.box((p*side,.507,-.037),(.544,.156,.742+rng.random()*.158))
        for i in range(8):
            low=7.718+i*.481
            m.box((side*6.934,low,.013),(.579,.471,.604+rng.random()*.11))
        for q in (7.931,15.891):
            m.box((side*q,8.736,-.652),(.732,6.773,1.889))


def drape(m,x,y,z,width,height,finish):
    """A wind-kicked standard. Cloth ends split and lose whole triangular gores."""
    cols,rows=12,9
    rng=Random(round(abs(x)*941)+round(y*11))
    cuts=[rng.uniform(-.107,.103) if i not in (2,7,10) else rng.uniform(.194,.389)
          for i in range(cols+1)]
    def corner(i,j):
        u,v=i/cols,j/rows
        flap=sin(14*u+.777*v)+.427*cos(27*u+3.99*v)
        hem=cuts[i]*v**6*.193
        return (x+width*(u-.5+.171*v*v+.024*flap),
                y+height*(-v+.112*abs(2*u-1)*v**3+hem),
                z+.098*flap+.573*v*v+.13*sin(11*v))
    for j in range(rows):
        for i in range(cols):
            if j==rows-1 and i in (0,5,8):
                continue
            ids=((i,j+1),(i+1,j+1),(i+1,j),(i,j))
            pts=[corner(*p) for p in ids]
            uv=[(p/cols,q/rows) for p,q in ids]
            for order in ((0,1,2),(0,2,3),(2,1,0),(3,2,0)):
                m.face([pts[k] for k in order],finish,uvs=[uv[k] for k in order])
    h=width*.717
    m.pipe((x-h,y,z),(x+h,y,z),.045,'brass',7)
    for sign in (-1,1):
        m.pipe((x+h*sign,y,z),(x+(h+.23)*sign,y,z),.094,'gold',6,tip=.014)
        m.span((x+.38*width*sign,y-.056,z-.187),(x+.411*width*sign,y+.06,z+.129),
               .077,.079,'pitch')


def organ(m):
    """The paired anvils draw air through a stack of flues in a riveted cage."""
    for i in range(9):
        x=9.962+i*.49
        rise=(1,3,7,4,0,2,6,5,1)[i]
        h=8.67+.415*rise
        y=5.882
        z=.537+.109*sin(i*1.691)
        shade='verdigris' if i in (1,5,8) else 'bronze'
        m.lathe(x,z,[(y,.238,'iron'),(y+.189,.248,'bronze'),(y+.241,.199,'gold'),
                (y+.524,.142,'iron'),(h-.788,.139,shade),(h-.733,.169,'gold'),
                (h-.478,.168,'bronze'),(h-.371,.219,'brass'),(h,.231,shade),
                (h+.027,.241,'gold'),(h+.031,.176,'gold'),(h-.219,.175,'iron')],8,caps=False)
        m.box((x,y+.776,z+.128),(.154,.475,.041),'flue')
        m.box((x,y+1.009,z+.157),(.213,.054,.072),'iron')
        m.box((x,y+.539,z+.144),(.223,.092,.121),'gold')
        if i%2==0:
            m.span((x,8.371,.012),(x,h-.603,z),.067,.093,'iron')
    for y in (6.981,8.402):
        m.box((11.921,y,.812),(5.173,.116,.166),'iron')
        for i in range(5):
            m.disk(9.934+i*.974,y,.908,.034,'gold',7)
    m.box((11.963,5.972,.488),(5.297,.214,.866),'bronze')
    for side in (-1,1):
        x=11.924+side*2.628
        m.box((x,7.592,.718),(.218,3.546,.236),'iron')
        m.box((x,7.091,.742),(.257,.543,.251),'brass')
        m.span((x,6.131,.792),(x-.79*side,6.929,.862),.12,.154,'iron')
        m.span((x,8.481,.716),(x,10.674,-.081),.083,.113,'iron')
    # Hot air stack, sheltered under the narrow rail.
    for i in (-1,0,1):
        h=.31-.111*abs(i)
        m.box((11.929+i*1.101,5.649,.772),(.937,h,.242),'flue')
        for j in (-3,-1,1,3):
            m.box((11.931+i*1.101+j*.105,5.649,.916),(.083,h+.033,.094),'iron')


def bridge(m):
    """Low timber arcade on the chainmaker's side, higher on the smith's."""
    for side in (-1,1):
        z=1.644 if side<0 else 1.316
        y=5.514 if side<0 else 5.292
        x=side*11.917
        for i in range(4):
            q=x+(i-1.5)*2.113
            m.box((q,y-.197,.581),(.251,.274,2.184),'oak')
            m.span((q,y-1.581,.036),(q,y-.166,z-.291),.207,.229,'pitch')
            m.span((q,y-.921,.611),(q,y-.339,.128),.144,.146,'ash')
            m.box((q,y-.197,1.566),(.282,.307,.236),'iron')
            m.disk(q,y-.201,1.693,.068,'bronze',8)
        m.box((x,y,.682),(7.463,.151,1.951),'boards')
        m.box((x,y+.055,z+.034),(7.564,.142,.209),'oak')
        for i in range(17):
            q=x+.451*(i-8)
            h=1.023 if side<0 else .614
            if (i,side) in ((3,-1),(4,-1),(11,1)):
                continue
            m.box((q,y+h*.51,z),(.054,h,.058),'iron')
            if i%4==0:
                m.lathe(q,z,[(y+h-.14,.065,'lead'),(y+h+.067,.071,'iron'),
                        (y+h+.269,.014,'bronze')],5)
        m.box((x,y+h,z),(7.442,.101,.132),'lead')
        for j in range(3):
            col=11.828*side+(j-1)*2.162
            r=.784
            unit=[(0,-.106,'iron'),(.043,.027,'brass'),(.157,.088,'ashlar'),(.226,-.012,'stone')]
            m.arch(col,.698,r,3.489,4.78,unit,7)
            m.box((col,1.295,-.036),(1.62,.079,.131),'iron')
            m.box((col,.746,.055),(1.928,.157,.257),'stone')
            m.ring(col,3.597,[(.207,-.051,'iron'),(.251,.038,'bronze'),(.283,.013,'iron')],10)
    drape(m,-14.169,5.642,1.762,.957,1.481,'malachite')


def hitch(m,link):
    """The large wheel is trapped by the smaller pinion and a long broken chain."""
    x=-11.831
    m.ring(x,8.19,[(1.453,.165,'iron'),(1.476,.456,'bronze'),(1.531,.503,'gold'),
                  (1.652,.467,'engraved'),(1.721,.403,'iron')],48)
    m.ring(x,8.19,[(.289,.261,'iron'),(.347,.545,'gold'),(.483,.513,'bronze'),
                  (.519,.231,'iron')],18)
    for k in range(12):
        a=tau*k/12
        u,v=cos(a),sin(a)
        m.disk(x+1.585*u,8.19+1.585*v,.497,.053,'brass',7)
        m.span((x+.386*u,8.19+.386*v,.381),(x+1.503*u-.183*v,8.19+1.506*v+.183*u,.397),
               .131,.149,'ash')
        m.span((x+1.104*u,8.19+1.104*v,.351),(x+1.509*u+.21*v,8.19+1.51*v-.21*u,.351),
               .079,.118,'bronze')
    for x,n in ((-9.839,19),(-14.239,12)):
        for j in range(n):
            link(m,x+.033*cos(j),10.809-.286*j,.912,pi*j/2+.319,.098)
        m.box((x,10.861,.262),(.316,.217,1.607),'oak')
        m.disk(x,10.861,1.086,.072,'iron',8)
    drape(m,-8.493,11.316,.828,1.248,5.721,'malachite')
    drape(m,8.426,11.294,.815,1.141,4.053,'damask')


def tracery(m):
    """Layered iron rebate, copper hinge plates and foot of the casting ramp."""
    for side in (-1,1):
        m.box((3.281*side,1.438,.211),(.215,2.706,.361),'iron')
        m.box((3.296*side,2.491,.271),(.371,.418,.341),'stone')
        for h in (.789,1.827,2.372):
            m.box((2.799*side,h,.362),(1.194,.126,.112),'iron')
            for x in (2.281,2.971,3.311):
                m.disk(x*side,h,.438,.042,'brass',6)
        for x in (3.943,5.479):
            m.box((side*x,1.011,.141),(1.16,.082,.231),'bronze')
            m.box((side*x,2.114,.162),(.091,2.268,.079),'iron')
            for k in (-1,1):
                m.span((side*x,3.327,.161),(side*x+.414*k,3.706,.153),.064,.078,'iron')
            m.ring(side*x,3.917,[(.128,.074,'iron'),(.16,.196,'gold'),
                                 (.207,.138,'bronze')],10)
        m.arch(4.713*side,3.429,1.519,3.673,5.727,
               [(0,.02,'pitch'),(.092,.216,'ashlar'),(.169,.268,'stone'),
                (.211,.172,'soot')],8)
        m.disk(4.721*side,4.953,.044,.367,'iron',12)
        m.ring(4.721*side,4.953,[(.202,.051,'iron'),(.249,.172,'gold'),
               (.342,.183,'bronze'),(.421,.076,'stone')],12)
        for x in (.47,1.127,1.832):
            m.lathe(side*x,.332,[(.161,.118,'iron'),(.256,.123,'bronze'),
                    (.441,.077,'iron'),(.463,.106,'gold')],6)
    m.box((0,.728,-.14),(4.217,.129,.312),'bronze')
    for x in (-1.731,-.679,0,.679,1.731):
        m.disk(x,.733,.033,.066,'gold',8)
    m.ring(0,3.818,[(.427,-.369,'iron'),(.511,-.119,'brass'),(.569,-.071,'iron'),
           (.621,-.116,'gold'),(.662,-.387,'iron')],24)
    for i in range(8):
        a=i*pi/4
        m.span((0,3.816,-.133),(.486*cos(a),3.817+.486*sin(a),-.143),.061,.082,'bronze')
    m.disk(0,3.819,-.062,.129,'gold',10)
    for side in (-1,1):
        m.span((0,4.422,-.108),(.428*side,4.907,-.213),.088,.078,'iron')
        m.span((side*.581,3.838,-.203),(side*1.454,3.138,-.126),.079,.122,'bronze')
