"""Weighted sea boots, belt stores and storm leathers."""

from math import sin, cos, pi
from cutter_shape import CUT_X, CUT_Y, CUT_Z, CUT_FRONT, cut_sum, cut_arc


def cut_gear(s):
    """Double belt worn high on the hip, with a deck hook and a split ring."""
    s.loft(("seal","tar","storm","seal","tar","tar","storm","harness"),
           [(-.127,.106,.078),(-.097,.143,.112),(-.067,.169,.123),
            (-.033,.179,.137),(.021,.182,.13),(.044,.173,.129),
            (.076,.18,.13),(.108,.177,.129),(.138,.166,.12)],22,power=.87)
    def angle(p,t,j):
        return p[0],p[1]+.014*sin(t-.76),p[2]
    s.loft(("tar","oak","harness","tar","harness","oak","tar"),
           [(.021,.181,.136),(.026,.191,.144),(.035,.192,.144),
            (.044,.19,.143),(.081,.188,.144),(.089,.188,.143),
            (.099,.185,.142),(.106,.182,.14)],
           28,power=.84,cut=angle)
    # Narrow second strap with the opposite drop.
    def drop(p,t,j):
        return p[0],p[1]-.036*sin(t-.37),p[2]
    s.loft(("gun","tar","oak"),[(.012,.192,.147),(.018,.2,.153),
           (.038,.198,.151),(.043,.195,.149)],25,power=.91,cut=drop)
    for i in range(-10,11):
        t = i*.291
        v = (sin(t),0,-cos(t))
        centre = angle(cut_arc(.064,.196,.146,t),t,0)
        if i%3==1:
            s.cord("tar",[cut_sum(centre,CUT_Y,b) for b in (-.049,-.031,.029,.045)],
                   [(.009,.007),(.013,.009),(.012,.009),(.009,.008)],6,hint=(cos(t),0,sin(t)))
            s.stud("brass",cut_sum(centre,v,.008),v,.006,7)
        else:
            s.stud("gun" if i%3 else "brass",centre,v,.005)
    # Octagonal locking dog. A centre tongue catches both belts.
    s.shield("gun",(.039,.049,-.151),(-1,0,0),CUT_Y,
             [(-.053,-.023),(-.042,-.036),(.031,-.04),(.055,-.022),
              (.056,.019),(.043,.036),(-.036,.039),(-.052,.028)],.014,.23,"brass")
    s.hoop("brass",(.034,.051,-.169),(.027,0,0),(0,.028,0),.0056,12,6)
    s.cord("iron",[(.025,.082,-.174),(.037,.045,-.181),(.044,.017,-.169)],
           [.006,.009,.005],7)
    for i in (-1,1):
        s.stud("lip",(.039+i*.043,.054,-.168),CUT_FRONT,.005)
    for j in range(3):
        t = -.048*j
        s.hoop("gun" if j%2 else "brass",(-.109+t*.27,.008+t*.5,-.137),
               (.022,.002,0),(.002,.026,.004),.0042,14,6)
    s.cord("tar",[(-.119,.065,-.123),(-.135,.018,-.133),
                  (-.128,-.012,-.145),(-.11,-.016,-.14)],.0072,6)
    # Buckled back straps protect the webbing when a rope bears on it.
    for i in range(4):
        x = -.081+i*.048
        s.shield("harness",(x,.059,.146),CUT_X,CUT_Y,
                 [(-.018,-.038),(.018,-.038),(.021,.043),(-.017,.043)],.007,.15,"tar")
        s.stud("brass",(x,.074,.156),CUT_Z,.004)


def cut_scrip(s):
    """Flapped log pouch and a short marlinspike in a leather loop."""
    def settle(p,t,j):
        return p[0]+.013*sin(j*.7),p[1]+.005*sin(t+.57),p[2]
    s.loft(("tar","oak","harness","harness","tar","harness","tar"),
           [(-.176,.059,.024),(-.167,.078,.033),(-.154,.093,.041),
            (-.128,.099,.042),(-.071,.098,.047),(-.019,.087,.038),
            (-.009,.078,.034),(.007,.071,.02)],18,power=.43,cut=settle)
    s.grid("harness",[[(-w,y,z),(0,y-.014,z+.007),(w,y+.006,z)]
                      for y,w,z in ((.009,.084,.013),(-.021,.096,.043),
                                  (-.043,.098,.05),(-.098,.089,.055))],both=True)
    s.cord("tar",[(-.089,-.098,.056),(0,-.111,.062),(.09,-.092,.054)],.005,6)
    for i in (-1,1):
        x = i*.053
        s.cord("tar",[(x,.018,.02),(x,-.037,.058),(x,-.087,.064),
                      (x,-.124,.059),(x,-.144,.053)],(.014,.004),7)
        s.hoop("brass",(x,-.097,.071),(.016,0,0),(0,.014,0),.0035,9,5)
        s.stud("iron",(x,-.125,.066),CUT_Z,.005)
    s.cord(("brass","gun","gun","oak","gun","iron"),
           [(.092+.001*j,y,.044-.002*j) for j,y in enumerate((.063,.055,.048,.009,
                                                              -.033,-.074,-.163))],
           [.008,.013,.012,.013,.011,.01,.003],8)
    for i in (0,1):
        s.hoop("tar",(.098,-.059-.026*i,.038),(.015,0,0),(0,0,.017),.006,9,6)


