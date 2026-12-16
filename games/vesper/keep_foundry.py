"""The broken bell foundry. All three furnaces are lit from deep in the hearth."""
from math import cos, pi, sin, sqrt, tau
from random import Random

from keep_houses import Joiner, gable
from keep_mesh import Mason, pointed, radial, fleche, lancet


def opening(m,half,spring,apex,foot,w,front,back):
    """The jambs and stone over a deep two-centred opening."""
    arc=[(half,foot)]+pointed(half,spring,apex)
    for sign in (-1,1):
        for (u,y),(v,h) in zip(arc,arc[1:]):
            for z,side in ((front,1),(back,-1)):
                row=[(sign*u,y,z),(sign*w,y,z),(sign*w,h,z),(sign*v,h,z)]
                m.face(row[::sign*side])
        m.face([(sign*w,foot,front),(sign*w,foot,back),
                (sign*w,apex,back),(sign*w,apex,front)][::sign])
    m.arch(0,foot,half,spring,apex,[(0,back,''),(0,front,'')])


def casting_hall():
    """Large missing roof so the eclipse is framed by the surviving north arch."""
    m=Mason(True)
    with m.at(0,0,0):
        opening(m,2.38,2.56,5.48,-.611,8.107,0,-1.7)
    m.box((0,2.59,-5.511),(16.211,6.46,7.691))
    m.box((0,6.534,-4.699),(16.207,2.109,9.392))
    opening(m,5.266,11.156,18.479,7.584,8.086,-.175,-3.288)
    for s in (-1,1):
        # The winding rooms stand on either side of the main hearth.
        m.box((s*12.644,5.31,-5.096),(9.109,11.92,9.627))
        m.box((s*17.53,6.045,-4.631),(.93,13.104,9.233))
        for x in (8.22,15.59):
            m.box((s*x,6.66,-.316),(.956,14.61,1.248))
        m.box((s*7.213,9.074,-.187),(1.209,19.336,.749))
    return m


def lane_return():
    """The narrow end of the hearth overlooks a climb of 1 in 6⅔."""
    m=Joiner()
    for x,mat in ((-3.239,'black'),(-1.154,'red'),(1.151,'amber'),(3.256,'black')):
        lancet(m,x,.014,2.067,.817,5.641,mat)
        m.box((x,4.163,.126),(1.682,.141,.227),'iron')
        m.box((x,5.477,.116),(1.682,.123,.192),'iron')
        lancet(m,x,.013,8.805,.459,2.455,'black',False)
        m.box((x,1.657,.016),(1.966,.318,.543),'ashlar')
        m.box((x,1.863,.053),(2.018,.117,.609),'stone')
        for q in (-.439,0,.439):
            m.box((x+q,1.741,.117),(.157,.285,.28),'iron')
    for x in (-4.362,0,4.349):
        m.box((x,5.976,-.1),(.411,12.611,.773),'soot')
        m.box((x,1.866,.052),(.533,.194,.693),'stone')
        m.box((x,7.408,.05),(.618,.339,.699),'stone')
        m.box((x,11.308,.049),(.589,.237,.763),'stone')
        fleche(m,x,12.249,-.044,.381,2.661,'slate',6)
    for h in (8.103,11.526,12.514):
        m.box((0,h,.037),(9.213,.327,.614),'ashlar')
        m.box((0,h+.179,.086),(9.347,.109,.779),'lead')
    for x in (-2.122,2.092):
        m.pipe((x,.489,.144),(x,11.213,.144),.09,'lead',6)
        for h in (1.287,3.719,5.88,8.541,10.766):
            m.pipe((x,h,.144),(x,h+.099,.144),.122,'iron',6)
    return m


