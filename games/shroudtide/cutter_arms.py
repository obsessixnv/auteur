"""Forged wrecking knife, pressure lance, bracers and seagoing mitts."""

from math import sin, cos, pi, tau, exp
from cutter_shape import (CUT_X, CUT_Y, CUT_Z, CUT_FRONT,
                          cut_sum, cut_arc, cut_mul, cut_dir)


def cut_breaker(s):
    """The blade is sharp on the long belly. A hooked poll lifts ship nails."""
    # Distance along blade, cutting side, spine, and height of the fuller.
    spine = [
        (.119,-.048,.042,.024),(.146,-.047,.048,.023),
        (.163,-.043,.051,.022),(.185,-.049,.055,.022),
        (.249,-.052,.051,.021),(.273,-.039,.044,.020),
        (.284,-.055,.043,.020),(.374,-.055,.042,.019),
        (.388,-.051,.042,.019),(.392,-.054,.042,.019),
        (.401,-.052,.042,.019),(.411,-.055,.042,.019),
        (.532,-.059,.042,.018),(.675,-.063,.043,.018),
        (.762,-.067,.044,.017),(.79,-.062,.044,.017),
        (.796,-.068,.044,.017),(.926,-.08,.044,.016),
        (1.057,-.092,.047,.016),(1.116,-.098,.052,.016),
        (1.142,-.096,.057,.015),(1.146,-.093,.062,.015),
        (1.151,-.099,.071,.015),(1.177,-.101,.097,.015),
        (1.185,-.1,.101,.015),(1.19,-.1,.093,.015),
        (1.206,-.099,.066,.015),(1.218,-.098,.052,.015),
        (1.241,-.093,.045,.014),(1.252,-.091,.044,.014),
        (1.284,-.083,.062,.013),(1.316,-.072,.053,.012),
        (1.352,-.058,.039,.011),(1.39,-.038,.017,.007),
        (1.428,-.008,-.004,.0009),
    ]
    edges = []
    for side in (-1,1):
        strips = []
        for length,left,right,gauge in spine:
            width = right-left
            # The shallow recess over the spine widens just before the hook.
            profile = ((0,.04),(.028,.12),(.115,.47),(.362,.94),(.58,1.),
                       (.64,.77),(.745,.73),(.785,.963),(.942,.87),(1.,.51))
            strips.append([(left+fraction*width,side*gauge*height,-length)
                           for fraction,height in profile])
        edges.append(strips)
        for i, metal in enumerate(("honed","iron","iron","gun","iron",
                                   "depth","gun","gun","iron")):
            section = [r[i:i+2][::-side] for r in strips]
            s.grid(metal,section,smooth=False)
        # Riveted spine plates over the guard and an engraved water gauge.
        for start,end,offset in ((.172,.25,.026),(.315,.376,.023)):
            y = side*(.024 if start < .2 else .0194)
            x = offset
            s.shield("brass",(x,y,-(start+end)*.5),CUT_X,cut_mul(CUT_FRONT,side),
                     [(-.011,-.027),(.002,-.042),(.013,-.024),(.013,.029),
                      (-.004,.038),(-.012,.025)],.0024,border="lip")
            for z in (start+.012,end-.012):
                s.stud("gun",(x,y+side*.0027,-z),(0,side,0),.005,6)
        for i in range(13):
            z = .443+.0226*i
            x = -.015-(z-.443)*.016
            y = side*(.0181-.0044*(z-.44))
            size = .017 if i%4 == 0 else .008
            s.cord("brass" if i%4==0 else "iron",
                   [(x,y,-z),(x-size,y-side*.001,-z-.007)],.00135,4,caps=False)
        # A pale line reflected along the bevel breaks at old cuts.
        for start,end in ((2,4),(7,8),(10,13),(16,19),(23,29)):
            steel = [r[2] for r in strips[start:end+1]]
            s.cord("honed",steel,.0013,4,caps=False)
    for k in (0,-1):
        bands = [[a[k],b[k]] for a,b in zip(*edges)]
        if k == 0:
            bands = [r[::-1] for r in bands]
        s.grid("honed" if k==0 else "gun",bands,smooth=False)
    for end in (0,-1):
        a,b = edges[0][end],edges[1][end]
        s.grid("gun", [a,b] if not end else [b,a],smooth=False)
    # The heavy iron basket takes the blow when lifting a plank.
    s.cord(("gun","brass","gun","gun","lip","gun"),
           [(0,0,z) for z in (.177,.142,.133,.122,-.096,-.108,-.15)],
           [(.021,.017),(.031,.024),(.035,.026),(.024,.022),
            (.024,.022),(.038,.031),(.058,.034)],14)
    s.cord("tar",[(0,0,.127),(0,0,-.091)],(.024,.021),12)
    path = [(.0235*cos(i*.79),.021*sin(i*.79),-.087+i*.00223) for i in range(95)]
    s.cord("harness",path,.0075,6)
    for z in (-.091,-.08,.114,.125):
        s.hoop("brass",(0,0,z),(.028,0,0),(0,.025,0),.0035,16,5)
    s.cord(("iron","brass","gun","gun","gun","gun","brass","lip"),
           [(-.132,0,.113),(-.134,0,.088),(-.12,0,.022),(-.107,0,-.088),
            (-.08,0,-.108),(0,0,-.125),(.083,0,-.128),(.111,0,-.15),(.122,0,-.18)],
           [.006,.009,.012,.017,.019,.027,.014,.011,.003],9,smooth=False)
    for k in (-1,1):
        s.cord("gun",[(-.093,k*.007,-.103),(-.119,k*.039,-.054),(-.128,k*.044,.025),
                      (-.117,k*.033,.091),(-.052,k*.022,.136),(-.012,k*.017,.134)],
               [.009,.008,.007,.0065,.007,.009],7)
        s.cord("brass",[(-.113,k*.016,-.075),(-.13,k*.022,-.019),
                        (-.129,k*.018,.047),(-.113,k*.009,.091)],.0037,6)
        s.hoop("iron",(-.124,k*.022,-.018),(0,.015,0),(0,0,.031),.005,13,5)
        s.stud("lip",(-.082,k*.018,-.111),(0,k,0),.009)
        s.stud("lip",(.061,k*.022,-.127),(0,k,0),.008)
    s.shield("gun",(0,0,.164),CUT_X,CUT_Y,
             [(-.04,-.019),(-.016,-.032),(.019,-.026),(.036,-.006),
              (.039,.017),(-.016,.031),(-.039,.012)],.024,.28,"brass")
    s.hoop("brass",(0,0,.199),(.019,0,0),(0,0,.025),.006,13,6)
    s.cord("oxblood",[(0,0,.202),(-.011,.016,.221),(-.035,.021,.229),(-.045,.014,.242)],
           [.008,.008,.011,.002],6)


