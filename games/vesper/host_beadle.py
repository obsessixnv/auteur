"""The Beadle seals its bell behind a split porcelain breastplate."""
from math import cos, pi, sin, tau

from host_walk import legs
from host_art import Host, add, art, bead, bezier, path, swing
from host_vestment import Choir, NAME, SUFFIX, paint
from host_cuirass import gate, breastplate
from host_belfry import carillon, striker


def beadle():
    if not all((art.MODELS/(NAME+s+".png")).is_file() for s in SUFFIX):
        paint()
    legs(True)
    gate()
    breastplate()
    carillon()
    striker()
    visor()
    gauntlets()
    vambraces()
    keys()
    tabard()


def visor():
    g=Host()
    # The low helmet repeats the flare of the bells but hides a face
    # deep inside the iron. Its central comb bears the winding shaft.
    g.cut([(-.237,.174,.159,.036),(-.176,.192,.191,.033),(-.116,.214,.219,.02),
           (.021,.212,.226,.018),(.097,.224,.211,.027),(.138,.244,.237,.013),
           (.151,.269,.256,.013),(.174,.263,.241,.001),(.186,.235,.222,.008),
           (.237,.193,.181,.031),(.272,.142,.137,.031),(.313,.07,.072,.036)],
          ["brass","iron","night","iron","iron","brass","gold","patina",
           "iron","iron","brass"],32)
    g.ring(.164,.27,.249,.033,"braid",z=.012,n=28,edge="gold")
    g.ring(.266,.152,.149,.019,"brass",z=.031,n=20)
    g.orb((0,.012,-.182),(.199,.142,.079),"jet",18,8)
    for s in (-1,1):
        # Deep-set ember behind an uneven eye slit. A projecting
        # visor brow runs right across the front of the helmet.
        g.thread([(s*.026,.025,-.256),(s*.058,.028,-.262),
                  (s*.119,.032,-.239),(s*.164,.026,-.213)],
                 [.006,.02,.014,.003],"ember",7)
        g.thread([(s*.044,.023,-.273),(s*.074,.027,-.273),
                  (s*.115,.033,-.253)],[.003,.009,.002],"fire",5)
        g.thread([(s*.013,.072,-.272),(s*.063,.078,-.27),
                  (s*.145,.089,-.221),(s*.236,.094,-.126)],
                 [.018,.037,.039,.009],"iron",7)
        g.thread([(s*.012,.094,-.277),(s*.132,.129,-.241),
                  (s*.212,.155,-.149)],[.006,.013,.004],"brass",6)
        g.thread([(s*.089,-.013,-.273),(s*.103,.016,-.261),
                  (s*.111,.063,-.255)],[.011,.005,.009],"brass",6)
        for j in range(3):
            p=(s*(.047+.044*j),.085+.005*j,-.299+.019*j*j)
            bead(g,p,.008,"edge")
        g.thread([(s*.166,.067,-.205),(s*.201,-.017,-.163),
                  (s*.168,-.173,-.172),(s*.079,-.235,-.154)],
                 [.039,.046,.032,.011],"iron",8)
        g.thread([(s*.139,.028,-.226),(s*.18,-.067,-.21),
                  (s*.138,-.179,-.194),(s*.071,-.22,-.164)],
                 [.014,.026,.017,.007],"gold",6)
        for j in range(4):
            bead(g,(s*(.211-.008*j),-.021-.027*j,-.162-.015*j),.011,"edge")
        # A fan of battered upright vanes covers the hinge at the ear.
        for j in range(3):
            z=-.132+.107*j
            broken=s<0 and j==2
            tip=(s*(.296-.027*j),.234 if broken else .273+.052*j,.023+.087*j)
            g.thread([(s*.205,.035,z),(s*.24,.117,z+.017),
                      (s*(.249+.015*j),.174,z+.061),tip],
                     [.027,.04,.034,.005],"brass" if j!=1 else "patina",7)
            g.thread([(s*.236,.118,z-.011),(s*.262,.181,z+.038),tip],
                     [.011,.008,.003],"edge",5)
        g.thread([(s*.216,.073,-.015),(s*.267,.073,-.015)],
                 [.072,.05],"iron",13)
        bead(g,(s*.266,.075,-.015),.031,"gold")
        g.chain(bezier((s*.251,.073,-.01),(s*.277,-.14,.043),
                       (s*.24,-.154,.164),(s*.152,.044,.183),8),.005)
        g.thread([(s*.087,.157,-.226),(s*.092,.241,-.14),
                  (s*.026,.306,.031)],[.009,.025,.014],"brass",6)
    # Vertical vents in the lower visor fold back under the chin.
    for i in range(-3,4):
        u=i/3
        z=.045*u*u
        g.thread([(.042*i,-.005,-.265+z),(.046*i,-.046,-.283+z),
                  (.037*i,-.141,-.26+z),(.023*i,-.221,-.173+z)],
                 [.013,.021,.015,.007],"brass" if i%2 else "iron",6)
        bead(g,(.046*i,-.046,-.299+z),.009,"edge")
    g.thread([(0,.17,-.248),(0,.074,-.295),(0,-.013,-.273)],
             [.027,.024,.006],"gold",7)
    g.thread([(0,.117,-.259),(0,.035,-.299),(0,-.106,-.284),
              (0,-.203,-.202)],[.036,.025,.016,.009],"iron",8)
    g.thread([(0,.095,-.292),(0,.042,-.318),(0,-.123,-.299)],
             [.014,.013,.003],"gold",6)
    for k in range(8):
        u=(k-3.5)/3.5
        z=.053*u*u
        g.thread([(.134*u,.173,-.248+z),(.119*u,.222,-.196+z),
                  (.061*u,.301,-.059+.51*z)],[.014,.016,.006],
                 "brass" if k in (0,7) else "iron",6)
    g.gem((0,.129,-.281),.036,.068,"patina")
    g.gem((0,.13,-.309),.016,.031,"lacquer")
    g.save("visor","A low iron visor cut with two burning slots, cheek guards and flared ear vanes")


