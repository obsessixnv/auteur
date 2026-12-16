"""The Hollow Cantor, a walking reliquary built around a split porcelain death mask."""
from math import cos, exp, pi, sin, tau
from pathlib import Path

from cantor_art import Form, art, atlas, add, swing, bezier


def _mask(s):
    """Sculpt brow, orbit, nose, lips and cheek in a single porcelain surface."""
    m=Form()
    def width(y):
        v=(y+.595)/1.19
        return (.075+.352*max(0,sin(pi*v))**.45)*(.82+.18*min(1,v*2.7))
    def point(x,y,bias=0):
        v=(y+.595)/1.19
        def spot(a,b,w,h):
            return exp(-((x-a)/w)**2-((y-b)/h)**2)
        bow=max(0,1-(x/width(y))**2)**.52
        z=-.085-.342*bow*(.74+.26*max(0,sin(v*pi)))
        z+=.088*spot(.173,.062,.105,.073)-.054*spot(.203,.149,.143,.046)
        z-=.065*spot(.244,-.067,.103,.08)+.058*spot(.075,-.25,.126,.112)
        z-=.095*spot(0,.006,.053,.236)+.127*spot(0,-.139,.061,.069)
        z-=.031*spot(.057,-.159,.034,.033)+.073*spot(.031,-.411,.143,.079)
        z+=.014*spot(.061,-.292,.093,.027)
        seam=(.008*sin(y*31)+.003*cos(y*73))*max(0,1-x/.052)
        return s*(x+.0015)+seam,y,z-bias
    def shell(u,v):
        y=1.19*v-.595
        return point(width(y)*sin(u*1.49),y)
    m.grid(shell,25,46,"ivory",back=True,reverse=s<0,uv=lambda u,v: (.5+.5*s*u,v))
    # A hollow almond socket set into the sculpted orbit, with a candle pupil.
    def socket(u,v):
        x=.044+.279*u
        y=.042+.079*u+(.006+.071*sin(pi*u)**.84)*(2*v-1)
        return point(x,y,.014)
    m.grid(socket,19,7,"jet",reverse=s<0)
    for edge in (0,1):
        m.tube([socket(i/20,edge) for i in range(21)],.0065,"brass",5)
    x=.165
    m.tube([point(x,y,.025) for y in (.026,.055,.098,.127)],
           [.003,.014,.013,.0025],"fire",8)
    m.tube([point(.016+.307*i/16,.152+.077*sin(i*pi/20),.013) for i in range(17)],
           [.006+.009*sin(pi*i/16) for i in range(17)],"gold",6)
    # Mineral tears and fine broken gilding descend from each lower lid.
    for i,(x,drop) in enumerate(((.121,.163),(.190,.313),(.256,.148))):
        drop+=s*(.035,-.028,.051)[i]
        path=[point(x+.012*sin(4*t/13+i)+.003*cos(s*t+i),.023+.023*i-drop*t/13,.010)
              for t in range(14)]
        m.tube(path,[.005+.008*(1-j/13) for j in range(14)],"lacquer" if i==1 else "brass",6)
        if i==1:
            m.gem(path[-1],.017,.041,"lacquer")
    m.tube([point(x,y,.007) for x,y in ((.021,-.177),(.043,-.165),(.071,-.175))],
           [.003,.009,.002],"black",6)
    for i,(y,mat) in enumerate(((-.277,"lacquer"),(-.292,"black"),(-.306,"brass"))):
        path=[point(.004+.126*k/12,y+.006*sin(k*.55)-.019*(k/12)**2,.012) for k in range(13)]
        m.tube(path,[.012*(1-k/14) for k in range(13)],mat,6)
    # Filigree follows the raised brow plate.
    for a,b,c,d in [
        ((.006,.225),(.192,.319),(.076,.444),(.023,.508)),
        ((.016,.246),(.128,.306),(.029,.369),(.015,.429)),
        ((.048,.221),(.165,.354),(.242,.239),(.281,.331)),
    ]:
        path=[point(x,y,.009) for x,y in bezier(a,b,c,d,15)]
        m.tube(path,[.0035+.005*sin(pi*i/15) for i in range(16)],"gold",6)
    m.tube([shell(.971,i/28) for i in range(29)],.014,"edge",6)
    m.tube([shell(.002,i/44) for i in range(45)],.0045,"brass",5)
    m.gem(point(.036,.349,.013),.022,.052,"lacquer")
    m.save("mask_"+("l" if s<0 else "r"),"Half of the fractured porcelain choir mask")