def cut_flask(s):
    """Corked, salt-glass flask in its brazed cage. Origin at the palm."""
    s.loft(("tar","brass","patina","patina","patina","brass","gun","brass","oak"),
           [(-.096,.034,.033),(-.088,.051,.041),(-.079,.054,.044),
            (-.04,.057,.044),(.023,.055,.041),(.054,.049,.039),
            (.077,.024,.021),(.106,.019,.018),(.113,.023,.021),(.129,.017,.016)],
           18)
    for t in (0,pi*.5,pi,pi*1.5):
        path = [cut_arc(y,w,d,t+y*.39) for y,w,d in
                ((-.083,.055,.044),(-.058,.061,.047),(.041,.056,.046),
                 (.061,.048,.037),(.088,.022,.021))]
        s.cord("brass",path,.0038,6)
    for y in (-.058,.031):
        s.hoop("gun",(0,y,0),(.058,0,0),(0,0,.046),.006,16,6)
    s.hoop("iron",(0,.11,0),(.023,0,0),(0,0,.023),.0035,16,6)
    s.cord("tar",[(-.014,.106,.005),(-.037,.099,.019),(-.046,.077,.022),
                  (-.051,.045,.02)],.0055,6)


def cut_thigh(s, side):
    """Padded breeches, inner gusset and riveted protection over the knee."""
    def gather(p,t,j):
        x,y,z = p
        r = .0064*cos(6*t+.91*j)*sin(j*.88)+.0032*cos(11*t-1.11*j)
        return x+r*sin(t), y+.014*cos(2*t+.45*j), z-r*cos(t)
    s.loft(("tar","tar","seal","seal","storm","seal","seal","seal",
            "storm","seal","seal","storm","seal"),
           [(-.473,.051,.056),(-.435,.072,.077),(-.406,.066,.071),
            (-.378,.061,.069),(-.354,.074,.078),(-.341,.069,.077),
            (-.293,.084,.085),(-.261,.079,.081),(-.224,.09,.093),
            (-.162,.094,.101),(-.116,.104,.107),(-.099,.097,.099),
            (-.047,.098,.114),(.029,.086,.093)],19,cut=gather)
    # Narrow leather gusset, with inlaid lines away from the backs of the knees.
    for start,r in ((-.335,.084),(-.202,.098)):
        def bias(p,t,j):
            return p[0],p[1]-.015*side*sin(t),p[2]
        s.loft(("tar","harness","tar"),
               [(start-.015,r-.004,r+.003),(start-.009,r,r+.005),
                (start+.012,r,r+.005),(start+.016,r-.003,r+.004)],
               16,cut=bias)
        s.stud("brass",(side*r,start-.014,-.006),(side,0,0),.007)
    for a in (.37,1.34):
        s.cord("tar",[cut_arc(y,r,d,a*side+.093*cos(j)) for j,(y,r,d) in enumerate((
                (-.34,.08,.08),(-.274,.079,.087),(-.193,.094,.1),
                (-.126,.102,.113),(-.049,.101,.117)))],.0042,5)
    def fold(p,t,j):
        x,y,z = p
        return x,y-.019*cos(t*2)*(j-2)/2,z-.007
    rim = s.loft(("brass","gun","gun","iron","gun","brass"),
                 [(-.482,.059,.091),(-.475,.072,.097),(-.446,.08,.101),
                  (-.412,.083,.101),(-.392,.079,.087),(-.369,.077,.084),
                  (-.359,.072,.081)],15,cut=fold,angle=(-1.52,1.52),
                 both=True,smooth=False)
    s.cord("gun",rim[-1],.0054,6)
    s.cord("iron",[(0,-.476,-.092),(0,-.428,-.109),(0,-.382,-.098)],.0051,6)
    for k in (1,14):
        s.stud("brass",rim[3][k],(k-7,0,-1),.0068)