def hunt(m,x,y,z,r,pegs=16):
    """The pegged gear trained on the chains which turn the casting moulds."""
    m.ring(x,y,[(r*.749,z-.136,'iron'),(r*.747,z+.138,'rust'),
           (r*.863,z+.17,'iron'),(r*.902,z+.098,'gold'),
           (r*.936,z+.043,'rust'),(r*.947,z-.136,'iron')],pegs*2)
    for k in range(pegs):
        a=tau*k/pegs
        u,v=cos(a),sin(a)
        def p(t,d=0):
            return x+r*t*u,y+r*t*v,z+d
        m.span(p(.916),p(1),.18,.164,'rust')
        if k%2==0:
            m.span(p(.066),p(.801),.157,.183,'iron')
            m.disk(*p(.818,.173),.048,'gold',6)
    m.pipe((x,y,z-.422),(x,y,z+.183),r*.146,'iron',10)
    m.ring(x,y,[(r*.103,z+.147,'rust'),(r*.108,z+.214,'gold'),(r*.143,z+.19,'iron')],12)


def grate(m,rng):
    # A red-hot bed, a bleaker upper cavity, pierced slats and an iron drip rail.
    m.pane(0,-1.634,-.068,2.465,2.59,5.76,'black')
    m.pane(0,-1.624,.038,2.267,1.051,2.532,'red')
    for j in range(4):
        for i in range(-6,7):
            x=.343*i+rng.uniform(-.094,.094)
            y=.642+.23*j+rng.uniform(-.126,.113)
            z=-.669-.249*j+rng.uniform(-.039,.044)
            mat=rng.choice(('ember','ember','rust','red','gold'))
            m.pipe((x-.229,y-.148,z),(x+.173,y+rng.uniform(-.17,.36),z-.137),
                   rng.uniform(.097,.229),mat,6,tip=rng.uniform(.082,.166))
            m.lathe(x,z,[(y-.18,.199,mat),(y,.243,'rust'),(y+.137,.145,mat)],5)
    for i in range(-6,7):
        x=i*.344
        h=2.614+sqrt(2.984**2-(abs(x)+.603)**2)
        m.box((x,h*.5,-.443),(.145,h,.172),'iron')
        if i%2==0:
            m.lathe(x,-.379,[(1.989,.159,'gold'),(2.282,.174,'iron'),(2.613,.012,'gold')],6)
    for y in (.644,1.021,2.116,3.12):
        m.box((0,y,-.365),(4.781,.141,.217),'iron')
        for k in range(-3,4):
            m.disk(k*.688,y,-.254,.049,'gold',6)
    for x in (-1.038,1.038):
        m.span((x-1.035,2.097,-.299),(x+1.035,3.133,-.289),.141,.089,'rust')
    m.box((0,.199,-.322),(4.812,.396,1.577),'soot')
    m.box((0,.476,-.276),(4.965,.185,1.472),'stone')