def _revelation():
    m=Form()
    m.orb((0,0,.112),(.343,.53,.321),"jet",23,14)
    # The furnace opens behind a row of bronze and ivory shutters. It can
    # recede into the black dome at the end of the death procession.
    fire=Form()
    for side in (-1,1):
        for j in range(5):
            r=.055+.052*j
            z=-.263+.028*j
            path=bezier((side*.008,.494-j*.031,z+.105),(side*r*1.29,.29,z-.046),
                        (side*r*1.34,-.277,z-.049),(side*.012,-.482+j*.031,z+.071),14)
            part=fire if j<3 else m
            part.tube(path,[.013+.018*sin(pi*i/14) for i in range(15)],
                      ("fire","ember","fire","lacquer","brass")[j],7)
        for j in range(9):
            y=(j-4)*.078
            a=.253-.099*abs(j-4)/4
            x=.059+.021*sin(j*2.7+.61*side)
            path=bezier((a*side,y+.04,-.103),((a+.047)*side,y+.083,-.278),
                        ((x+.036)*side,y+.023,-.356),(x*side,y-.017,-.352),7)
            m.tube(path,[.022,.03,.036,.035,.025,.018,.012,.003],
                   "bone" if j%2==0 else "iron",7)
            m.tube([path[1],path[2],path[3]],[.034,.041,.039],"gold",7)
            fire.gem((side*(a+.012),y+.008,-.15),.015,.051,"ember")
    fire.gem((0,.027,-.305),.029,.146,"ember")
    m.save("choir","A dark chancel with nine pairs of crooked ivory and iron shutters")
    fire.save("furnace","Live fire in the centre of the Cantor's hood")
    hood=Form()
    # Set the face deep inside a stiff folded cowl. Front remains open.
    def veil(u,v):
        a=.762+(tau-1.524)*u
        fold=1+.113*sin(14*a+.76*v)+.033*cos(26*a+.47*sin(11*v+a))
        radius=(.37+.192*sin(pi*v)+.142*(1-v))*fold
        return (radius*sin(a),-.56+v*1.22+.054*cos(a)*sin(v*pi),
                .144-radius*cos(a)+.11*v*v)
    hood.grid(veil,85,16,"night",back=True,uv=lambda u,v: (.11+.77*u,v))
    for u in (0,1):
        sign=1 if u==0 else -1
        def trim(t):
            return add(veil(u,t),(0,0,-.041))
        hood.tube([trim(i/28) for i in range(29)],.033,"brass")
        for w in (-1,1):
            path=[add(trim(i/44),(.018*w*cos(i*.89),0,-.026+.009*w*sin(i*.89)))
                  for i in range(45)]
            hood.tube(path,.012,"gold" if w==1 else "edge",6)
        for j in range(9):
            x,y,z=trim((j+.5)/9)
            tip=(x+sign*.057,y-.116,z-.044)
            hood.wire((x,y,z),(x+sign*.095,y+.036,z-.032),
                      (x+sign*.082,y-.061,z-.052),tip,.01,"gold",6,5)
            if j%2==1:
                hood.gem(tip,.026,.057,"lacquer")
        hood.wire(trim(1),(sign*.247,.785,-.154),(sign*.068,.746,-.196),
                  (0,.538,-.249),.026,"gold",14)
        # Loose, worn cords lying along the ridges of the hood.
        for j in range(3):
            offset=.021+.082*j
            path=[veil(abs(u-offset),i/25) for i in range(26)]
            hood.tube(path,.013,"brass" if j%2 else "silk",5)
    hood.gem((0,.591,-.26),.049,.101,"lacquer")
    hood.save("veil","Fluted indigo cowl, gilt banding and garnet tears")