def cut_dart(s):
    """Origin on the tip. The head leaves the bell mouth down local minus Z."""
    s.cord(("honed","iron","gun","lip","gun","gun","brass","iron"),
           [(0,0,z) for z in (.0001,.061,.092,.127,.146,.164,.292,.307,.335)],
           [(.0004,.0005),(.019,.011),(.018,.012),(.011,.009),
            (.013,.013),(.009,.009),(.01,.01),(.012,.012),(.007,.007)],10)
    for sign in (-1,1):
        shape = [(.001,.012),(.026,.05),(.056,.136),(.019,.089),(.008,.099)]
        edge = [[(sign*x,0,z),(sign*(x*.641),sign*.006,z+.008)] for x,z in shape]
        s.grid("honed",edge,smooth=False,both=True)
        for side in (-1,1):
            s.triangle("iron",(0,0,0),(sign*.028,0,.063),(0,side*.014,.102),both=True)
            s.triangle("gun",(sign*.028,0,.063),(sign*.048,0,.117),(0,side*.014,.102),both=True)
        s.cord("brass",[(sign*.011,0,.054),(sign*.031,0,.082),(sign*.045,0,.116)],
               [.002,.0028,.001],6)
    for z in (.082,.095,.134):
        s.hoop("brass",(0,0,z),(.014,0,0),(0,.014,0),.0025,12,5)