def furnace():
    """Sightlines from both lanes pick out the wheel teeth and patterned grilles."""
    m=Joiner()
    m.offset=(0,-1.424,-.964)
    grate(m,Random(11991))
    m.arch(0,-.303,2.381,2.561,5.482,
           [(0,-.116,'pitch'),(0,.177,'iron'),(.091,.278,'rust'),
            (.183,.269,'iron'),(.297,.054,'soot'),(.411,.237,'ashlar'),
            (.762,.298,'soot'),(.847,.393,'stone'),(.983,-.027,'soot')],12)
    outside=pointed(2.381,2.561,5.482,.771,13)
    inside=pointed(2.381,2.561,5.482,.367,13)
    for s in (-1,1):
        for i in range(13):
            def piece(e,d):
                (a,b),(u,v)=e[i:i+2]
                return [(s*(a+t*(u-a)),b+t*(v-b),d) for t in (.037,.963)]
            m.face((piece(inside,.338)+piece(outside,.301)[::-1])[::-s],
                   ('ashlar','stone','stone','soot','stone')[i%5])
        for k in range(6):
            m.box((2.958*s,.196+.414*k,.223),(.444,.393,.209),'stone' if k%3 else 'ashlar')
        for x in (3.943,5.479):
            lancet(m,s*x,.016,1.016,.485,3.546,'red' if x==3.943 else 'black',False)
            for y in (1.773,2.881,3.556):
                m.box((s*x,y,.152),(.982,.053,.054),'iron')
        # Scars left by a missing gallery of pulleys.
        for x in (6.762,7.477):
            m.box((x*s,8.688,.253),(.23,17.716,.278),'soot')
            for h in (.298,.942,4.994,10.899,11.347,15.131,17.89):
                m.box((x*s,h,.247),(.325,.234,.423),'stone' if h<11 else 'lead')
        for x in (8.235,15.589):
            m.box((x*s,.401,.187),(1.191,1.242,.408),'soot')
            m.box((x*s,1.075,.174),(1.249,.199,.481),'stone')
            m.box((x*s,10.947,.139),(1.427,.294,.927),'stone')
            m.box((x*s,11.316,.171),(1.271,.398,.917),'lead')
            fleche(m,x*s,13.428,-.193,.861,4.971,'tiles',6)
        for x in (9.67,11.815,13.992):
            lancet(m,x*s,-.257,.684,.791,4.131,
                   'black' if (x==11.815)==(s<0) else ('amber' if s<0 else 'red'))
            m.box((x*s,1.942,-.106),(1.61,.088,.079),'iron')
        for y in (.542,5.513,10.894):
            m.box((12.211*s,y,-.193),(9.963,.277,.522),'ashlar')
            m.box((12.211*s,y+.164,-.131),(9.964,.094,.657),'stone')
        for x in (9.375,14.312):
            m.box((x*s,8.225,-.155),(.218,4.976,.294),'pitch')
        for x in (10.84,12.875):
            lancet(m,x*s,-.266,6.081,.808,3.957,'black',False)
        hunt(m,11.831*s,8.19,.233,2.397,24)
        hunt(m,13.916*s,6.232,.177,.909,12)
        m.box((11.868*s,5.834,.299),(6.734,.284,.89),'oak')
        for x in (9.385,11.868,14.326):
            m.span((x*s,5.975,.259),(x*s,8.316,.111),.339,.264,'oak')
            m.span((x*s,4.987,-.088),(x*s,5.893,.712),.186,.211,'pitch')
    for y,w,d,mat in ((7.097,.203,.724,'soot'),(7.372,.346,.912,'ashlar'),
                      (7.611,.143,1.143,'stone')):
        m.box((0,y,.077),(16.812,w,d),mat)
    for i in range(-7,8):
        if i in (-6,2,5):
            continue
        x=i*.916
        m.box((x,6.557,.214),(.439,.93,.49),'soot')
        m.box((x,6.91,.347),(.578,.317,.556),'stone')
    return m


def link(m,x,y,z,angle,r=.145):
    """Octagonal oval link, with a square-section iron bar."""
    with m.at(x,y,z,angle):
        inner=[]
        outer=[]
        for i in range(8):
            c,s=cos(tau*i/8),sin(tau*i/8)
            inner.append((.68*r*c,1.46*r*s))
            outer.append((1.12*r*c,1.94*r*s))
        for j in range(8):
            a,b=inner[j-1],inner[j]
            u,v=outer[j-1],outer[j]
            for t in (-1,1):
                m.face([(*q,t*.229*r) for q in (a,u,v,b)][::t],'lead' if j%5==1 else 'iron')
            for p,q,side in ((a,b,-1),(u,v,1)):
                m.face([(*p,-.229*r),(*q,-.229*r),(*q,.229*r),(*p,.229*r)][::side],'iron')