def _dial():
    """Two independent incomplete orbits, with punched-out Gothic tracery."""
    m=Form()
    def at(a,r,z=0):
        return r*cos(a),r*sin(a),z
    sectors=[(-.38,.47),(.52,1.34),(1.39,2.38),(2.53,3.54),(3.62,4.52),(4.62,5.64)]
    for lo,hi in sectors:
        for r,w,z,col in ((1.052,.049,.015,"brass"),(1.021,.014,-.027,"edge"),
                          (1.09,.016,-.024,"gold"),(.927,.022,.004,"gold")):
            m.circlet((0,0,z),r,w,col,lo,hi,15,7)
    # Cast escapement teeth. Several are gone or worn down to their roots.
    for j in range(91):
        a=tau*j/91
        if not any(lo<a<hi or lo<a-tau<hi for lo,hi in sectors) or j in (7,19,31,53,54,75):
            continue
        tip=.865+.032*(j%7==2)+.012*sin(j*3.721)
        m.tube([at(a,.942),at(a,.907),at(a+.009,tip)],[.033,.031,.023],
               "brass" if j%3 else "gold",4,True)
    for j in range(28):
        a=tau*j/28
        if not any(lo<a<hi or lo<a-tau<hi for lo,hi in sectors):
            continue
        m.tube([at(a,.928),at(a,1.059),at(a,1.139 if j%2 else 1.206)],
               [.013,.028,.012],"edge" if j%2==0 else "brass",6)
        if j%2==0:
            m.orb(at(a,1.053,-.042),(.053,.053,.028),"lacquer",8,5)
            m.orb(at(a,1.053,-.068),(.016,.016,.009),"ember",6,4)
        if j%2==1:
            continue
        outer=1.38+(.15 if j in (6,8,14,0) else 0)+.07*sin(j*77)
        for side in (-1,1):
            m.wire(at(a+side*.157,1.061,.012),at(a+side*.178,1.252,-.015),
                   at(a+side*.024,outer-.16),at(a,outer),.018,"gold",8,6)
        m.tube([at(a,1.086),at(a,outer-.15),at(a,outer+.055)],
               [.022,.049,.005],"edge",6,True)
    m.save("hour","Broken chapter ring of an altar clock with gilt Gothic arches")
    m=Form()
    for lo,hi in ((.023,1.37),(1.54,3.88),(4.02,6.20)):
        m.circlet((0,0,0),.82,.029,"edge",lo,hi,19,7)
        m.circlet((0,0,.005),.725,.013,"brass",lo,hi,19,6)
    for j in range(18):
        a=tau*j/18+.089
        for sign in (-1,1):
            m.wire(at(a,.61,.039),at(a+sign*.129,.632),
                   at(a+sign*.18,.771),at(a,.868),.015,"gold",6,5)
        m.orb(at(a,.811,-.031),(.025,.025,.014),"ember",6,4)
    m.save("minute","Eighteen open quatrefoils and a circle of live coals")