def cut_launcher(s):
    """Left shell, pressure cylinder, oblique guide bracket and hollow ring muzzle."""
    # Elbow at zero. The wrist is .281 m below and the muzzle sits at
    # (-.093,-.428,-.023). Its X axis goes across the flukes.
    s.loft(("tar","harness","gun","gun","patina","gun","harness","tar"),
           [(-.301,.043,.046),(-.277,.06,.055),(-.258,.065,.059),
            (-.236,.058,.061),(-.168,.069,.076),(-.118,.078,.079),
            (-.052,.076,.073),(-.011,.065,.064),(.033,.048,.044)],18,power=.84)
    for y,r in ((-.255,.065),(-.126,.078),(-.057,.078)):
        s.loft(("lip","gun","brass"),
               [(y-.012,r-.002,r-.002),(y-.009,r+.007,r+.004),
                (y+.009,r+.007,r+.004),(y+.013,r,r)],16,smooth=False)
    x,z = -.093,-.023
    s.cord(("brass","gun","gun","brass","gun","iron","gun","brass","gun","lip"),
           [(x,y,z) for y in (.017,-.001,-.034,-.046,-.104,-.125,-.217,-.229,-.364,-.389,-.424)],
           [.021,.036,.04,.034,.034,.031,.033,.031,.029,.037,.039],14,caps=False)
    # A lit rim surrounds an actual dark bore.
    s.loft(("gun","brass","lip","iron","brass"),
           [(-.428,.034,.034,x,z),(-.424,.041,.041,x,z),(-.416,.041,.041,x,z),
            (-.408,.036,.036,x,z),(-.398,.037,.037,x,z),(-.391,.036,.036,x,z)],
           18,smooth=False,caps=False)
    inner = [[cut_arc(y,r,r,j*tau/18,x,z) for j in range(18)]
             for y,r in ((-.428,.034),(-.428,.022),(-.415,.019),(-.369,.019))]
    s.grid(("lip","gun","depth"),[r[::-1] for r in inner],closed=True,smooth=False)
    s.end("depth",inner[-1])
    for i in range(6):
        a = i*tau/6
        path = [cut_arc(y,r,r,a+.2*(y+.17),x,z) for y,r in
                ((-.393,.035),(-.357,.032),(-.244,.034),(-.194,.036),(-.114,.033),(-.071,.035))]
        s.cord("brass" if i%3==0 else "gun",path,[.005,.004,.004,.004,.004,.006],6)
    for y in (-.079,-.198,-.227,-.316,-.364):
        s.hoop("iron",(x,y,z),(.036,0,0),(0,0,.036),.0036,14,5)
    for side in (-1,1):
        for y in (-.226,-.093):
            s.cord("brass",[(.009,y,side*.063),(-.022,y+.01,side*.07),
                            (-.089,y+.01,z+side*.033),(x-.014,y,z+side*.032)],.009,6)
            s.stud("iron",(-.083,y+.01,z+side*.041),(0,0,side),.008)
        s.cord("iron",[(x,y,z+side*d) for y,d in
                       ((-.251,.028),(-.273,.041),(-.348,.042),(-.389,.026))],
               [.009,.007,.006,.003],6)
    # Leather-covered supply line, etched brass laces and an attachment cleat.
    s.cord("harness",[(-.016,.01,.062),(-.047,.007,.081),(-.096,-.061,.062),
                      (-.135,-.075,.012),(-.137,-.13,-.014)],.009,7)
    for i in range(7):
        y = -.053-.027*i
        s.stud("lip",(-.126,y,-.021),(-1,0,0),.0056,6)
    s.cord("gun",[(.019,-.032,-.066),(.013,-.097,-.086),
                  (-.018,-.19,-.073),(-.029,-.23,-.063)],.008,6)
    s.shield("gun",(-.052,-.15,.058),CUT_X,CUT_Y,
             [(-.031,-.059),(.027,-.091),(.052,-.014),(.044,.094),(-.016,.071),(-.048,.016)],
             .012,.14,"brass")