def bell(m,x,y,z,r):
    """A hollow, rippling bronze skirt, clapper, shoulder fillets and suspension loops."""
    if r<1:
        profile=[(.287,.813,'iron'),(.186,1,'gold'),(.268,1.016,'gold'),
                 (.362,.851,'rust'),(.956,.651,'gold'),(1.326,.599,'gold'),
                 (1.405,.613,'iron'),(1.574,.512,'rust'),(1.747,.214,'gold')]
        m.lathe(x,z,[(y+h*r,k*r,mat) for h,k,mat in profile],12)
        m.pipe((x,y-.146*r,z),(x,y+.311*r,z),.135*r,'iron',6)
        link(m,x,y+1.764*r,z,0,.104*r)
        return
    profile=[(.224,.719,'iron'),(1.386,.506,'iron'),(1.697,.273,'iron'),
             (1.734,.083,'iron')]
    m.lathe(x,z,[(y+h*r,k*r,mat) for h,k,mat in reversed(profile)],20,caps=False)
    profile=[(.219,.724,'iron'),(.183,.865,'gold'),(.157,.959,'iron'),(.197,1,'gold'),
             (.244,1.022,'gold'),(.296,.995,'rust'),(.346,.888,'gold'),(.382,.858,'iron'),
             (.399,.873,'gold'),(.423,.858,'gold'),(.509,.807,'rust'),(.849,.687,'gold'),
             (1.209,.607,'gold'),(1.316,.594,'iron'),(1.344,.606,'gold'),(1.366,.608,'gold'),
             (1.399,.582,'iron'),(1.45,.579,'gold'),(1.632,.472,'rust'),(1.713,.278,'gold'),
             (1.733,.094,'iron')]
    m.lathe(x,z,[(y+h*r,k*r,mat) for h,k,mat in profile],24,caps=False)
    for i in range(10):
        with m.at(x,y,z,tau*i/10):
            m.span((0,1.076*r,.63*r),(0,.698*r,.757*r),r*.156,r*.045,'rust')
            m.span((0,1.223*r,.613*r),(-.109*r,.937*r,.682*r),r*.077,r*.04,'iron')
            m.span((0,1.223*r,.613*r),(.109*r,.937*r,.682*r),r*.077,r*.04,'iron')
            m.span((-.109*r,.937*r,.682*r),(0,.638*r,.799*r),r*.065,r*.04,'iron')
            m.span((.109*r,.937*r,.682*r),(0,.638*r,.799*r),r*.065,r*.04,'iron')
    m.pipe((x,y,z),(x,y+r*1.611,z),.063*r,'iron',8)
    m.lathe(x,z,[(y-.171*r,.043*r,'gold'),(y-.023*r,.154*r,'iron'),
            (y+.079*r,.142*r,'gold'),(y+.137*r,.069*r,'iron')],10)
    for s in (-1,1):
        link(m,x+s*.126*r,y+1.764*r,z,0,.115*r)


def bellcote():
    m=Joiner()
    # The outer arch carries the broken trusses. The bell hangs from its own oak headstock.
    m.arch(0,7.451,5.266,11.156,18.479,
          [(0,-.371,'ashlar'),(0,.107,'iron'),(.088,.217,'lead'),(.162,.233,'stone'),
           (.346,.041,'soot'),(.417,.236,'ashlar'),(.771,.283,'stone'),
           (.852,.366,'lead'),(1.033,.136,'ashlar'),(1.061,-.224,'soot')],14)
    m.box((0,18.681,-1.337),(16.429,.629,4.054),'ashlar')
    for s in (-1,1):
        m.box((6.19*s,11.234,.075),(2.049,.39,.961),'ashlar')
        m.box((6.19*s,11.533,.134),(2.21,.233,1.114),'stone')
        for i in range(5):
            m.box((6.26*s,8.033+.669*i,.073),(.861,.624,.732),'ashlar')
        m.box((4.144*s,9.624,-.996),(.47,4.381,.511),'pitch')
        m.span((4.147*s,8.412,-.977),(2.006*s,11.885,-.986),.331,.366,'oak')
        m.span((5.457*s,8.915,-.912),(4.115*s,10.349,-.909),.163,.226,'oak')
        m.box((4.133*s,11.711,-.943),(.722,.453,.633),'rust')
        for k in range(14):
            link(m,s*2.844,11.985+.389*k,-1.016,.19+.5*pi*k,.133)
    m.box((0,11.936,-.977),(10.812,.621,.558),'oak')
    for x in (-2.844,-.633,.633,2.844):
        m.box((x,11.973,-.973),(.264,.78,.712),'iron')
        m.disk(x,11.996,-.614,.068,'gold',8)
    bell(m,0,8.047,-.966,2.015)
    # A jagged outline of missing crenels, scorched oak and weathered copper.
    for i,h in enumerate((2.137,1.114,1.33,.526,.18,.241,.598,1.673,2.083,
                          1.073,.579,.133,.507,1.16,.63,1.367,1.885)):
        x=(i-8)*.955
        m.box((x,18.919+h*.5,-.548),(.947,h,.994),'ashlar')
        if h>1.3:
            m.box((x,18.959+h,-.547),(1.096,.154,1.112),'stone')
    for s in (-1,1):
        m.span((s*7.656,17.985,-1.713),(s*4.68,22.857+s*1.194,-1.884),.356,.412,'pitch')
        m.span((s*7.886,18.156,-2.841),(s*4.19,23.531-s*.972,-2.867),.326,.371,'oak')
        fleche(m,s*7.097,18.213,.057,.816,5.839+s,'slate',6)
    fleche(m,0,19.466,-.388,.715,4.022,'tiles',6)
    return m