def _torso():
    m=Form()
    levels=[(0,y,z,w,d) for y,z,w,d in (
        (-1.09,.04,.62,.49),(-.94,.04,.55,.44),(-.84,.04,.44,.348),(-.71,.04,.466,.34),
        (-.61,.044,.48,.335),(-.48,.045,.53,.344),(-.22,.04,.596,.399),(.11,.027,.711,.403),
        (.265,.018,.792,.359),(.405,.027,.634,.299),(.52,.086,.371,.244),(.795,.065,.222,.21))]
    m.lathe(levels,["night","black","brass","black","night","silk","lacquer","night","night","iron","brass"],
            36,lambda u,v:1+.023*sin(14*tau*u+3*v))
    # The socket receiving the old face in the second form.
    m.orb((0,.272,.641),(.47,.661,.471),"night",20,10)
    for r,mat,width in ((.444,"brass",.034),(.477,"gold",.013)):
        m.tube([(r*cos(i*tau/44),.297+r*1.448*sin(i*tau/44),.974+.052*cos(i*pi/2))
                for i in range(45)],width,mat)
    for i in range(11):
        a=tau*i/11
        m.gem((.465*cos(a),.298+.677*sin(a),.962),.044,.096,"lacquer")
    # A high, starched collar. The deep medial notch leaves the chin free.
    def collar(u,v):
        a=.57+(tau-1.14)*u
        dx,dz=swing(a)
        r=.463+v*.39+.037*sin(21*a)
        return (r*dx,.228+v*(.46+.263*abs(dx)+.223*dz)+v**4*.043*cos(a*21),.113+.83*dz*r)
    m.grid(collar,69,6,"brocade",back=True)
    m.tube([collar(i/59,1) for i in range(60)],.024,"gold")
    for s in (-1,1):
        m.orb((s*.779,.264,.04),(.267,.276,.278),"iron",14,8)
        m.circlet((s*.81,.264,-.215),.184,.031,"gold",n=18)
        m.gem((s*.81,.26,-.255),.103,.167,"lacquer")
        # A clavicle of scalloped gold and ivory ribs framing a dark cavity.
        for i in range(6):
            top=.284-.136*i
            anchor=.746-.041*i
            inner=.104+.155*sin(i*.665)
            y=top-.114-.146*sin((i+.14)*.66)
            path=bezier((s*anchor,top,-.069),(s*(anchor-.034),top+.05,-.36),
                        (s*(inner+.044),y,-.387),(s*inner,y-.016,-.424),12)
            m.tube(path,[.015+(.045-.003*i)*sin(pi*j/12)**.67 for j in range(13)],
                   "gold" if i in (0,5) else "bone",7)
            m.tube([add(p,(0,.037,-.014)) for p in path],.011,"brass",5)
        for i in range(2):
            z=-.158-i*.04
            m.wire((s*.71,.386,z),(s*.88,.77,z),(s*.464,.57,z-.13),
                   (s*.19,.139-i*.076,z-.255),.023-i*.008,"edge",12)
    m.orb((0,-.116,-.406),(.209,.291,.071),"black",14,9)
    for r,mat in ((.244,"brass"),(.193,"edge"),(.115,"gold")):
        m.circlet((0,-.087,-.485),r,.019,mat,n=26)
    for i in range(12):
        dx,dy=swing(tau*i/12)
        m.tube([(.109*dx,-.087+.109*dy,-.485),(.24*dx,-.087+.24*dy,-.491)],
               [.01,.018],"brass",5)
    m.gem((0,-.089,-.516),.082,.189,"ember")
    for i in range(6):
        x=.073*sin(i*1.6)
        m.gem((x,-.39-.073*i,-.435+.008*i),.029,.056,"edge" if i%2 else "gold")
    m.save("choirbox","Hollow rib cage, orphrey collar and gilded clockwork heart")


def _vestments():
    m=Form()
    # The lower robe opens into overlapping gores. Each hangs from the
    # girdle and can pivot out across the tiles when the Cantor kneels.
    def hem(u,v):
        a=(u-.5)*.844
        dx,dz=swing(a)
        fold=.089*sin(17*a+.74*v)+.033*sin(28*a-1.56*v)
        radius=.567+.637*v**1.39+fold*(.6+.4*v)
        y=-2.482*v+v**5*(.072+.044*sin(7*a)+.026*sin(31*a))
        return (radius*dx,y,.461+radius*dz)
    m.grid(hem,17,12,"night",back=True,reverse=True)
    for v,mat,r in [(.96,"brass",.022),(.943,"gold",.009)]:
        m.tube([hem(i/19,v) for i in range(20)],r,mat,6)
    m.save("gore","Fluted indigo train with a tarnished double gold hem")
    m=Form()
    m.lathe([(0,y,0,r,r*.9) for y,r in
             ((-.32,.525),(-.272,.575),(-.21,.573),(-.09,.513),(-.052,.515),(.01,.562),(.071,.53))],
            ["brass","gold","lacquer","black","edge","brass"],30)
    m.lathe([(0,y,0,r,r*.9) for y,r in ((-.02,.47),(.11,.425),(.3,.366))],
            ["night","black"],26)
    for j in range(14):
        x,z=swing(tau*j/14)
        m.gem((.561*x,-.128,.515*z),.046,.107,"gold")
    m.save("choircoat","A belt of diamond-shaped gilded clasps")
    for i,(name,cloth,fall,depth) in enumerate((
        ("stole","brocade",2.32,.82),("fold","night",2.41,.7),("vow","silk",2.26,.79))):
        m=Form()
        def flap(u,v):
            x=u*2-1
            r=.102+(.106+.013*i)*v
            y=-v*fall+v**4*(.13*abs(x)+(.035 if i else .013)*sin(20*u+i))
            z=-.094-depth*v**1.57+.047*sin(7*u+v)+.024*cos(13*u+v*1.9)
            return (r*x+.054*sin(v*5+i)*v,y,z)
        m.grid(flap,11,11,cloth,back=True,reverse=True)
        for u in (0,1):
            m.tube([flap(u,k/12) for k in range(13)],.013 if not i else .008,
                   "gold" if i==0 else "brass",5)
        if i==0:
            for v in (.18,.44,.7):
                x,y,z=flap(.5,v)
                m.gem((x,y,z-.061),.056,.145,"gold")
                m.gem((x,y,z-.107),.031,.066,"lacquer")
        m.save(name,"A separate weathered panel of the processional robe")