def cut_shank(s, side):
    """Laced boot shaft. The ankle is .428 m down from the knee socket."""
    def pull(p,t,j):
        x,y,z = p
        d = .004*cos(6*t+.72*j)+.003*sin(4*t-j)
        return x+d*sin(t),y+.008*cos(3*t-.41*j),z-d*cos(t)
    s.loft(("tar","harness","tar","tar","tar","harness","tar","tar","harness",
            "harness","tar","harness","tar"),
           [(-.467,.045,.048),(-.433,.061,.066),(-.397,.062,.06),
            (-.382,.052,.059),(-.368,.065,.069),(-.35,.067,.07),
            (-.329,.053,.062),(-.262,.063,.071),(-.185,.071,.083,0,.006),
            (-.144,.074,.084,0,.009),(-.119,.074,.079,0,.007),
            (-.054,.067,.069),(-.023,.06,.062),(.028,.052,.051)],
           17,cut=pull)
    s.loft(("gun","brass","gun","gun","iron","gun"),
           [(-.374,.065,.075),(-.366,.069,.078),(-.343,.064,.071),
            (-.287,.064,.074),(-.178,.076,.083),(-.117,.079,.085),
            (-.103,.078,.08)],15,angle=(-.82,1.22),both=True,smooth=False)
    for k,(y,w,d) in enumerate(((-.34,.068,.074),(-.145,.079,.086),(-.088,.076,.082))):
        s.loft(("tar","harness","tar"),
               [(y-.013,w,d),(y-.008,w+.005,d+.005),
                (y+.009,w+.005,d+.005),(y+.013,w,d)],16)
        p = (side*(w+.006),y,-.014)
        s.hoop("brass",p,(0,.014,0),(0,0,.019),.0035,10,5)
        s.stud("brass",(side*(w+.004),y,.017),(side,0,0),.0065,6)
    for j in range(6):
        y = -.17-.028*j
        d = .081-.002*j
        for sign in (-1,1):
            p = (sign*.021,y,-d)
            s.stud("brass",p,CUT_FRONT,.0047,6)
            s.cord("hemp",[p,(0,y-.013,-d-.008),(-.021*sign,y-.027,-d+.002)],.0024,4,caps=False)
    s.loft(("oak","tar","tar"),[(-.075,.069,.079),(-.067,.077,.081),
           (-.038,.077,.083),(-.02,.067,.068)],16)


def cut_foot(s, toe):
    """Two overlapping lasts hinge beneath the ball of the foot."""
    if toe:
        rows = [(-.098,.055,.064,0,-.143),(-.092,.066,.071,0,-.142),
                (-.077,.071,.074,0,-.142),(-.071,.071,.074,0,-.142),
                (-.064,.066,.072,0,-.143),(-.05,.068,.069,0,-.141),
                (-.023,.063,.066,0,-.132),(-.008,.052,.05,0,-.119),
                (.002,.039,.034,0,-.11)]
        cloth = ("depth","tar","harness","gun","tar","gun","gun","tar")
    else:
        rows = [(-.098,.052,.074,0,-.005),(-.091,.058,.082,0,-.004),
                (-.079,.062,.093,0,-.011),(-.072,.063,.095,0,-.011),
                (-.063,.061,.094,0,-.013),(-.046,.062,.095,0,-.017),
                (-.028,.06,.093,0,-.02),(.001,.061,.089,0,-.019),
                (.033,.056,.074,0,-.009),(.071,.058,.063),(.088,.052,.057)]
        cloth = ("depth","tar","tar","harness","tar","harness","tar","tar","tar","harness")
    rings = s.loft(cloth,rows,18,power=.71)
    s.cord("oak",rings[3],.0032,5,turn=True,hint=CUT_Y)
    if toe:
        for i in (0,1):
            pts = [cut_arc(y,w,d,t,0,-.142) for y,w,d in ((-.042,.068,.071),)
                   for t in (-1.38,-1.03,-.57,0,.57,1.03,1.38)]
            pts = [(x,y+i*.013,z+i*.014) for x,y,z in pts]
            s.cord("gun" if i else "iron",pts,.0036,5)
        for side in (-1,1):
            s.stud("brass",(.065*side,-.053,-.152),(side,0,0),.0046,6)
    else:
        s.hoop("gun",(0,.026,-.011),(.061,0,0),(0,0,.077),.009,15,7)
        for i in (-1,1):
            s.cord("harness",[(i*.053,.052,.025),(i*.065,.026,.019),
                             (i*.058,.002,-.059),(i*.048,-.022,-.096)],.009,6)
        for k in range(4):
            y = .043-.014*k
            z = -.067-.01*k
            s.cord("hemp",[(-.039,y-.006,z),(0,y+.004,z-.012),
                           (.039,y-.006,z)],.0033,5)
    # Flush hobnails and separate tread blocks at the toe and heel.
    for j in range(3):
        for i in (-1,1):
            p = (i*.031,-.098,(-.169 if toe else -.039)+.032*j)
            s.stud("iron" if j==0 else "tar",p,(0,-1,0),.005,6)


def cut_flap(s, side):
    """Split coat-skirt, open at both the knee and the fork."""
    rows = []
    for j in range(9):
        u = j/8
        row = []
        for i in range(15):
            t = i/14
            a = side*(.49+t*2.365-.079*u)
            d = .104+.044*u+.006*sin(13*t+u*5)+.004*sin(33*t-u*3)
            x = sin(a)*d
            y = -.006-u*(.278+.053*sin(t*pi)+.031*sin(t*4.2))
            z = -cos(a)*(d+.039)
            row.append((x,y,z))
        rows.append(row)
    s.grid(("tar","seal","storm","storm","storm","seal","harness","tar"),rows,both=True)
    for k in (0,14):
        s.cord("tar",[r[k] for r in rows],.0055,6)
    s.cord("harness",rows[-1],.0046,5)
    s.cord("tar",[r[9]for r in rows],.004,6)
    for j in (2,6):
        p = rows[j][7]
        s.stud("brass",p,(side,0,0),.0045)