def chimney(old):
    """A square plinth; octagonal flues and riveted reinforcement above."""
    m=Joiner()
    h=23.668 if old else 30.341
    m.box((0,7.877,0),(5.219,12.994,5.217),'soot')
    m.box((0,14.714,0),(5.697,.786,5.593),'stone')
    m.lathe(0,0,[(14.976,3.138,'iron'),(15.317,3.227,'ashlar'),
            (16.178,2.915,'soot'),(16.344,2.986,'iron'),
            (17.316,1.964,'soot'),(17.485,2.079,'iron'),(17.618,2.062,'rust'),
            (h-1.45,1.469,'soot'),(h-1.364,1.644,'iron'),(h-1.111,1.699,'stone'),
            (h-.447,1.783,'soot'),(h-.206,1.917,'iron'),(h,1.891,'rust')],8)
    for k in range(8):
        with m.at(0,0,0,k*pi/4):
            m.box((0,h+.467,1.402),(.691,1.047,.488),'ashlar')
            m.box((0,h+.943,1.394),(.833,.149,.589),'iron')
            m.span((0,17.313,1.874),(0,h-1.417,1.338),.171,.177,'iron')
            m.box((0,16.999,2.22),(.109,1.608,.135),'iron')
    for h0 in (19.252,h-2.394):
        r=2.017-(h0-17.527)*.534/(h-18.978)
        m.lathe(0,0,[(h0,r,'iron'),(h0+.184,r+.013,'iron'),(h0+.246,r-.045,'rust')],8)
    for k in range(4):
        with m.at(0,0,0,k*pi/2):
            for x in (-1.283,0,1.283):
                lancet(m,x,2.617,11.357,.441,2.179,'red' if old else 'amber',False)
    return m