def _organ():
    m=Form()
    for i,h in enumerate((1.036,1.393,1.81,1.595,1.261,.883)):
        x=(i-2.5)*.167
        z=.036*cos(i*1.26)
        y=.034*i
        r=.068+.014*(i==2)
        levels=[(x,y+h*a,z,r*b,r*b) for a,b in (
            (0,.55),(.19,.7),(.236,1.01),(.261,1.04),(.283,.97),(.797,.97),(.821,1.085),
            (.843,.97),(.928,.98),(.974,1.165),(1,1.17))]
        m.lathe(levels,["iron","brass","gold","edge","brass","gold","edge","gold","gold","edge"],10)
        m.orb((x,y+h+.002,z),(r,.005,r),"jet",9,4)
        m.tube([(x,y+.28*h,z-r*.93),(x,y+.321*h,z-r*.95)],[.034,.023],"black",6)
        m.wire((x,y,z),(x*.88,-.10,.02),(x*.91,.15,.13),(x*.024,.23,.112),.047,"brass",7)
    for y in (.39,.747):
        m.tube([(-.483,y,-.101),(0,y-.095,-.174),(.483,y,-.101)],.042,"iron",7)
        for s in (-1,1):
            m.orb((s*.475,y,-.123),(.066,.066,.031),"gold",8,5)
    for s in (-1,1):
        m.wire((s*.516,.373,-.145),(s*.66,1.46,-.146),(s*.073,1.576,-.138),
               (0,2.06,-.12),.026,"gold",18)
    m.save("pipes","Six stopped and open choir pipes in a pointed brass frame")


def _pinion():
    m=Form()
    def panel(u,v):
        w=.034+.684*v**.78
        t=.21*abs(2*u-1)+.26*(.5+.5*cos(u*6*pi))+.08*sin(31*u)
        return ((u*2-1)*w+.078*sin(v*4),v*(3.28-v**4*t),
                .131*sin(u*6*pi+.7*v)*(.27+.73*v)+.19*v*v)
    def cloth(i,j):
        return "brocade" if 10<=i<15 else "silk" if 1<=i<24 else "night"
    m.grid(panel,25,11,cloth,back=True)
    # Each opening panel has a structural rib and two subsidiary arches.
    for u in (0,.22,.5,.78,1):
        path=[add(panel(u,i/16),(0,0,-.014)) for i in range(17)]
        m.tube(path,[.011+(.052 if u==.5 else .017)*(1-i/19) for i in range(17)],
               "gold" if u in (0,1) else "brass",6)
    for s in (-1,1):
        for i in (0,1):
            h=.71+.72*i
            m.wire((0,h,-.072),(s*.081,h+.816,-.155),
                   (s*.446,h+.32,-.069),(s*(.442+.11*i),h+1.23,.094),.017,"edge",11)
    for i in range(7):
        a=i/6
        x,y,z=panel(a,1)
        m.tube([(x,y-.053,z),(x,y+.116,z+.013),(x,y+.188+.119*(i%2),z-.031)],
               [.041,.071,.006],"brass" if i%2 else "gold",6,True)
    m.gem((0,2.276,-.119),.077,.238,"ember")
    m.save("pinion","Ragged red organ shutters with hammered gold tracery")