def gauntlets():
    for s,name in ((-1,"fist_l"),(1,"fist_r")):
        g=Host()
        g.cut([(-.158,.148,.127,.013),(-.083,.206,.149,.031),
               (.048,.211,.153,.022),(.116,.178,.134,.021),
               (.189,.109,.116,.017)],["leather","black","brass","iron"],18)
        # Each finger curls under three overlaps. Separate transverse
        # ridges keep the knuckles readable while the fist is in motion.
        for i in range(4):
            u=(i-1.5)/1.5
            x=s*u*.148
            y=.019*sin(i*1.27)-.017
            z=.03*u*u
            g.thread([(x,.124,-.101+z),(x,.044+y,-.173+z),
                      (x,-.069+y,-.164+z),(x,-.143+y,-.089),
                      (x,-.146+y,.004),(.96*x,-.106+y,.089)],
                     [.039,.062,.058,.052,.044,.037],"iron",8)
            # Polished top plates and exposed metal at the striking edge.
            g.thread([(x,.091+y,-.164+z),(x,.028+y,-.202+z),
                      (x,-.049+y,-.196+z)],[.046,.054,.041],"brass",8)
            g.thread([(x,-.051+y,-.197+z),(x,-.113+y,-.165+z),
                      (x,-.149+y,-.124+z)],[.038,.052,.036],"gold" if i!=1 else "patina",7)
            # Flattened striking faces. Only the two middle fingers
            # have been worn level by repeated blows against stone.
            toe=.012 if i in (0,3) else 0
            g.lathe([(x,-.239+toe,-.083,.037,.039),
                     (x,-.228+toe,-.083,.048,.051),
                     (x,-.193+toe,-.094,.046,.054),
                     (x,-.143+y,-.097,.034,.041)],
                    ["iron","brass","iron"],8)
            g.gem((x,.023+y,-.246+z),.028,.051,"iron")
            bead(g,(x,.029+y,-.266+z),.011,"edge")
            g.thread([(x-.036,-.059+y,-.219+z),(x,-.073+y,-.229+z),
                      (x+.036,-.059+y,-.219+z)],.007,"edge",4)
        g.thread([(-s*.141,.039,.033),(-s*.204,-.016,.052),
                  (-s*.211,-.113,.047),(-s*.136,-.151,.081),
                  (-s*.026,-.146,.092)],[.064,.071,.061,.063,.043],"leather",8)
        g.thread([(-s*.221,.027,.039),(-s*.243,-.074,.042),
                  (-s*.154,-.148,.082)],[.045,.056,.046],"brass",8)
        bead(g,(-s*.281,-.07,.037),.019,"patina")
        g.ring(.127,.181,.146,.069,"braid",z=.016,n=18,edge="brass")
        g.ring(.169,.146,.131,.047,"iron",z=.016,n=18,edge="gold")
        for j in range(3):
            z=.086+.021*j
            g.thread([(-s*.166,-.089+.041*j,z),(-s*.072,-.063+.043*j,z+.047),
                      (s*.049,-.059+.037*j,z+.066),(s*.177,-.078+.041*j,z)],
                     [.022,.031,.023,.016],"iron",7)
            g.thread([(-s*.143,-.079+.041*j,z+.023),(-s*.007,-.048+.041*j,z+.084),
                      (s*.105,-.077+.041*j,z+.047)],.009,"brass",5)
        g.save(name,"Clenched gauntlet with a plated thumb, bronze knuckles and overlapping finger lames")