def watch_hall(west):
    """The chainmaker has a closed hoist. The anvil yard is still drawing iron."""
    m=Joiner()
    m.offset=(0,-1.632,-1.113)
    shade='blue' if west else 'cinnabar'
    hue='moon' if west else 'amber'
    m.box((0,3.319,-3.967),(12.079,7.994,7.843),'soot')
    m.box((0,10.761,-3.891),(12.066,6.99,7.582),shade)
    for x in (-5.692,-3.232,3.232,5.692):
        m.box((x,6.857,-.109),(.502,14.861,.793),'ashlar')
        m.box((x,.414,-.031),(.762,1.023,.863),'soot')
        m.box((x,1.011,.023),(.826,.237,.922),'stone')
        for h in (6.255,13.728):
            m.box((x,h,.066),(.782,.234,.988),'stone')
        fleche(m,x,14.228,-.21,.673,3.964,'slate',6)
    for s in (-1,1):
        for h in (.868,3.943,7.571,10.772):
            lancet(m,s*4.479,.002,h,.653,2.658,
                   hue if (h>4)==(s<0) else 'black',False)
            for k in (1,2):
                m.box((s*4.479,h+k*.798,.112),(1.389,.069,.154),'iron')
        for k in range(5):
            m.box((4.468*s,.192+1.425*k,-.007),(1.962,.083,.162),'lead')
    for h in (.304,.622,6.497,7.385,13.86):
        m.box((0,h,.046),(12.015,.256,.438),'ashlar')
        m.box((0,h+.173,.101),(12.111,.097,.518),'lead')
    # Dark arch and upper gallery held on cantilevered hammer beams.
    m.pane(0,.01,.217,2.329,3.218,5.792,'black')
    m.arch(0,-.116,2.328,3.218,5.792,[(0,.013,'iron'),(.017,.244,'rust'),
           (.163,.294,'iron'),(.211,.183,'soot'),(.384,.381,'stone'),(.518,.027,'ashlar')])
    for s in (-1,1):
        m.box((s*2.445,2.175,.267),(.282,4.479,.446),'iron')
        m.box((s*2.448,3.223,.188),(.622,.321,.582),'stone')
        m.box((s*2.538,4.816,.287),(.387,2.967,.539),'oak')
        m.span((s*2.551,4.211,.269),(s*2.542,6.412,1.784),.277,.322,'oak')
        m.span((s*2.586,6.314,.483),(s*2.539,5.581,1.283),.157,.179,'pitch')
        m.box((s*2.531,4.579,.303),(.485,.137,.622),'iron')
        m.box((s*2.532,6.294,.814),(.38,.41,2.228),'oak')
        m.box((s*2.524,6.294,1.843),(.423,.439,.163),'iron')
    m.box((0,6.461,.787),(6.021,.239,1.908),'boards')
    m.box((0,6.588,1.724),(6.337,.256,.234),'oak')
    for x in (-2.593,0,2.593):
        m.box((x,10.231,-.123),(.344,7.238,.828),'pitch')
    for s in (-1,1):
        lancet(m,s*1.323,.022,7.986,.852,5.141,hue)
        for h in (8.913,10.33):
            m.box((s*1.322,h,.198),(1.785,.086,.084),'iron')
    if west:
        # The oak hoist drum fills an entire loading arch.
        for s in (-1,1):
            m.box((s*1.082,1.978,.066),(2.124,3.538,.107),'door')
            for h in (.731,1.167,3.622):
                m.box((s*1.085,h,.121),(2.198,.121,.072),'iron')
            for x in (.184,1.979):
                m.box((s*x,2.063,.166),(.106,3.335,.065),'pitch')
            m.pipe((s*1.985,2.938,.109),(s*1.985,2.938,.387),.065,'gold',6)
            for h in (1.808,2.259,2.714):
                link(m,s*1.985,h,.273,.4 if h!=2.259 else 1.913,.167)
        hunt(m,0,3.38,.266,1.825,20)
        for i in range(-2,3):
            y=(7.583,8.361,7.883,7.892,8.433)[i+2]
            x=i*1.11
            h=y+1.021
            m.box((x,11.337,.69),(.18,.315,2.287),'oak')
            m.span((x,9.847,.239),(x,11.323,1.492),.147,.187,'oak')
            r=(11.418-h)/19.47
            for k in range(7):
                link(m,x,h+3*k*r,1.457,pi*.5*k+.139,r)
            bell(m,x,y,1.457,.473)
        m.box((0,11.544,1.456),(6.121,.294,.284),'pitch')
        for i in range(-6,7):
            m.box((i*.482,7.147,1.722),(.087,1.117,.089),'iron')
        m.box((0,7.605,1.724),(6.318,.181,.227),'ash')
        gable(m,11.924,7.68,14.123,6.633,shade,'slate')
        for s in (-1,1):
            m.span((5.477*s,14.173,.101),(0,20.388,.135),.211,.251,'pitch')
            m.span((s*2.498,14.211,.089),(0,17.549,.082),.152,.219,'pitch')
            lancet(m,s*.908,.036,14.671,.402,2.683,'black',False)
            m.box((s*2.591,15.683,.081),(.193,3.267,.192),'pitch')
        m.box((0,17.375,.135),(.248,6.766,.277),'oak')
        fleche(m,0,18.469,-2.163,1.046,8.933)
    else:
        for i in range(-4,5):
            x=.503*i
            h=2.042-.536*abs(x)
            m.box((x,1.821,.067),(.496,3.112,.089),'soot')
            m.box((x,.949+h*.5,.123),(.298,h,.047),'ember' if i%2 else 'red')
            m.box((x,.949,.193),(.489,.143,.237),'rust')
            m.box((x,.922+.54*h,.159),(.328,.107,.112),'iron')
        # A hammered iron anvil on a plaque over the nine draught vents.
        m.box((0,3.244,.143),(4.582,.289,.394),'iron')
        for s in (-1,1):
            m.span((s*.299,4.099,.213),(s*.887,3.564,.219),.167,.171,'gold')
            m.span((s*.423,3.957,.239),(s*1.146,4.419,.242),.091,.109,'rust')
        m.box((0,3.548,.196),(2.026,.178,.308),'gold')
        m.box((0,3.751,.164),(1.412,.306,.313),'rust')
        m.box((0,3.939,.091),(1.171,.284,.344),'gold')
        m.box((-.221,4.213,.132),(2.142,.403,.39),'gold')
        m.pipe((.529,4.257,.192),(1.684,4.416,.188),.332,'gold',6,tip=.042)
        m.box((-.241,4.481,.133),(2.164,.157,.394),'rust')
        for i in range(5):
            x=(i-2)*1.156
            m.box((x,6.867,.697),(.303,.967,1.881),'ashlar')
            m.box((x,7.367,.756),(.418,.122,2.021),'stone')
        for k in range(2):
            h=13.944+k*1.288
            m.box((0,h,-3.881),(12.089-k*.864,.917,7.743),'soot')
            m.box((0,h+.469,-3.817),(12.369-k*.864,.233,7.969),'stone')
    return m


