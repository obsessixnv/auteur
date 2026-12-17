"""The Hollow Cantor, a walking reliquary built around a split porcelain death mask."""
from math import cos, pi, sin, tau
from pathlib import Path

from cantor_gold import Shrine as Form, art, add, swing, bezier, path
from cantor_glaze import paint
from cantor_visage import head
from cantor_hands import hands
from cantor_cloth import vestments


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
        m.setting((s*.81,.26,-.256),.108,.163,"garnet",13,.019)
        for k in range(7):
            a=.21+k*tau/7
            m.bead((s*.81+.161*cos(a),.26+.161*sin(a),-.246),.014,"edge",6)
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
    m.setting((0,-.089,-.506),.085,.177,"garnet",16,.014)
    m.rose((0,-.089,-.564),.031,.134,.021,"ember")
    for s in (-1,1):
        m.links(lambda t:(s*(.274+.336*t),-.219+.324*t-.086*sin(pi*t),
                           -.453+.154*t-.038*sin(t*pi)),7,.007)
        m.links(lambda t:(s*(.182+.544*t),-.243+.365*t-.222*sin(pi*t),
                           -.474+.144*t-.064*sin(t*pi)),9,.006)
    for i in range(6):
        x=.073*sin(i*1.6)
        m.gem((x,-.39-.073*i,-.435+.008*i),.029,.056,"edge" if i%2 else "gold")
    m.save("choirbox","Hollow rib cage, orphrey collar and gilded clockwork heart")


def _belt():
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

    # This dark inner return fills the centre of the robe during a step.
    # Its orientation remains the bearing of the entire reliquary.
    m=Form()
    m.lathe([(0,y,0,r,r*.91)for y,r in ((.211,.396),(.29,.437),
             (.378,.473),(.486,.465),(.551,.386))],"night",18)
    m.save("lining","Dark return inside the lower train")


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
        m.orb((x,y+h+.002,z),(r,.005,r),"jet",10,4)
        for k in range(3):
            b=h*(.387+.174*k)
            m.tube(path(12,lambda t:(x+r*1.03*sin(t*tau),y+b+.026*cos(3*tau*t),
                                      z-r*1.03*cos(t*tau))),.006,"gold",4)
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


def _joints():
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
    m.lathe([(0,y,z,w,d) for y,z,w,d in
             ((.029,-.076,.197,.366),(.089,-.076,.211,.389),(.136,-.087,.215,.377),
              (.199,-.044,.214,.324),(.336,.021,.168,.182),(.61,.018,.14,.16),(.777,.04,.18,.18))],
            ["black","brass","iron","brass","iron","black"],13)
    for j in range(3):
        m.tube([(-.145,.147+j*.033,-.31+j*.094),(0,.205+j*.045,-.36+j*.108),
                (.145,.147+j*.033,-.31+j*.094)],.027,"gold",6)
    m.save("foot","Dark ceremonial boot with an articulated brass toe")


    m=Form()
    m.tube([(0,0,0),(.012,-.32,0),(0,-.643,0)],.008,"brass",5)
    for j in range(5):
        m.orb((0,-.108*j,0),(.023,.037,.023),"brass" if j%2 else "edge",6,4)
    m.bell((0,-.828,0),.141)
    m.tube(path(16,lambda t:(.135*sin(t*tau),-.807,-.135*cos(t*tau))),.009,"edge",5)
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
    yield 399,"lining",0
    for i in range(2):
        yield 308+i,"lens",7
        yield 310+i,"palm",10
        yield 391+i,"lid",0
        yield 393+i,("keys_l","keys_r")[i],0
        yield 395+i,"sashes",0
        yield 397+i,"fringe",0
        yield 312+i,"humerus",0
        yield 314+i,"radius",0
        yield 316+i,"sleeve",0
        yield 318+i,"foot",0
        for finger in range(5):
            for j in range(3):
                name="thumb" if finger==4 else "signet" if finger==2 and j==0 else "digit"
                yield 320+15*i+3*finger+j,name+str(j),0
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
    paint()
    head()
    _dial()
    _torso()
    _belt()
    vestments()
    _organ()
    _joints()
    hands()
    for ident,name,glow in _parts():
        lines += [f"{ident}.body static",f"{ident}.collision off",f"{ident}.shape ball .04",
                  f"{ident}.position 0 -29 0",f"{ident}.model models/can_{name}.gltf"]
        if glow:
            lines.append(f"{ident}.emission {glow} {glow*.109:.4g} {glow*.022:.4g} mask")