def _limbs():
    m=Form()
    levels=[(0,y,0,r,r*.91) for y,r in (
        (-1.36,.121),(-1.312,.157),(-1.176,.126),(-.838,.079),(-.671,.095),
        (-.598,.217),(-.547,.231),(-.492,.217),(-.234,.29),(-.076,.277),(.1,.24),(.2,.109))]
    m.lathe(levels,["iron","gold","bone","bone","black","edge","brass","brocade",
                    "night","brass","gold"],20,lambda u,v:1+.077*cos(10*u*tau))
    for k in range(7):
        x,z=swing(k*tau/7)
        m.wire((.14*x,-.5,.14*z),(.089*x,-.83,.086*z),
               (.184*x,-1.04,.179*z),(.123*x,-1.329,.121*z),.018,
               "bone" if k%3 else "gold",9)
    m.orb((0,-1.337,0),(.171,.15,.148),"brass",10,6)
    m.save("humerus","Corroded shoulder mantlet over an exposed ivory humerus")
    m=Form()
    for side in (-1,1):
        m.tube([(side*.084,-.014,0),(side*.131,-.172,-.009),(side*.106,-.361,-.026),
                (side*.097,-.711,-.034),(side*.061,-1.218,.014),(side*.069,-1.392,.015)],
               [.094,.086,.055,.047,.052,.059],"bone",10)
        m.wire((side*.129,-.16,.071),(side*.138,-.471,.129),
               (side*.042,-.824,.092),(side*.079,-1.381,.074),.021,"lacquer")
    m.lathe([(0,y,0,r,r*.91) for y,r in
             ((-1.446,.102),(-1.344,.161),(-1.295,.162),(-1.229,.144),(-1.142,.156),
              (-1.086,.164),(-1.041,.16))],
            ["iron","gold","black","brass","edge","iron"],14)
    for k in range(7):
        x,z=swing(k*tau/7)
        m.gem((x*.148,-1.216,z*.143),.029,.109,"brass" if k%2 else "gold")
    m.save("radius","Twin forearm bones, scarlet tendons and a fluted wrist cuff")
    m=Form()
    m.lathe([(0,y,0,r,d) for y,r,d in ((-.222,.225,.067),(-.128,.223,.09),
                                      (.042,.193,.089),(.196,.118,.074),(.252,.093,.062))],
            ["iron","black","brass","bone"],11)
    for i in range(4):
        x=(i-1.5)*.117
        m.tube([(x*.37,.194,-.037),(x*.72,.055,-.074),(x,-.116,-.094),(x,-.183,-.038)],
               [.028,.032,.039,.037],"bone",7)
        m.orb((x,-.19,-.014),(.063,.061,.071),"gold",8,5)
    m.circlet((0,-.041,-.131),.09,.016,"brass",n=15)
    m.gem((0,-.031,-.148),.043,.087,"fire")
    m.save("palm","Articulated votive hand with a blazing palm seal")
    for j,length in enumerate((.286,.211,.165)):
        m=Form()
        r=(.052,.043,.036)[j]
        m.lathe([(0,-length,.008,r*.35 if j==2 else r*.77,r*.59),
                 (0,-.86*length,.012,r*.98,r*.93),(0,-.57*length,.022,r*.57,r*.62),
                 (0,-.201*length,.012,r*.65,r*.74),(0,-.136*length,.006,r,r),
                 (0,.021,0,r*.87,r*.84)],["brass","bone","bone","gold","iron"],7)
        if j==2:
            m.tube([(0,-.017,-.024),(0,-.113,-.013),(0,-.157,-.012),(0,-.203,-.063)],
                   [.034,.031,.023,.004],"brass",6)
        m.save("digit"+str(j),"One crowned phalanx of a bell ringer")
    m=Form()
    m.lathe([(0,y,z,w,d) for y,z,w,d in
             ((.029,-.076,.197,.366),(.089,-.076,.211,.389),(.136,-.087,.215,.377),
              (.199,-.044,.214,.324),(.336,.021,.168,.182),(.61,.018,.14,.16),(.777,.04,.18,.18))],
            ["black","brass","iron","brass","iron","black"],13)
    for j in range(3):
        m.tube([(-.145,.147+j*.033,-.31+j*.094),(0,.205+j*.045,-.36+j*.108),
                (.145,.147+j*.033,-.31+j*.094)],.027,"gold",6)
    m.save("foot","Dark ceremonial boot with an articulated brass toe")