def back_kiln():
    """Sand moulds for the bells and the failed castings left on their plinths."""
    m=Joiner()
    m.box((0,6.018,-6.219),(10.296,13.937,12.598),'soot')
    m.box((0,12.591,-5.976),(10.278,.322,12.628),'ashlar')
    for h in (.549,1.161,6.696):
        m.box((0,h,.104),(10.372,.367,.353),'ashlar')
        m.box((0,h+.206,.149),(10.422,.089,.42),'stone')
    for x in (-3.804,-1.354,1.354,3.804):
        lancet(m,x,.085,1.628,.915,4.317,'amber' if x<0 else 'red')
        lancet(m,x,.087,7.412,.692,4.638,'black' if x<0 else 'moon')
        for h in (2.12,3.25,4.216):
            m.box((x,h,.204),(1.888,.118,.139),'iron')
    for x in (-4.948,-2.566,0,2.566,4.948):
        m.box((x,6.555,.086),(.277,13.526,.521),'ashlar')
        m.box((x,5.461,.208),(.435,.281,.513),'lead')
        m.box((x,6.209,.208),(.442,.237,.598),'stone')
        m.box((x,6.471,.824),(.459,.421,1.976),'oak')
        m.box((x,6.468,1.832),(.504,.448,.149),'iron')
        m.span((x,4.521,.265),(x,6.51,1.66),.196,.248,'pitch')
    m.box((0,6.745,.904),(10.463,.253,1.946),'boards')
    for i in (-2,0,2):
        bell(m,i*1.306,6.916,1.04,.74 if i else .859)
    for i in range(-10,11):
        m.box((i*.492,7.316,1.886),(.059,.982,.067),'iron')
    m.box((0,7.734,1.893),(10.281,.109,.183),'lead')
    return m


def stair_end():
    """Rain-drenched steps continuing into the shadow beyond the player exit."""
    m=Joiner()
    for i in range(22):
        m.box((0,i*.177-.182,-.185-i*.37),(19.992,.372,.398),'ashlar')
        m.box((0,i*.177-.031,-.052-i*.37),(19.984,.078,.164),'stone')
    m.box((0,7.092,-8.627),(20.015,15.112,1.072),'soot')
    for s in (-1,1):
        m.box((s*2.913,5.637,-4.126),(.811,12.041,8.673),'soot')
        for i in range(3):
            z=-1.316-i*2.428
            m.box((s*2.548,5.687,z),(.491,12.053,.517),'ashlar')
            m.box((s*2.517,4.492,z),(.622,.312,.625),'stone')
            if s<0:
                continue
            m.arch(0,3.975,2.314,4.68,8.316,
                   [(0,z-.142,'ashlar'),(0,z+.148,'ashlar'),(.166,z+.223,'stone'),
                    (.491,z+.218,'ashlar'),(.521,z-.161,'soot')],8)
    m.box((0,9.031,-4.003),(5.329,.572,8.22),'soot')
    lancet(m,0,-8.018,3.961,1.251,4.953,'amber')
    return m
