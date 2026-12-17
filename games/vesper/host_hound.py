"""An ossuary hound with a sprung ribcage and articulated pasterns."""
from math import cos, exp, pi, sin, tau

from host_art import Host, add, path, bead, bezier


def barrel(g,cuts,material,n=12,warp=None):
    """Sculpt along the spine from the nose towards the tail."""
    def sample(u,v):
        j=round(v*(len(cuts)-1))
        z,h,w,d=cuts[j]
        a=tau*u
        point=w*sin(a),h+d*cos(a),z
        return warp(point,a,j) if warp else point
    band=(lambda i,j:material[j])if isinstance(material,list)else material
    rows=g.grid(sample,n,len(cuts)-1,band,wrap=True)
    for k in (0,-1):
        z,h,*_=cuts[k]
        mat=material[k]if isinstance(material,list)else material
        for i in range(n):
            pair=rows[k][i:i+2]
            g.face([(0,h,z),*(pair[::-1]if k else pair)],mat)


def chest():
    g=Host()
    barrel(g,[(-.463,.046,.09,.08),(-.389,.034,.137,.16),(-.31,-.02,.16,.223),
              (-.244,-.022,.177,.238),(-.16,-.023,.18,.224),(-.096,-.017,.172,.181),
              (.007,.02,.146,.167),(.102,.064,.13,.127),(.211,.111,.094,.079),
              (.343,.088,.068,.065),(.431,.051,.056,.055)],"night",16)
    g.thread([(0,.066,-.43),(0,.148,-.281),(0,.204,-.09),(0,.181,.118),
              (0,.157,.267),(0,.097,.402)],
             [.111,.089,.073,.065,.064,.055],"tendon",8)
    # The rib ends pass behind the front legs and narrow towards the
    # lumbar spine. Broken ribs leave the dark silk stretched between them.
    for i in range(9):
        z=-.328+.072*i
        y=.204-.041*((i-4)/4)**2
        w=.221-.069*((i-1)/7)**2
        g.orb((0,y,z),(.054,.051,.054),"ivory",7,4)
        g.thread([(0,y+.021,z),(.006*sin(i),y+.081,z+.022),
                  (.013*sin(i),y+.128-.008*i,z+.081)],
                 [.036,.024,.004],"bone",5)
        for s in (-1,1):
            end=(.028*s,-.257+.0041*i*i,z+.031+.015*i)
            curve=bezier((.029*s,y,z),(s*(w+.081),y-.004,z-.038),
                         (s*w,-.248+.0031*i*i,z+.032),end,9)
            if (i,s) in ((4,-1),(6,1),(8,-1)):
                curve=curve[:-2]
            g.thread(curve,[.028-.015*k/8 for k in range(len(curve))],
                     "bone" if i%3 else "ivory",6)
    g.thread([(0,-.131,-.397),(0,-.256,-.243),(0,-.247,-.146),
              (0,-.182,.011),(0,-.031,.137)],
             [.042,.061,.043,.031,.019],"tendon",6)
    for s in (-1,1):
        for i in range(2):
            curve=bezier((s*.123,.124,-.328+i*.078),(s*.261,.021,-.177),
                         (s*.178,-.238,.073),(s*.081,.097,.343),9)
            g.thread(curve,.01 if i else .013,"tendon" if i else "iron")
        # A long scapular plate gives the narrow withers some mass.
        def shoulder(u,v):
            x=2*u-1
            r=.102-.062*v
            return (s*(.113+.089*sin(2.76*v)-.027*x*x),.212-.241*v+.013*x,
                    -.207-.104*v+r*x)
        g.grid(shoulder,5,6,"bone",back=True)
        g.thread(path(6,lambda t:shoulder(.46,t)),[.009,.014,.017,.021,.022,.021,.019],"ivory",5)
    g.save("ribs","Nine vaulted pairs of ribs over taut mourning silk and tendon")