def cut_fist(s):
    """The right hand surrounds a 46 mm grip. Its wrist seats at .064,0,.042."""
    s.cord(("tar","harness","tar","harness"),
           [(.021,0,-.045),(.032,0,-.028),(.037,0,.012),(.044,0,.044),(.058,0,.054)],
           [(.017,.026),(.018,.034),(.019,.032),(.022,.032),(.021,.028)],12)
    s.oval("tar",(.066,0,.043),(.029,.039,.037),10,6)
    for k in range(4):
        z = -.044+.024*k
        q = .0118-.0007*max(0,k-1)
        tip = .005-.009*max(0,k-1)
        chain = [(.037,.022,z+.005),(.017,.036,z),(-.012,.037,z),
                 (-.033,.027,z+.002),(-.038,.004,z+.005),
                 (-.032,-.021,z+.006),(-.016,-.035,z+.005),(tip,-.032,z+.006)]
        s.cord(("harness","tar","tar","harness","tar","tar","harness"),chain,
               [q*1.17,q*1.24,q*1.22,q*1.16,q,q*.87,q*.96,q*.83],8)
        s.oval("harness",chain[-1],(q*.93,q*.83,q*.84),7,4)
        s.cord("gun",[(.018,.046,z),(-.011,.047,z),(-.034,.035,z+.002)],
               [(.006,.009),(.007,.011),(.005,.007)],6,hint=CUT_Y)
        s.stud("brass",(-.016,.052,z),(0,1,0),.0037,6)
        for x,y in ((-.041,.018),(-.045,-.007)):
            s.cord("tar",[(x,y,z-.004),(x-.002,y-.002,z+.006),(x,y,z+.014)],.0024,4,caps=False)
    s.cord(("tar","harness","tar","harness","tar"),
           [(.052,-.014,.021),(.045,-.031,-.018),(.021,-.043,-.043),
            (-.009,-.045,-.046),(-.024,-.042,-.032),(-.029,-.039,-.012)],
           [.022,.022,.019,.016,.015,.013],10)
    s.oval("tar",(-.028,-.039,-.01),(.013,.014,.014),8,5)
    s.shield("gun",(.035,.035,.01),CUT_Z,CUT_X,
             [(-.053,-.007),(-.046,-.024),(.032,-.024),(.047,.003),
              (.023,.033),(-.026,.018)],.006,.17,"brass")


def cut_left_glove(s):
    s.loft(("tar","harness","tar","tar","harness"),
           [(-.093,.025,.038,.006,0),(-.081,.031,.047,.004,0),
            (-.06,.029,.052,.002,0),(-.015,.028,.046),
            (.013,.035,.04),(.028,.036,.034)],14,power=.72)
    for k in range(4):
        z = -.034+.023*k
        y = -.133-.012*sin(k*1.31)-.004*(k==0)
        size = .012-.001*max(0,k-1)
        path = [(-.014,-.067,z),(-.017,-.09,z),(-.011,y+.025,z),
                (.002,y,z),(.029,y-.002,z),(.042,y+.017,z+.004),
                (.039,y+.032,z+.006)]
        s.cord(("tar","harness","tar","tar","harness","tar"),path,
               [size*1.31,size*1.18,size*1.13,size,size*.95,size*.93,size*.81],8)
        s.cord("gun",[(-.024,-.084,z),(-.025,y+.034,z),(-.018,y+.012,z)],
               [.007,.007,.006],6)
        s.stud("brass",(-.028,-.092,z),(-1,0,0),.0042,6)
    # The thumb bears on a pair of steel trigger bars.
    s.cord("iron",[(.026,-.112,.043),(.026,-.11,-.043),(.011,-.102,-.062),
                   (-.051,-.061,-.062),(-.088,-.028,-.037)],.0062,7)
    s.cord(("harness","tar","tar","harness","tar"),
           [(.007,-.021,-.026),(.027,-.035,-.045),(.043,-.053,-.056),
            (.056,-.071,-.042),(.053,-.084,-.021),(.049,-.092,-.008)],
           [.022,.022,.019,.014,.014,.012],9)
    s.oval("tar",(.049,-.092,-.008),(.012,.012,.013),8,5)