def vambraces():
    for i,name in enumerate(("mantle","cuff")):
        g=Host()
        length=(.673,.719)[i]
        g.cut([(v*length,w,w*.96,0) for v,w in
               ((-1.04,.121),(-.917,.138),(-.821,.173),(-.78,.197),(-.657,.178),
                (-.34,.138),(-.15,.161),(.051,.143))],
              ["iron","brass","gold","iron","brass","night","iron"],20,5)
        g.ring(-length*.783,.201,.194,.054,"braid",n=18,edge="gold")
        g.ring(-length*.174,.178,.178,.075,"leather",n=16,edge="brass")
        for k in range(8):
            x,z=swing(tau*k/8)
            g.thread([(.166*x,-length*.21,.161*z),(.163*x,-length*.51,.164*z),
                      (.205*x,-length*.745,.192*z)],[.023,.014,.025],
                     "patina" if i else "brass",6)
            bead(g,(.181*x,-length*.184,.18*z),.015,"edge")
            bead(g,(.204*x,-length*.73,.192*z),.016,"edge")
        if i:
            # Close the elbow with an exposed boss and dark strap.
            g.cut([(.014,.162,.151,0),(.046,.154,.146,0),
                   (.079,.124,.119,0),(.091,.088,.082,0),
                   (.123,.071,.074,0),(.134,.032,.031,0)],
                  ["leather","iron","brass","iron","gold"],18)
            for k in range(6):
                x,z=swing(tau*k/6)
                bead(g,(.112*x,.086,.102*z),.016,"edge")
            def tile(u,v):
                q=u*2-1
                w=.107+.057*v
                return q*w,-.19-.328*v-.042*cos(pi*q),-.182-.038*v+.074*q*q
            g.grid(tile,11,6,"iron",back=True,reverse=True)
            g.thread(path(11,lambda t:tile(t,1)),.012,"brass",6)
            for s in (-1,1):
                g.thread([tile(.5,.113),tile(.5+s*.277,.444),tile(.5,.823)],
                         [.008,.015,.006],"gold",6)
            g.gem((0,-.369,-.226),.027,.073,"patina")
        g.save(name,"Folded arm plates under the bell harness")


