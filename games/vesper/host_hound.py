"""An ossuary hound wearing the wax seals of a long-dead hunting order."""
from math import cos, pi, sin, tau
from random import Random

from host_art import add, bezier, path
from host_hound_form import Hound, patch
from host_hound_skin import paint
from host_hound_muzzle import skull
from host_hound_limb import legs


def chest():
    g=Hound()
    rng=Random(23571)
    # The tucked-up waist passes beneath the moving pelvis. The sternum
    # hangs lower than the tips of the elbows at a standing rest.
    def flank(p,a,j):
        x,y,z=p
        twist=sin(a*5.13+j*.664)
        crease=.003*cos(9*a+.772*j)+.002*twist
        return x*(1-.081*max(0,-cos(a)))+crease*sin(a),y+crease*cos(a),z+.003*twist
    g.barrel([(-.482,.059,.079,.089),(-.425,.033,.116,.151),(-.368,-.01,.14,.212),
              (-.309,-.022,.151,.232),(-.251,-.033,.157,.246),(-.193,-.031,.163,.231),
              (-.136,-.028,.168,.218),(-.078,-.012,.154,.193),(-.021,.013,.147,.175),
              (.038,.038,.135,.149),(.096,.057,.118,.123),(.151,.073,.102,.107),
              (.208,.079,.092,.093),(.266,.073,.086,.084),(.318,.065,.076,.071),
              (.376,.048,.067,.063),(.425,.039,.043,.046)],"chest",30,flank)
    g.sweep([(0,.089,-.409),(0,.164,-.314),(0,.185,-.211),(0,.193,-.09),
             (0,.176,.065),(0,.153,.161),(0,.125,.253),(0,.093,.379)],
            [.105,.092,.087,.078,.073,.071,.061,.038],
            [.064,.054,.041,.039,.044,.042,.044,.033],"pelt",15,(1,0,0))
    g.sweep([(0,-.153,-.397),(0,-.226,-.311),(0,-.262,-.248),(0,-.241,-.158),
             (0,-.211,-.074),(0,-.175,.013),(0,-.083,.112),(0,.031,.243)],
            [.052,.061,.054,.041,.038,.032,.029,.031],
            [.049,.043,.038,.034,.027,.02,.026,.023],"sinew",12,(1,0,0))
    g.sweep([(0,-.153,-.407),(0,-.228,-.328),(0,-.258,-.251),(0,-.243,-.166),
             (0,-.215,-.078),(0,-.189,.002),(0,-.147,.084),
             (0,-.104,.161),(0,-.062,.232),(0,.018,.337)],
            [.033,.036,.038,.032,.029,.026,.03,.021,.017,.007],
            [.024,.036,.041,.039,.036,.032,.031,.023,.019,.013],
            "pelt",10,(1,0,0))
    # Root, dorsal ridge, extent of the rib and lateral reach. The last
    # floating pair lies almost horizontal at the turn of the flank.
    ribs=[(-.321,.174,-.234,.169),(-.259,.201,-.262,.18),(-.195,.214,-.246,.192),
          (-.13,.221,-.221,.199),(-.064,.213,-.192,.191),(.002,.204,-.148,.174),
          (.068,.191,-.102,.157),(.134,.179,-.046,.137),(.201,.165,.003,.111),
          (.264,.143,.067,.093)]
    clips=[]
    for i,(z,top,low,w) in enumerate(ribs):
        g.orb((0,top-.004,z),(.054,.039,.042),patch("bone",i,.522,.63),9,5)
        height=(.061,.106,.134,.152,.093,.119,.086,.073,.047,.061)[i]
        offset=.063+.018*sin(i)+.026*(i/9)
        spur=[(0,top-.018,z),(.005*sin(i),top+.22*height,z+.004),
              (.011*cos(i),top+.47*height,z+.017),(.016*cos(i),top+.761*height,z+.037),
              (.014*cos(i),top+.933*height,z+offset-.016),(.011*sin(i),top+height,z+offset)]
        tip=.009 if i in (0,4,8) else .002
        g.sweep(spur,[.032,.024,.018,.016,.009,tip],[.034,.029,.024,.019,.011,tip],
                patch("ivory" if i%3 else "bone",i),8,(1,0,0))
        for s in (-1,1):
            # Costal cartilage under the breastbone and a chipped plane
            # where the last two ribs broke away from the ligament.
            joint=.021-.00079*i
            broken=(i,s) in ((4,-1),(7,1),(8,-1),(9,1))
            end=.674+rng.uniform(-.041,.083) if broken else 1
            arc=[]
            widths=[]
            depths=[]
            for j in range(14):
                t=end*j/13
                a=t*pi
                x=.022+(w-.022)*sin(a)**.723+.01*sin(2*a)
                y=top-(top-low)*(.5-.5*cos(a))-.006*sin(4*a+i)-.012*t
                back=(.027+.011*i)*t**1.721-.029*sin(1.831*a)+.014*sin(3*a)
                arc.append((s*x,y,z+back+.004*sin(a+i*.741)))
                growth=1+.088*sin(4*a+i*1.61)+.043*rng.uniform(-1,1)
                widths.append(joint*growth*(1.71-.617*sin(a)-.86*t+.62*t*sin(a)))
                depths.append(joint*growth*(1.51-.471*sin(a)-.952*t+.39*t*sin(a)))
            mat="ivory" if i in (1,3,6,7) else "bone"
            def shaft(p,a,j):
                x,y,q=p
                split=.012*(1+sin(5*a+.4*i)) if broken and j==13 else 0
                return x+s*(.00131*cos(3*a+j*.61)+split),y+split,q-.002*sin(4*a+i)
            g.sweep(arc,widths,depths,patch(mat,3*i+s,.583,.971),10,warp=shaft)
            g.sweep(arc[:4],[.029,.026,.023,.009],[.034,.035,.021,.011],
                    patch("bone",i),6)
            if i>=3:
                # A resorbed groove and a surviving pale edge on each arch.
                lip=[(x+s*depths[j]*.812,y+.003,b+widths[j]*.376)
                     for j,(x,y,b) in enumerate(arc) if 4<=j<=9]
                g.thread(lip,[.0034,.0046,.0051,.0042,.0038,.0012],patch("ivory",i),5)
            if i in (0,2,6,9) or (s<0 and i in (3,5)):
                j=4 if i<6 else 3
                g.sweep(arc[j:j+2],[x*1.147 for x in widths[j:j+2]],
                        [x*1.147 for x in depths[j:j+2]],"brass",10)
                if s<0 and i in (3,5):
                    point=add(arc[j],(-.024,.003,.001))
                    g.orb(point,(.01,.012,.011),"gold",7,4)
                    clips.append(point)
            if broken:
                # A splinter, still caught in a dull strand of sinew.
                tip=arc[-1]
                g.thread([arc[-2],tip,add(tip,(-s*.013,-.024,.006))],
                         [.009,.007,.001],patch("bone",i),6)
                g.thread([add(arc[-2],(-s*.004,0,.002)),
                          add(tip,(-s*.009,-.007,.009)),add(tip,(-s*.042,-.031,.051))],
                         [.008,.006,.003],"tendon",5)
            if i<9:
                for k in range(3):
                    a=rng.uniform(-.063,.014)
                    p=(s*(.035+.013*k),top+.003+a*.23,z-.017+.017*k)
                    g.lock(p,(s*.014,.031+a*.17,.025),
                           (s*.034,.023+a*.4,.106+.036*k+a),.014,.009,
                           patch("ash" if (i+k)%5==0 else "pelt",i*3+k,.061,.332))
    # The left fourth arch has broken below the wire. The two
    # surviving eyelets keep this fragment of chain under tension.
    start,end=clips
    g.chain(bezier(start,add(start,(-.031,-.059,.024)),
                   add(end,(-.024,-.062,-.074)),end,7),.0025)
    for s in (-1,1):
        # The broad scapula slides into the rotating shoulder head.
        blade=[(.047*s,.196,-.139),(.088*s,.205,-.161),(.127*s,.188,-.196),
               (.167*s,.142,-.234),(.19*s,.099,-.268),(.181*s,.056,-.311)]
        g.sweep(blade,[.051,.105,.106,.091,.069,.032],[.019,.025,.026,.032,.023,.018],
                patch("bone",s,.831,.911),12)
        spine=[(x+s*.017,y+.018,z+.009)for x,y,z in blade]
        g.sweep(spine,[.009,.013,.017,.021,.016,.009],[.009,.016,.014,.017,.014,.008],
                patch("ivory",s),7)
        g.thread([(s*.083,.216,-.131),(s*.142,.199,-.132),(s*.188,.111,-.194),
                  (s*.211,-.005,-.253)],[.01,.012,.017,.009],"tendon",6)
        g.sweep([(s*.107,.103,-.336),(s*.185,.017,-.281),(s*.178,-.121,-.21),
                 (s*.111,-.186,-.094),(s*.053,-.129,.047),(s*.054,-.032,.162)],
                [.036,.031,.028,.021,.019,.016],[.021,.017,.022,.019,.014,.012],"sinew",8)
        fascia=bezier((s*.178,.027,-.233),(s*.209,-.178,-.121),
                      (s*.081,-.171,.047),(s*.087,.052,.281),13)
        g.sweep(fascia,[.023-.0009*k for k in range(14)],
                [.013-.0006*k for k in range(14)],"sinew",7,(1,0,0))
        g.thread([(s*.125,.074,-.39),(s*.153,-.087,-.326),(s*.092,-.198,-.23),
                  (s*.041,-.242,-.173),(s*.037,-.211,-.074),(s*.047,-.176,.007),
                  (s*.06,-.143,.087),(s*.052,-.093,.165),(s*.059,-.039,.247),
                  (s*.072,.024,.361)],[.018,.021,.019,.016,.016,.014,.017,.016,.013,.007],
                 patch("tendon",s,.716,.98),7)
        for k in range(7):
            p=(s*(.038-.002*k),-.212+.016*k,-.121+.028*k)
            g.lock(p,(s*.004,-.027,.023),(s*.013,-.041,.084+.039*rng.random()),
                   .025,.014,patch("pelt",k,.093,.41))
    g.save("ribs","Ten paired rib arches, articulated shoulder sockets and a hackled lumbar spine")