def cut_upper(s, side):
    # The close seams pucker against the lacquered band above the elbow.
    def gather(p,t,j):
        x,y,z = p
        d = (.003+.002*cos(j*.66))*sin(6*t+.6*j)+.0023*sin(11*t-.3*j)
        return x+d*sin(t), y+.007*sin(2*t+.45*j), z-d*cos(t)
    textile = "storm" if side < 0 else "seal"
    s.loft(("tar","gun","tar",textile,"harness",textile,textile,"seal",
            textile,textile,"seal","seal",textile,textile,"seal",textile,"seal"),
           [(-.359,.036,.037),(-.34,.056,.058),(-.295,.062,.068),
            (-.268,.065,.063),(-.246,.077,.081),(-.229,.068,.071),
            (-.217,.076,.084),(-.19,.079,.087),(-.18,.076,.085),
            (-.168,.082,.093),(-.162,.08,.092),(-.145,.077,.087),
            (-.131,.084,.093),(-.118,.086,.094),(-.108,.088,.09),
            (-.06,.099,.098),(.013,.087,.092),(.063,.054,.054)],24,cut=gather)
    s.loft(("brass","tar","harness","tar","brass"),
           [(-.236,.079,.083),(-.232,.081,.086),(-.218,.078,.086),
            (-.207,.084,.091),(-.194,.081,.089),(-.19,.079,.087)],17)
    for k in range(7):
        a = side*(.162+k*.463)
        cord = [cut_arc(y,w,d,a+.1*sin(i)) for i,(y,w,d) in enumerate((
                (-.204,.075,.08),(-.165,.083,.093),(-.112,.089,.092),(-.061,.093,.092)))]
        s.cord("tar",cord,.005,5)
        s.stud("brass" if k%2 else "iron",cut_arc(-.213,.081,.089,a),
               (sin(a),0,-cos(a)),.0047,6)
    # Elbow cup, notched under the return of the forearm.
    s.loft(("brass","gun","gun","iron"),
           [(-.358,.054,.054,0,.013),(-.344,.067,.067,0,.013),
            (-.318,.07,.069,0,.017),(-.292,.063,.059,0,.023),
            (-.282,.06,.056,0,.018)],15,angle=(.97,tau-.97),both=True)


def cut_pauldron(s, side):
    """The sail cushions one shoulder. A telescoped spaulder caps the other."""
    if side < 0:
        def cushion(p,t,j):
            x,y,z = p
            r = (.006*sin(7*t+.447*j)+.004*sin(11*t-.719*j)+.002*cos(19*t-1.071*j))
            return (x-.012+r*sin(t),
                    y-.177*x-.021*(1-j/12)*cos(3*t)+.004*sin(7*t-.8*j),
                    z-r*cos(t))
        cover = s.loft(("oxblood","madder","oxblood","oxblood",
                        "madder","madder","madder","oxblood",
                        "madder","madder","madder","oxblood"),
                       [(-.078,.103,.119),(-.069,.113,.124),(-.062,.116,.127),
                        (-.055,.111,.121),(-.046,.109,.119),(-.037,.117,.127),
                        (-.011,.124,.135),(.011,.122,.136),(.019,.117,.131),
                        (.033,.116,.128),(.071,.098,.114),(.093,.076,.088),
                        (.108,.054,.065)],48,cut=cushion)
        for k in (1,4,8):
            s.cord("oxblood",cover[k],.0035,6,turn=True,hint=CUT_Y)
        s.lacing("harness",cover[2],.0016)
        return
    # The lames below the cap are flared out along the upper arm. Each
    # forms one rolled plate returning under the previous one's rim.
    for index in range(3):
        y = -.145+.047*index
        w = .094+.009*index
        def scallop(p,t,j):
            x,h,z = p
            return (x+.023+.003*cos(9*t+.33*j),
                    h-.022*sin(t)-.011*cos(2*t)-.008*(1-j/8)*sin(5*t),
                    z-.002*sin(8*t-j*.17))
        band = s.loft(("gun","brass","gun","gun","gun","gun","iron","gun"),
                      [(y,w-.002,w+.004),(y+.004,w+.003,w+.009),
                       (y+.009,w+.005,w+.011),(y+.013,w+.003,w+.01),
                       (y+.021,w+.002,w+.009),(y+.048,w-.003,w+.009),
                       (y+.057,w-.006,w+.011),(y+.063,w-.012,w+.007),
                       (y+.073,w-.02,w+.001)],27,cut=scallop,
                      angle=(-.47,pi+.47),both=True)
        s.cord("gun",band[0],.003,5,hint=CUT_Y)
        for k in (4,9,15,20,24):
            p = band[4][k]
            s.stud("brass" if k%2 else "iron",p,(p[0]-.023,0,p[2]),.0051,8)
    # Raising the bowl over a stake leaves shallow radial flutes. A pair
    # of old blows have crushed the outside lip above the foremost rivet.
    def bill(p,t,j):
        x,y,z = p
        w = j/15
        crest = max(0,sin(t))
        curl = .021*cos(3*t)*(1-w)+.012*cos(2*t-.37)*(1-w)**2
        crease = .0032*cos(9*t)*crest+.0014*sin(13*t+w*4)
        hit = -.011*exp(-((t-.623)/.225)**2-((w-.305)/.146)**2)
        d = (crease+hit)*min(1,(1-w)*4)
        return (x+.018+d*sin(t),y+.173*x-curl+.002*cos(7*t),z-d*cos(t))
    bowl = s.loft(("gun","brass","brass","gun","gun","gun","gun","gun",
                   "gun","gun","gun","gun","gun","iron","gun"),
                  [(-.047,.106,.121),(-.043,.114,.13),(-.039,.119,.133),
                   (-.034,.122,.135),(-.029,.122,.135),(-.023,.12,.133),
                   (-.011,.12,.132),(.011,.119,.132),(.034,.118,.128),
                   (.056,.113,.126),(.074,.105,.119),(.087,.091,.109),
                   (.099,.076,.094),(.11,.057,.073),(.115,.031,.044),
                   (.118,.015,.022)],46,cut=bill)
    s.cord("iron",bowl[3],.0021,5,turn=True,hint=CUT_Y)
    # Creases with a broken bright ridge down the middle. They narrow to
    # nothing on top, so the cap reads as a single piece of beaten steel.
    for k in (25,29,33,36,40,44):
        rail = [row[k] for row in bowl[4:15]]
        v = (rail[0][0]-.018,0,rail[0][2])
        s.cord("iron" if k in (29,40) else "gun",rail,
               [.0013,.0026,.0041,.0046,.0051,.0043,.0036,.003,.002,.0016,.0008],6,
               hint=cut_dir(v))
        s.stud("brass",bowl[6][k],v,.0057,8)
    for k in (26,31,38,43,3,18):
        p = bowl[8][k]
        normal = cut_dir((p[0]-.018,.056,p[2]))
        s.stud("gun",p,normal,.012,10)
        s.stud("brass",cut_sum(p,normal,.005),normal,.007,9)
    for k in (25,27,42):
        nick = []
        for j in range(7):
            a = 4+j
            start = bowl[a][k]
            stop = bowl[a][k+1]
            point = cut_sum(start,cut_sum(stop,start,-1),.116*j+.04*sin(.8*j))
            nick.append(cut_sum(point,cut_dir((point[0]-.018,.06,point[2])),.0003))
        s.cord("iron",nick,[.0007,.001,.0012,.0012,.001,.0007,.0004],4,caps=False)