def skull():
    g=Host()
    cuts=[(-.411,-.031,.028,.023),(-.4,-.038,.052,.04),(-.384,-.031,.055,.049),
          (-.359,-.018,.061,.06),(-.326,-.009,.066,.062),
          (-.287,.003,.071,.061),(-.241,.011,.079,.068),(-.211,.022,.079,.076),
          (-.171,.029,.099,.098),(-.117,.035,.126,.126),(-.076,.042,.14,.137),
          (.014,.044,.133,.123),(.053,.046,.114,.117),(.094,.021,.097,.093),
          (.143,.014,.058,.052)]
    def temple(p,a,j):
        x,y,z=p
        d=.023*exp(-((z+.139)/.042)**2-((y-.062)/.061)**2)
        return x-d*sin(a),y+.004*sin(a*7+j*.81),z
    barrel(g,cuts,"china",24,temple)
    # A thin septum between two collapsed nostrils lies ahead of the
    # maxilla. The chipped front row turns back towards the tongue.
    g.orb((0,-.031,-.403),(.042,.026,.016),"ivory",11,6)
    g.thread([(0,.005,-.395),(0,-.019,-.419),(0,-.038,-.417),
              (0,-.057,-.411)],[.004,.003,.006,.003],"bone",6)
    for s in (-1,1):
        g.thread([(s*.025,-.036,-.414),(s*.022,-.021,-.414),(s*.024,-.002,-.396),
                  (s*.029,.016,-.36),(s*.022,.028,-.332)],
                 [.009,.014,.017,.012,.003],"jet",8)
        g.thread([(s*.007,-.001,-.399),(s*.009,-.031,-.419),
                  (s*.018,-.042,-.418),(s*.041,-.044,-.41),
                  (s*.049,-.026,-.386)],[.004,.003,.005,.009,.006],"bone",6)
        g.thread([(s*.011,-.055,-.402),(s*.04,-.059,-.376),
                  (s*.045,-.061,-.338),(s*.061,-.04,-.204),(s*.074,-.028,-.152)],
                 [.016,.014,.018,.013,.018],"ivory",6)
        for j in range(3):
            x=s*(.008+.012*j)
            z=-.404+.007*j
            g.thread([(x,-.049,z),(x,-.069,z-.003),(x*.91,-.084+.003*j,z+.002)],
                     [.008,.007,.002],"bone",5)
        g.thread([(s*.043,.128,-.066),(s*.031,.097,-.177),(s*.032,.067,-.261),
                  (s*.016,.051,-.32),(s*.01,-.006,-.39)],
                 [.017,.032,.014,.009,.006],"ivory",6)
        # Recessed eyes rimmed with tarnished leaf. The narrow amber pupil
        # can still be seen when the entire animal occupies fifty pixels.
        eye=(s*.097,.053,-.147)
        g.orb(eye,(.045,.037,.047),"jet",13,7)
        g.orb(add(eye,(s*.016,.001,-.043)),(.009,.011,.007),"ember",9,6)
        g.thread([(s*.115,.062,-.191),(s*.112,.054,-.198),(s*.107,.044,-.194)],
                 [.0018,.0032,.0014],"fire",6)
        g.thread([(s*.069,.049,-.185),(s*.102,.032,-.191),
                  (s*.122,.027,-.182),(s*.138,.046,-.158),(s*.14,.065,-.155)],
                 [.005,.009,.011,.009,.006],"ivory",6)
        g.thread([(s*.065,.075,-.18),(s*.091,.071,-.194),(s*.119,.074,-.184),
                  (s*.137,.084,-.139)],[.008,.011,.009,.005],"bone",6)
        brow=bezier((s*.056,.071,-.183),(s*.114,.143,-.162),
                    (s*.152,.128,-.111),(s*.146,.049,-.074),8)
        g.thread(brow,[.012,.018,.022,.023,.024,.025,.02,.017,.011],"ivory",6)
        g.thread([(s*.136,.027,-.121),(s*.108,.008,-.149),
                  (s*.075,.019,-.2)],[.018,.023,.012],"bone",6)
        g.thread([(s*.118,.028,-.173),(s*.117,.009,-.168),
                  (s*.094,-.039,-.191),(s*.095,-.071,-.188)],
                 [.005,.008,.004,.001],"lacquer",4)
        g.thread([(s*.134,.032,-.018),(s*.145,-.013,-.089),(s*.116,-.032,-.157),
                  (s*.071,-.027,-.215)],[.019,.025,.023,.012],"bone",6)
        for j in range(8):
            if j==3 and s<0:continue
            x=s*(.079-.0046*j)
            z=-.146-.034*j
            tip=-.091-.063*(j==6)-.019*(j==2)+.012*sin(j*2.7+s)
            g.thread([(x,-.032,z),(x,-.062,z-.003),(x*.984,tip+.013,z-.001),
                      (x*.906,tip,z+.009)],[.017,.014,.006,.0017],
                     "bone" if j%3 else "ivory",6)
        # Ear membrane, pinna and a ragged return at the back.
        def ear(u,v):
            a=2*u-1
            x=.093+.092*v+.053*a*(1-.89*v)
            tear=.033*exp(-((v-.674)/.083)**2)*max(0,a)**2 if s<0 else 0
            x-=s*tear
            y=.088+(.194 if s>0 else .152)*v-.029*a*a+.012*sin(6*v+1.1*s)
            z=-.016+.183*v+.062*(1-a*a)*sin(pi*v)+.046*a
            return s*x,y,z
        g.grid(ear,6,6,"leather",back=True)
        for u in (0,1):
            g.thread(path(6,lambda t:ear(u,t)),[.017,.016,.014,.013,.009,.006,.003],"bone",5)
    for s in (-1,1):
        for j in range(4):
            p=(s*(.109+.01*j),.11+.016*j,-.045+.023*j)
            g.thread([p,add(p,(.014*s,.043,.027)),add(p,(.011*s,.043+.016*j,.085))],
                     [.008,.008,.001],"night" if j%2 else "tendon",4)
    g.thread([(0,.136,.107),(0,.173,-.007),(0,.132,-.104),(0,.11,-.175)],
             [.013,.021,.014,.005],"brass",5)
    g.save("snout","A starved porcelain hound with broken ears and recessed eyes")

    g=Host()
    for s in (-1,1):
        g.thread([(s*.096,.027,0),(s*.081,-.047,-.044),
                  (s*.045,-.066,-.211),(s*.032,-.071,-.276),(0,-.067,-.298)],
                 [.031,.031,.021,.017,.014],"bone",7)
        for j in range(6):
            x=s*(.075-.007*j)
            z=-.051-.043*j
            g.thread([(x,-.048,z),(x,-.028,z),(x*.94,.003-.011*(j%2),z-.006)],
                     [.015,.011,.002],"ivory",4)
    g.thread([(0,-.018,-.015),(0,-.059,-.157),(.021,-.053,-.259),(.029,-.081,-.299)],
             [.041,.028,.014,.004],"tendon",6)
    g.save("jaw","Independently hinged lower jaw and tongue")