def hind():
    g=Hound()
    rng=Random(917453)
    def waist(p,a,i):
        x,y,z=p
        return x*(1+.082*cos(3*a+.572*i)),y+.004*cos(6*a-1.42*i),z
    g.barrel([(-.249,.063,.071,.054),(-.196,.067,.087,.075),(-.149,.058,.096,.091),
              (-.102,.053,.118,.11),(-.061,.046,.138,.133),(-.024,.037,.157,.143),
              (.019,.031,.169,.138),(.047,.031,.167,.129),(.081,.022,.147,.12),
              (.119,.023,.119,.099),(.162,.037,.088,.071),(.191,.048,.055,.046)],
             "pelt",23,waist)
    for s in (-1,1):
        curve=[(s*.022,.121,-.213),(s*.051,.148,-.138),(s*.095,.167,-.071),
               (s*.135,.15,-.019),(s*.149,.112,.031),(s*.137,.071,.088),(s*.052,.071,.148)]
        g.sweep(curve,[.011,.022,.028,.041,.042,.038,.017],
                [.017,.034,.044,.047,.034,.029,.016],patch("bone",s,.79,.87),10,(1,0,0))
        g.thread([(s*.051,.158,-.124),(s*.103,.187,-.068),(s*.134,.176,-.022),
                  (s*.161,.135,.032),(s*.157,.079,.079)],
                 [.009,.015,.017,.013,.007],"ivory",7)
        g.sweep([(s*.073,.061,-.149),(s*.146,.071,-.084),(s*.171,.014,-.018),
                 (s*.163,-.049,.074),(s*.093,-.041,.124),(s*.029,.028,.167)],
                [.023,.037,.041,.043,.028,.016],[.016,.031,.039,.043,.043,.015],
                patch("sinew",s,.729),8,(0,1,0))
        for k in range(11):
            a=k/10
            p=(s*(.061+.047*sin(pi*a)),.126-.161*a,.045+.059*a)
            g.lock(p,(s*.024,.004-.021*a,.039),
                   (s*(.033+.032*rng.random()),.012-.088*a,.081+.059*rng.random()),
                   .039-.018*a,.02,patch("pelt" if k%4 else "ash",k,.114,.37),(0,1,0))
    for i in range(5):
        h=.176-.032*((i-1)/2)**2
        z=-.121+.059*i
        g.orb((0,h,z),(.041,.032,.042),patch("bone",i),8,4)
        g.thread([(0,h,z),(0,h+.033,z+.019),(0,h+.047,z+.059)],
                 [.019,.014,.003],patch("ivory",i),6)
    g.save("pelvis","Sweeping iliac crests with a dark ruff over the hip joint")

    for tip in (False,True):
        g=Hound()
        def arc(u):
            return 0,.031*u*u+(-.017 if tip else .012)*sin(pi*u),.313*u
        thick=.047 if not tip else .029
        g.thread(path(10,arc),[thick*(1-.491*i/10) for i in range(11)],"pelt",9)
        for k in range(6):
            a=(k+.07)/6
            r=thick*(1.02-.467*a)
            p=arc(a)
            col=patch("bone" if k%3 else "ivory",k,.47,.354)
            g.orb(add(p,(0,.24*r,0)),(.982*r,r,.034),col,8,5)
            for s in (-1,1):
                length=.053+.037*rng.random() if k<5 else .049
                u=rng.uniform(-.6,.15)
                g.lock(add(p,(s*r*.619,.113*r,.004)),(s*.015,-.007,.019),
                       (s*(.011+.008*rng.random()),r*u,length),
                       r*.681,r*.357,patch("pelt",k,.146,.421),(0,1,0))
            if not tip:
                length=min(.102-.027*rng.random(),.313-p[2])
                g.lock(add(p,(0,-.68*r,.004)),(.003,-.014,length*.31),
                       (.011*sin(k),-.019+.006*cos(k),length),
                       r*.681,r*.31,patch("ash" if k==1 else "pelt",k,.092,.441))
        if tip:
            end=arc(1)
            g.orb(end,(.021,.023,.029),"brass",9,5)
            g.barrel([(.259,.023,.013,.013),(.265,.023,.021,.022),
                      (.287,.028,.023,.023),(.291,.029,.023,.023),
                      (.309,.031,.023,.023),(.323,.033,.021,.02),
                      (.339,.034,.013,.012),(.356,.037,.003,.004)],
                     ["brass","seal","gold","brass","gold","brass","gold"],10)
        g.save("switch" if tip else "tail","A tapering cord of vertebrae under narrow hackles")