def cut_guard(s):
    """Open right vambrace with a hardened ridge over the outside bone."""
    s.loft(("tar","harness","tar","tar","harness","tar","seal"),
           [(-.315,.035,.034),(-.275,.053,.054),(-.257,.059,.055),
            (-.181,.065,.06),(-.121,.072,.077),(-.056,.063,.073),
            (.001,.061,.061),(.035,.046,.048)],16)
    def flare(p,t,j):
        return p[0]+.004,p[1]-.023*cos(t*2)*(j/5),p[2]
    s.loft(("brass","gun","iron","gun","iron","brass"),
           [(-.271,.056,.066),(-.263,.059,.069),(-.244,.059,.066),
            (-.158,.071,.074),(-.091,.08,.079),(-.044,.073,.073),
            (-.039,.069,.069)],24,cut=flare,angle=(-.43,pi+.61),both=True)
    for k in range(4):
        a = .35+.816*k
        s.cord("gun",[cut_arc(y,r+.004,r+.006,a) for y,r in
                      ((-.261,.058),(-.233,.061),(-.089,.08),(-.057,.078))],
               [.003,.005,.006,.003],6)
    for y,r in ((-.224,.066),(-.094,.079)):
        s.loft(("brass","tar","brass"),
               [(y-.012,r,r),(y-.009,r+.005,r+.003),(y+.009,r+.005,r+.003),(y+.013,r,r)],
               17)
        s.shield("brass",(r+.004,y,-.023),CUT_Z,CUT_Y,
                 [(-.017,-.012),(.017,-.012),(.021,.006),(.016,.012),(-.017,.012)],
                 .004,border="lip")
        s.stud("iron",(r+.009,y,-.023),CUT_X,.006)