def hind():
    g=Host()
    barrel(g,[(-.223,.049,.081,.064),(-.136,.068,.103,.08),(-.053,.052,.141,.129),
              (.031,.039,.159,.119),(.098,.021,.147,.089),(.183,.032,.068,.056)],
           "tendon",12)
    for s in (-1,1):
        g.thread([(0,.078,-.162),(s*.113,.133,-.068),(s*.155,.05,-.005),
                  (s*.121,-.037,.117),(.043*s,.031,.157)],
                 [.042,.059,.052,.031,.023],"bone",7)
        g.thread([(0,.127,-.12),(.133*s,.136,-.052),(.168*s,.064,.028)],
                 [.026,.041,.013],"ivory",5)
    g.thread([(0,.149,-.167),(0,.167,-.048),(0,.102,.136)],
             [.026,.046,.021],"bone",7)
    g.save("pelvis","Pelvic spur under the last of the ridged lumbar plates")

    # Wrist and hock pieces get their own poses. A long metatarsal keeps
    # the rear heel clear of the stones while the toes stay planted.
    for name,length,thick in (("haunch",.354,.066),("shank",.343,.038),
                              ("pastern",.155,.027),("hock",.229,.029)):
        g=Host()
        upper=name=="haunch"
        joints=[(-length-.017,.74),(-length,.97),(-length+.025,.86),
                (-length*.66,.77 if upper else .48),(-length*.38,.924 if upper else .54),
                (-.034,1.08),(-.008,1.176),(.031,.731)]
        g.cut([(y,thick*r,thick*(r+.09),.009*sin(i)) for i,(y,r) in enumerate(joints)],
              "tendon" if upper else "bone",10)
        g.thread([(.021,.017,.024),(thick*.705,-length*.54,.008),
                  (thick*.83,-length*.87,-.013),(thick*.411,-length,.019)],
                 [.026,.013,.011,.019],"ivory",5)
        g.thread([(-thick*.69,-.011,-.016),(-thick*.47,-length*.572,-.026),
                  (-thick*.56,-length+.017,-.022)],.012,"bone" if upper else "tendon",4)
        g.ring(-length+.042,thick*.881,thick*1.011,.033,"iron",n=9,edge="brass")
        g.save(name,"Bone links tied with tendon and a narrow brass ferrule")
    g=Host()
    g.orb((0,-.013,-.006),(.064,.046,.073),"leather",9,5)
    for j in range(4):
        x=(j-1.5)*.032
        z=-.138+.017*abs(j-1.5)
        g.thread([(x*.66,.008,-.026),(x,-.006,-.067),
                  (x*1.113,-.043,z+.031),(x*1.077,-.055,z)],
                 [.018,.021,.019,.005],"bone",5)
        g.orb((x*.97,-.042,z+.055),(.018,.021,.032),"black",6,4)
    g.save("pad","Four weight bearing toes under a narrow wrist")
    for j in (0,1):
        g=Host()
        g.thread([(0,0,0),(0,0,.148),(0,.031,.313)],[.035,.023,.014],"tendon",6)
        for k in range(5):
            r=.036-.0024*k
            g.orb((0,.004*max(0,k-1),.061*k),(r,r,.032),"bone",6,3)
        if j:g.gem((0,.031,.313),.031,.048,"brass")
        g.save(("tail","switch")[j],"Ridged vertebrae hung along a dark cord")


def collar():
    g=Host()
    barrel(g,[(-.214,.032,.108,.103),(-.163,.026,.139,.144),(-.103,.011,.155,.137),
              (-.028,0,.153,.149),(.075,-.014,.146,.171),(.126,0,.151,.139)],"leather",14)
    for j in (0,1):
        def link(t):
            return .152*sin(t*tau),.158*cos(t*tau),-.067+.068*j+.011*sin(3*t*tau+.31*j)
        g.thread(path(16,link),.013,"brass" if j else "iron",6)
    for side in (-1,1):
        g.thread([(side*.116,.121,-.041),(side*.179,-.013,-.018),
                  (side*.141,-.131,-.051),(0,-.228,-.047)],
                 [.015,.009,.008,.006],"gold",5)
    g.circlet((0,-.233,-.044),.037,.007,"brass",n=12,sides=5)
    g.gem((0,-.265,-.044),.02,.049,"lacquer")
    g.save("collar","Faded leather collar with a pendant and a double brass cord")


def hound():
    chest()
    skull()
    hind()
    collar()