def _pendants():
    m=Form()
    # Hanging reeds and frayed fabric pivot from each elbow.
    for i in range(5):
        h=.68+.33*sin(1.81*i)+.19*(i%2)
        x=(i-2)*.076
        def strip(u,v):
            return (x*(1+.33*v)+(u-.5)*(.105-.046*v)+.065*sin(5*v+i),
                    -.106-h*v+(.086*cos(tau*u+i))*v**4,
                    .028+.162*v+.12*sin(2.4*v+i)+.017*cos(tau*u))
        m.grid(strip,4,8,"night" if i%2 else "silk",back=True,reverse=True)
        m.tube([strip(.048,j/8) for j in range(9)],.009,"brass",5)
    m.tube([(0,0,0),(0,-.37,-.077),(.02,-.797,.022)],.015,"brass",6)
    m.bell((.02,-.992,.022),.139)
    m.save("sleeve","Tattered velvet and a funeral bell hung from the elbow")
    m=Form()
    for j in range(5):
        path=bezier((.022*(j-2),0,0),(.31*sin(j),-.473,.08),(.24*cos(j),-1.576,.46),
                    (.14*sin(j*3),-2.22-.39*cos(j*1.35),1.031+.24*sin(j*3)),17)
        m.tube(path,[.005+(.043-.004*j)*(1-i/17) for i in range(18)],
               "lacquer" if j%2==0 else "black",6)
        m.gem(path[-2],.023,.074,"brass")
    m.save("tendril","A trailing sheaf of wire and lacquered tendons")
    m=Form()
    m.tube([(0,0,0),(.012,-.32,0),(0,-.643,0)],.008,"brass",5)
    for j in range(5):
        m.orb((0,-.108*j,0),(.023,.037,.023),"brass" if j%2 else "edge",6,4)
    m.bell((0,-.828,0),.141)
    m.save("bell","A cracked bell on a string of old gilt beads")


def _parts():
    # Keep the face and both palms addressable as effect anchors.
    yield 300,"choirbox",7
    yield 301,"choir",0
    yield 390,"furnace",23
    yield 302,"mask_l",6
    yield 303,"mask_r",6
    yield 304,"hour",6
    yield 305,"minute",7
    yield 306,"veil",0
    yield 307,"choircoat",0
    for i in range(2):
        yield 310+i,"palm",10
        yield 312+i,"humerus",0
        yield 314+i,"radius",0
        yield 316+i,"sleeve",0
        yield 318+i,"foot",0
        for finger in range(5):
            for j in range(3):
                yield 320+15*i+3*finger+j,"digit"+str(j),0
        for j in range(3):
            yield 350+3*i+j,"pinion",6
        yield 356+i,"pipes",0
        yield 358+i,"bell",0
    for j in range(12):
        yield 378+j,"gore",0
        yield 360+j,("stole","fold","vow","fold","fold","vow","fold","vow","fold","fold","vow","fold")[j],0
    for j in range(6):
        yield 372+j,"tendril",0


def build(root:Path,lines:list[str]):
    """Add the Cantor's independent pose bodies to the outdoor bell tower."""
    art.MODELS=root/"models"
    art.MODELS.mkdir(exist_ok=True,parents=True)
    atlas()
    _mask(-1)
    _mask(1)
    _revelation()
    _dial()
    _torso()
    _vestments()
    _organ()
    _pinion()
    _limbs()
    _pendants()
    for ident,name,glow in _parts():
        lines += [f"{ident}.body static",f"{ident}.collision off",f"{ident}.shape ball .04",
                  f"{ident}.position 0 -29 0",f"{ident}.model models/can_{name}.gltf"]
        if glow:
            lines.append(f"{ident}.emission {glow} {glow*.109:.4g} {glow*.022:.4g} mask")