def keys():
    for i,name in enumerate(("winder","crown")):
        g=Host()
        r=.169 if i==0 else .094
        # Double-bowed iron winding stem. The open outline narrows to
        # two cusps with a third, much taller one down the centre.
        def point(x,y,z=0):
            return x*r,y*r,z*r
        def rail(points,radii,mat="brass",n=6):
            g.thread([point(*p) for p in points],[r*t for t in radii],mat,n)
        rail([(0,0),(0,.82),(0,1.493),(0,2.4)],
             [.36,.251,.327,.218],"iron",11)
        rail([(0,1.124),(0,1.682),(0,2.937),(0,4.114),(0,5.083)],
             [.164,.328,.277,.194,.015],"brass",8)
        for s in (-1,1):
            rail([(s*.073,1.142),(s*.586,1.782),(s*1.526,1.977),
                  (s*1.772,2.619),(s*1.498,3.535),(s*1.636,4.459)],
                 [.151,.217,.198,.248,.168,.011],"iron",8)
            rail([(s*.038,1.398),(s*.55,1.954),(s*1.352,2.071),
                  (s*1.631,2.644),(s*1.375,3.492),(s*1.636,4.459)],
                 [.063,.097,.109,.123,.114,.019],"gold")
            rail([(s*.136,2.288),(s*.443,2.987),(s*1.128,3.419),
                  (s*1.521,3.803)],[.251,.163,.161,.117],"brass")
            rail([(s*.107,4.043),(s*.632,3.591),(s*1.239,3.398)],
                 [.086,.134,.119],"patina")
            rail([(s*1.547,1.991),(s*1.911,2.116),(s*2.284,2.771)],
                 [.148,.144,.012],"brass")
            g.gem(point(s*1.664,2.678),.364*r,.531*r,"brass")
            g.gem(point(s*1.664,2.678,-.18),.209*r,.391*r,"lacquer")
            for j in range(3):
                bead(g,point(s*(.446+.347*j),1.694+.09*j,-.187),.091*r,"edge")
        g.gem(point(0,1.241),.36*r,.49*r,"gold")
        g.gem(point(0,4.057),.462*r,.701*r,"iron")
        for s in (-1,1):
            g.gem(point(0,4.057,s*.223),.234*r,.514*r,"brass")
            g.gem(point(0,4.004,s*.33),.149*r,.334*r,"lacquer")
        g.save(name,"A double-bowed winding key set with red enamel")


def tabard():
    g=Choir()
    def hem(u,v,z=0):
        q=2*u-1
        w=.228-.024*v+.017*sin(7*v)
        y=-v*(.714+.067*cos(3*q))+.081*v**7*abs(q)+.014*v**6*sin(37*u)
        d=.031*cos(11*u+v)-.127*v**1.717+.026*sin(19*u+2.56*v)
        return w*q+.026*sin(v*4),y,z+d
    g.grid(hem,19,10,"ruby",reverse=True,back=True)
    for edge in (0,1):
        g.thread(path(10,lambda t:hem(edge,t)),.008,"brass",5)
        g.strip(lambda u,v:hem(abs(edge-u),v,-.004),.032,.176,10,3,"selvedge",edge==1)
    g.grid(lambda u,v:hem(u,.794+v*.094,-.006),19,2,"silk",reverse=True,back=True)
    # A muted embroidered echo of the small sanctus bell.
    def stitch(path):
        g.thread([hem(x,y,-.021) for x,y in path],.006,"braid",5)
    stitch([(.366,.496),(.401,.476),(.443,.391),(.481,.362),(.522,.371),
            (.559,.403),(.593,.477),(.64,.496),(.5,.498),(.366,.496)])
    stitch([(.5,.32),(.5,.369)])
    bead(g,hem(.5,.543,-.024),.014,"gold")
    for s in (-1,1):
        g.thread([hem(.5,.219,-.007),hem(.5+s*.246,.392,-.008),
                  hem(.5,.663,-.007)],[.005,.013,.005],"gold",6)
        for k in range(3):
            t=.5+s*(.184+.107*k)
            p=hem(t,1)
            g.thread([p,add(p,(.007,-.021,.009)),add(p,(.016,-.058,.01))],
                     [.006,.003,.001],"bound",4)
    g.save("tabard","Split red silk apron with frayed gold-thread borders")