def collar():
    g=Hound()
    rng=Random(35312)
    def mane(p,a,i):
        x,y,z=p
        ridge=.006*sin(11*a+i*.854)+.005*cos(7*a+.322*i)
        return x+ridge*sin(a),y+ridge*cos(a),z
    g.barrel([(-.209,.027,.077,.081),(-.182,.031,.103,.106),(-.159,.032,.126,.13),
              (-.127,.027,.144,.151),(-.078,.019,.157,.157),(-.022,.008,.158,.171),
              (.019,.001,.169,.176),(.053,-.007,.172,.181),(.086,-.013,.177,.191),
              (.144,-.027,.149,.182),(.199,-.026,.111,.134)],
             "pelt",26,mane)
    for k in range(28):
        a=tau*(k+.3)/28
        x,y=sin(a),cos(a)
        for j in (0,1):
            thick=(.171,.119)[j]
            r=thick*(.931+.076*rng.random())
            p=(r*x,(r+.017)*y,(.057,-.143)[j])
            length=.089+.089*rng.random()
            spread=(.054,.031)[j]+.039*rng.random()
            bend=(x*spread*.562,y*spread*.63,length*.401)
            tip=(spread*x+.006*y,spread*y-.017,length*(.567 if j else 1))
            g.lock(p,bend,tip,(.036,.022)[j],(.017,.015)[j],
                   patch("pelt" if k%4 else "ash",k*2+j,.137,.422),(y,-x,0))
    def band(u,v):
        a=tau*u
        front=.006*sin(3*a)-.022-.016*cos(a)
        r=.181-.003*cos(9*a)+.008*v
        return (r*sin(a),(r+.018)*cos(a)-.006,front+.118*(v-.5))
    g.grid(band,48,4,"seal",wrap=True)
    for j in (0,1):
        g.thread(path(40,lambda t:band(t,j)),.013,"leather",7)
        g.thread(path(40,lambda t:band(t,.092+.816*j)),.006,
                 "gold" if j else "brass",5)
    for k in range(16):
        if k%4:
            g.orb(band(k/16,.5),(.011,.011,.011),"brass",7,4)
        else:
            p=band(k/16,.5)
            if k in (4,12):
                g.seal(p,(1 if k==4 else -1,-.074,-.147),.056,24)
            else:
                g.orb(p,(.032,.011,.032),"brass",9,4)
    for s in (-1,1):
        # The two curves hang over the breast and meet below the jaw.
        g.thread([(s*.176,.081,-.019),(s*.194,-.039,-.012),
                  (s*.163,-.146,-.041),(s*.08,-.199,-.056),(0,-.224,-.067)],
                 [.008,.011,.009,.007,.006],"brass",6)
        g.chain(bezier((s*.193,-.031,-.017),(s*.206,-.172,-.059),
                       (s*.093,-.194,-.101),(s*.014,-.235,-.092),9),.0032)
    g.circlet((0,-.226,-.093),.017,.005,"gold",n=13,sides=5)
    g.orb((0,-.273,-.086),(.044,.045,.009),"iron",14,5)
    g.seal((0,-.273,-.092),(0,.034,-1),.044,24)
    g.gem((0,-.319,-.089),.009,.022,"gold")
    g.save("collar","Stamped claret leather, two cast seals and a drop of gold under the throat")


def hound():
    paint()
    chest()
    hind()
    collar()
    legs()
    skull()
