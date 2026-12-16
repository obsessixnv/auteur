"""The west bell, the rooks and Elian's mechanical nightingale.

The carillon uses the summit's patinated brass and stone. The automaton
uses the pilgrim's enamel, gilt, gems and scarlet silk. Only the Funeral
Road has these pieces. All visible motion is posed in overture.ts.
"""
from math import cos, pi, sin, tau

from oculus_mesh import Cast, bezier
import oculus_surface
from pilgrim_mesh import Piece, add, sub, mul, unit, cross, lerp, arc, X, Y, Z
from workshop import art


def feather(m,a,b,curve,w,finish,shaft=None,*,plane=Y):
    """Cupped overlapping vanes with a tapered central quill, in mm."""
    row=[]
    across=unit(cross(sub(b,a),plane))
    for t,height in [(0,.18),(.23,.82),(.52,1),(.8,.71),(.965,.31),(1,.024)]:
        v=add(lerp(a,b,t),mul(curve,4*t*(1-t)))
        row.append([add(v,add(mul(across,w*height*k),mul(plane,w*height*h)))
                    for k,h in [(-1,-.19),(-.07,0),(.03,.033),(.94,-.32)]])
    m.grid(row,finish,back=finish)
    if shaft:
        m.line([r[2] for r in row[:-1]],[w*k for k in (.06,.073,.064,.045,.02)],shaft,4)


def bird_chest(m):
    m.loft([(-38,6,9,0,-15),(-34,17,25,0,-12),(-22,29,44,0,-5),(-8,34,56),
            (8,33,57,0,3),(18,28,44,0,1),(26,20,37,0,-7),(32,13,16,0,-23)],
           "gold",28)
    # The seams curve around a hollow enamel breast, enclosing one light.
    m.bead((0,-7,-37),(28,29,19),"enamel",24,12)
    m.ellipse((0,-7,-50),19,21,2.1,"bronze")
    m.ellipse((0,-7,-53),15,17,1.3,"gold")
    m.gem((0,-7,-55),9,15,7,"glint",n=12)
    for s in (-1,1):
        m.line(arc((0,-30,-44),(30*s,-2,-37),(0,15,-51)),1.4,"gold")
        for i in range(5):
            y=16-6.2*i
            m.line(arc((s*(27-i*.6),y,-31),(s*(42-i*.4),y-6,9),
                       (s*(20-i*.7),y-5,39),7),1.04,"copper",5)
        for i in range(4):
            m.line(arc((s*(11+i*3.1),19,-32),(s*(8+5*i),31,13),
                       (s*(5+4*i),11,51),8),1,"opal" if i%2 else "gold",6)
            m.bead((s*(11+i*3),-21+i*6,-48+i*1.1),2.1,"glint",7)
        m.bead((s*29,10,-10),(7,12,12),"bronze",14,7)
        m.bead((s*34,10,-10),(5,7,7),"ruby",12,5)
        # Chased feathers spreading around the hinge.
        for j in range(7):
            a=(s*31,-4-j, -25+j*1.1)
            b=(s*42,-9-j*1.5,2+j*4)
            c=(s*(19-j*.4),-12+j*4,24+j*3.4)
            m.line(arc(a,b,c,8),[1.2,1.3,1.6,1.6,1.3,1.2,1,.68,.4],
                   "gold" if j%2 else "copper",6)
        for j in range(4):
            line=arc((s*(15+j*2),-25,-36),(s*(36+j*2),-13,-36),
                     (s*31,-3,-19+j*2))
            m.line(line,1.26,"opal" if j%2 else "brass",6)
    for j in range(3):
        m.oval_band((0,21+4*j,-31),24-j,24-j,3.8,"scarf" if j!=1 else "silk",28)


def bird_head(m):
    m.loft([(-19,13,17,0,1),(-11,20,23,0,2),(-2,24,26),(8,25,28),
            (17,23,25),(23,19,21,0,3),(27,12,16,0,6),(29,6,10,0,7)],
           "mask",30)
    for s in (-1,1):
        # The dark border and tiny reflection keep the eyes readable when
        # the glass and metal pick up different highlights in flight.
        m.bead((s*21,8,-11),(4.1,10,13),"enamel",18,7)
        m.bead((s*21.6,8,-12),(4.8,7.2,7.4),"gold",18,7)
        m.bead((s*23,8,-12),(4.8,5.9,5.9),"pitch",18,7)
        m.bead((s*26.8,9.5,-13.6),1.27,"glint",10,5)
        m.line([(13*s,12,-24),(22*s,17,-11),(22*s,14,9),(16*s,11,22)],1.27,"brass",6)
        for j in range(3):
            m.line(arc((s*22,3-j*3,-5),(s*26,9-j*3,11),
                       (s*17,10-j*5,22)),1.02,"gold" if j!=1 else "bronze",5)
        for j in range(3):
            feather(m,(5*s,21,-4),(s*(11+7*j),32-j*4,50-j*4),(s*2,8,1),
                    4.7,"gold" if j==0 else "silver","iris")
    m.line([(0,3,-23),(0,3,-33),(0,0,-48)],[8,5,.3],"brass",10)
    m.line([(0,7,-24),(0,7,-33),(0,1,-46)],[4,2,.22],"gold",8)
    m.line(arc((0,9,-26),(0,30,-15),(0,29,9)),1.3,"gold")
    m.gem((0,16,-24),3.7,6,1.6,"iris",side=-1)


def bird_jaw(m):
    m.line([(0,-2,2),(0,-2,-9),(0,-3,-23)],[6,4,.34],"gold",8)
    m.line([(0,1,-2),(0,1,-15)],[4,.3],"ember",6)


def songwing(m,s,outer):
    if outer:
        m.line([(-4*s,0,0),(19*s,4,-3),(53*s,3,7),(82*s,-4,18)],
               [5,4.2,3.1,1.1],"gold",8)
        for k in range(10):
            # Each feather overlaps the next in the folded pose.
            end=(s*(112-8.3*k-.22*k*k),1-1.6*k,24+8.8*k-.41*k*k)
            a=(s*(53-6.1*k),2-.5*k,8+.23*k)
            feather(m,a,end,(4*s,6,-5),7.2,("chrome","mask","gold","mask")[k%4],"opal")
        for i in range(6):
            feather(m,((47-8*i)*s,4,8),(s*(65-10*i),3-i,32+i*2),
                    (2*s,4,0),6,"brass" if i%2 else "silver","gold")
    else:
        m.line([(0,0,0),(31*s,1,11),(54*s,2,-1),(68*s,1,-4)],
               [10,7,6.5,4.3],"brass",9)
        for j in range(9):
            feather(m,(s*(64-7.9*j),1,0),(s*(77-9*j),-9,68-j*3.1),
                    (s*4,7,1),7.8,"silver" if j%2 else "mask","gold")
        for j in range(8):
            feather(m,(s*(56-7*j),4,2),(s*(61-7.6*j),7-j,34-j),
                    (s*1.7,6,2),5.6,"gold" if j%2 else "brass","opal")
        m.bead((s*8,1,1),(12,11,11),"enamel",12,7)
        m.bead((s*16,6,-3),(5,6,6),"gold")
        m.bead((s*17,9,-4),(4,5,4),"iris")


def songtail(m):
    for i in range(-4,5):
        feather(m,(i*2,0,0),(i*10,-i*i*.31,93-2*abs(i)),(0,4,i),
                8,("chrome","brass","silver","gold")[i%4],"iris")
    for s in (-1,1):
        feather(m,(s*8,5,3),(s*34,1,122),(0,3,-4),5.2,"scarf","amber")


def songfeet(m):
    for s in (-1,1):
        m.line([(11*s,2,0),(12*s,-14,9),(11*s,-27,-3)],[2.5,1.6,1.2],"brass",7)
        for i in (-1,0,1):
            m.line([(11*s,-27,-3),(11*s+4*i,-26,-11),(11*s+4*i,-32,-14)],
                   [1.1,.71,.24],"gold",6)
        m.line([(11*s,-27,-3),(12*s,-26,5),(12*s,-31,9)],[1,.81,.21],"gold",5)


def rook(m):
    """Rooks seen against the eclipse, with distinct beaks and ragged tails."""
    m.loft([(-70,31,77),(-49,59,126),(-18,83,164),(32,71,180,0,12),
            (63,47,146,0,22),(79,21,83,0,17)],"flock",10)
    m.bead((0,53,-139),(51,56,72),"glove",10,5)
    m.line([(0,51,-175),(0,47,-228),(0,31,-259)],[30,16,.47],"sole",7)
    for i in range(-3,4):
        feather(m,(11*i,9,85),(33*i,-17,314-i*i*3),(i,14,2),24,"sole")


def blackwing(m,s):
    m.line([(0,0,0),(209*s,22,-18),(344*s,14,-63),(427*s,8,-47)],
           [43,27,19,6],"flock",5)
    for i in range(12):
        feather(m,(i*29*s,10,-11-4*i),((56+46*i)*s,7-i*4,171-1.22*i*i),
                (s*17,22,-7),32,"void" if i%3 else "glove")
    for j in range(5):
        feather(m,((268+j*26)*s,9,-50),((484+14*j)*s,-18+j*6,33-j*26),
                (s*14,12,-9),17,"sole")


# Metres from the trunnion. A real hollow shell and separate clapper
# leave a small perch just inside the sound bow.
WEST=(-16.8,11.4,47.5)


def bell(m):
    m.lathe(0,0,[(-2.218,.94,"bronze"),(-2.23,1.05,"bronze"),(-2.212,1.10,"brass"),
        (-2.161,1.109,"gold"),(-2.147,1.101,"brass"),(-2.095,1.038,"bronze"),
        (-2.019,.972,"bronze"),(-2.014,.982,"gold"),(-1.992,.966,"gold"),
        (-1.953,.936,"patina"),(-1.921,.921,"bronze"),(-1.903,.919,"gold"),
        (-1.764,.845,"bronze"),(-1.743,.844,"gold"),(-1.642,.79,"bronze"),
        (-1.375,.704,"bronze"),(-1.078,.636,"bronze"),(-.83,.618,"bronze"),
        (-.819,.647,"brass"),(-.777,.651,"gold"),(-.768,.629,"brass"),
        (-.686,.62,"patina"),(-.676,.644,"gold"),(-.664,.633,"brass"),
        (-.591,.607,"bronze"),(-.506,.546,"bronze"),(-.437,.427,"bronze"),
        (-.38,.26,"brass"),(-.349,.098,"bronze"),(-.507,.083,"bronze"),
        (-.529,.243,"bronze"),(-.647,.466,"iron"),(-.851,.494,"bronze"),
        (-.884,.514,"gold"),(-1.156,.53,"patina"),(-1.404,.59,"bronze"),
        (-1.634,.658,"bronze"),(-1.682,.687,"gold"),(-1.859,.757,"bronze"),
        (-1.893,.774,"brass"),(-2.093,.866,"bronze"),(-2.118,.868,"gold"),
        (-2.176,.925,"brass"),(-2.218,.94,"gold")],64,caps=False)
    m.pipe((-2.08,0,0),(2.08,0,0),.073,"iron",16)
    m.box((0,-.071,0),(1.72,.303,.324),"iron")
    for s in (-1,1):
        m.box((s*.44,-.079,0),(.125,.36,.372),"brass")
        m.pipe((s*.49,-.103,0),(s*.261,-.42,0),.086,"bronze")
    # Cantilevered perch. Only the small end passes under the bird's feet.
    m.pipe((-.045,-2.085,.658),(.224,-2.085,.658),.0042,"gold",9)
    m.tube([(.223,-2.085,.658),(.289,-2.078,.69),(.318,-2.041,.789)],
           .008,"brass",7)
    m.tube([(.141,-2.085,.658),(.213,-2.066,.667),(.25,-1.978,.789)],
           .004,"brass",7)
    for x in (-.044,.045,.112,.166,.223):
        m.lathe(x,.658,[(-2.095,.003,"brass"),(-2.085,.009,"gold"),
                         (-2.076,.003,"brass")],6)


def ornament(m):
    for i in range(12):
        with m.at(0,0,0,tau*i/12):
            m.tube([(-.154,-1.645,.782),(-.137,-1.398,.691),
                    (-.096,-1.178,.656),(0,-.963,.641),
                    (.096,-1.178,.656),(.137,-1.398,.691),(.154,-1.645,.782)],.018,"brass",6)
            m.tube([(0,-1.518,.759),(0,-1.321,.698),(0,-1.082,.641)],.024,"brass",7)
            m.pipe((-.093,-1.293,.697),(.093,-1.293,.697),.016,"gold",6)
            for s in (-1,1):
                m.pipe((0,-1.494,.773),(s*.074,-1.363,.723),.013,"brass",5)
                m.pipe((s*.052,-1.765,.844),(0,-1.898,.921),.014,"gold",6)
            m.lathe(0,.745,[(-1.96,.002,"brass"),(-1.898,.036,"gold"),
                            (-1.839,.005,"brass")],5)
            m.tube([(-.115,-1.645,.702),(0,-1.167,.555),
                    (.115,-1.645,.702)],.011,"brass",6)
            m.pipe((0,-1.921,.788),(0,-2.075,.86),.018,"brass",5)


def clapper(m):
    m.lathe(0,0,[(-2.019,.017,"gold"),(-1.903,.139,"bronze"),(-1.86,.119,"brass"),
                  (-1.764,.054,"iron"),(-1.663,.05,"iron"),(-1.637,.119,"gold"),
                  (-1.55,.18,"patina"),(-1.433,.197,"bronze"),(-1.398,.193,"brass"),
                  (-1.292,.149,"bronze"),(-1.186,.066,"iron"),(-1.137,.093,"gold"),
                  (-1.079,.054,"bronze"),(-.312,.05,"iron"),(-.226,.114,"bronze"),
                  (-.174,.097,"gold"),(-.064,.053,"iron"),(.107,.054,"iron")],32)
    for i in range(8):
        with m.at(0,0,0,tau*i/8):
            m.tube([(0,-1.289,.149),(0,-1.392,.196),(0,-1.521,.186),
                    (0,-1.647,.109)],.008,"gold",6)


def wheel(m):
    # The rope rides the channel in the outer face of the flywheel.
    with m.at(1.352,0,0,pi/2):
        m.ring(0,0,[(.828,-.07,"iron"),(.828,.07,"bronze"),(.864,.081,"gold"),
                (.927,.076,"brass"),(.927,.04,"brass"),(.909,.034,"bronze"),
                (.909,-.034,"bronze"),(.927,-.04,"brass"),(.927,-.076,"gold"),
                (.828,-.07,"bronze")],48)
        m.pipe((0,0,-.14),(0,0,.14),.144,"brass",16)
        for i in range(12):
            t=tau*i/12
            m.pipe((0,0,0),(.855*cos(t),.855*sin(t),0),.033,"iron",8)
            m.pipe((.81*cos(t),.81*sin(t),0),(.624*cos(t+.27),.624*sin(t+.27),0),
                   .017,"brass",6)
            m.pipe((.861*cos(t),.861*sin(t),-.094),(.861*cos(t),.861*sin(t),.102),
                   .021,"brass",6)
        rope=[(-.936*cos(t*.067),.936*sin(t*.067),0)for t in range(51)]
        m.tube(rope,.032,"bone",6)


def rope(m):
    # The standing line includes individually laid strands. Its swinging
    # lower bight and whipped red grip turn separately at the whipping.
    m.pipe((0,0,0),(0,3.54,0),.023,"wax",8)
    for i in range(4):
        points=[]
        for j in range(144):
            t=j*.425+i*pi/2
            points.append((.018*sin(t),j*3.54/143,.018*cos(t)))
        m.tube(points,.013,"bone" if i%2 else "wax",4)


def pull(m):
    m.lathe(0,0,[(-.655,.016,"wine"),(-.622,.049,"wine"),(-.578,.044,"gold"),
                 (-.417,.058,"wine"),(-.207,.051,"wine"),(-.185,.063,"gold"),
                 (-.133,.06,"brass"),(-.112,.045,"gold"),(-.024,.033,"wax"),
                 (.053,.047,"wine"),(.085,.035,"gold")],14)
    for i in range(11):
        y=-.573+i*.033
        m.lathe(0,0,[(y,.051,"wine"),(y+.009,.059,"bronze" if i%5==1 else "wine"),
                     (y+.023,.055,"wine")],12,caps=False)
    for i in range(3):
        curve=[(0,-.575,-.008*i),(-.079,-.712,-.009*i),
               (-.113,-.818,-.01*i),(-.116,-.937,-.011*i),
               (-.097,-1.018,-.012*i),(-.056,-1.056,-.011*i),(0,-1.067,-.01*i),
               (.062,-1.057,-.009*i),(.107,-1.012,-.009*i),
               (.121,-.929,-.009*i),(.118,-.806,-.008*i),
               (.083,-.714,-.008*i),(0,-.575,-.008*i)]
        m.tube(curve,.022,"wax" if i==0 else "bone",9)
    for s in (-1,1):
        m.tube([(0,-.526,.039),(.11*s,-.62,.092),(.064*s,-.773,.102),
                (.069*s,-.827,.174)],.021,"wine",6)


def gallery(m):
    """A small campanile overlooks the left parapet, clear of the chase view."""
    for side in (-1,1):
        m.box((side*2.174,-18.48,0),(1.15,27,3.83),"nero")
        m.arch(0,-29,1.622,-7.433,-5.154,
               [(0,side*1.72,"iron"),(.08,side*1.954,"bone"),
                (.21,side*2.023,"slate"),(.33,side*1.904,"brass")],8)
    for y,h,d,mat in [(-5.41,.63,5.32,"nero"),(-5.06,.18,5.68,"bone"),
                      (-4.882,.19,6.292,"slate"),(-4.689,.278,6.134,"nero")]:
        m.box((0,y,0),(d,h,d),mat)
    for j in range(8):
        for i in range(8):
            m.box(((i-3.5)*.775,-4.523,(j-3.5)*.775),(.769,.118,.769),
                  "nero" if (i+j)%3 else "slate")
    for s in (-1,1):
        x=s*2.171
        m.lathe(x,0,[(-4.473,.572,"bone"),(-4.139,.548,"slate"),
                      (-4.078,.531,"bone"),(-3.957,.438,"nero"),(-3.221,.362,"nero"),
                      (-3.142,.403,"bone"),(-3.041,.344,"brass"),(-.602,.324,"slate"),
                      (-.464,.394,"bone"),(-.341,.487,"nero"),(-.303,.449,"brass"),
                      (.371,.421,"slate"),(.482,.503,"bone"),(.52,.441,"brass"),
                      (.82,.413,"nero"),(1.712,.352,"slate"),(1.871,.432,"bone"),
                      (1.971,.412,"brass"),(2.917,.006,"nero")],10)
        for t in range(8):
            a=t*pi/4
            u,v=.361*sin(a),.361*cos(a)
            m.pipe((x+u,-3.031,v),(x+u,-.445,v),.069,"nero",6)
            m.pipe((x+u,-2.889,v),(x+u,-2.727,v),.083,"brass",6)
            m.pipe((x+u,-1.082,v),(x+u,-.873,v),.08,"brass",6)
        for z in (-1,1):
            m.span((x,-2.825,.184*z),(x,-4.414,1.935*z),.347,.243,"iron")
            m.pipe((x,-1.995,.123*z),(x,-2.266,.973*z),.056,"iron",7)
            m.pipe((x,-2.407,.205*z),(x,-2.266,.973*z),.038,"brass",7)
            m.pipe((x,-2.27,.973*z),(x,-2.673,.973*z),.012,"brass",6)
            m.lathe(x,.973*z,[(-3.24,.027,"gold"),(-3.148,.163,"bronze"),
                    (-3.07,.153,"gold"),(-2.801,.123,"flame"),
                    (-2.766,.164,"brass"),(-2.662,.046,"bronze")],6)
    m.arch(0,.554,1.837,1.123,3.854,
           [(0,-.331,"nero"),(0,.315,"slate"),(.073,.383,"brass"),(.13,.351,"bone"),
            (.271,.426,"nero"),(.377,.32,"slate"),(.534,.347,"brass"),
            (.682,.387,"slate"),(.682,-.334,"nero"),(0,-.331,"slate")],13)
    for z in (-1,1):
        with m.at(0,0,0,pi if z<0 else 0):
            m.ring(0,2.833,[(.41,.058,"bronze"),(.41,.164,"gold"),
                   (.491,.179,"bone"),(.551,.091,"brass"),(.567,-.051,"iron")],32)
            for i in range(8):
                t=i*tau/8
                m.pipe((0,2.833,.128),(.453*sin(t),2.833+.459*cos(t),.128),
                       .019,"brass",5)
    for s in (-1,1):
        m.span((s*2,.511,.093),(s*.726,2.562,.093),.114,.114,"iron")
        m.span((s*2,.487,-.097),(s*.613,2.691,-.097),.109,.117,"bronze")
    m.lathe(0,0,[(3.882,.171,"nero"),(4.642,.189,"slate"),(4.741,.223,"gold"),
                 (5.583,.008,"brass")],8)


def candles(m):
    for x,z,number in [(-1.842,1.297,17),(1.915,.698,9),(.782,1.357,9),
                       (-.831,-1.014,15),(1.746,-.762,11)]:
        for i in range(number):
            r=.026+.019*(.5+.5*sin(i*1.343))
            h=.106+.53*(1-i/number)**2+.057*cos(i*2.7)
            u=x+.126*i**.5*cos(2.39*i)
            v=z+.126*i**.5*sin(2.39*i)
            m.lathe(u,v,[(-.06,r,"bone"),(.047,r*1.2,"wax"),(h,r,"wax"),
                         (h+.008,r*.74,"bone"),(h+.011,.007,"wax"),
                         (h+.046,.006,"iron"),(h+.09,.018,"flame"),
                         (h+.177,.001,"flame")],6)


def silk(m,tip):
    """Each link carries a thread of metal along one hand-stitched edge."""
    def ribbon(t,u):
        w=(10.7-5.8*t if tip else 11)
        return w*u,1.3*sin(7*t+2*u)+1.4*u*u,47*t-(t**6*9*(1-abs(u)) if tip else 0)
    rows=[[ribbon(i/9,j/2-1) for j in range(5)] for i in range(10)]
    m.grid(rows,"scarf",back="silk")
    for s in (-1,1):
        m.line([ribbon(i/9,s*.82)for i in range(10)],.39,"gold",4)


def filament(m):
    """A broken spiral of near-weightless dust, wound along the Z axis."""
    for i in range(42):
        t=i/41
        a=2.1*pi*t
        r=2+24*t*t
        p=(r*cos(a),r*sin(a),128*t)
        w=(.38+.34*sin(i*.88)**2)*(1-.66*t)
        m.bead(p,(w,w,2*w),"glint" if i%5 else "amber",4,3)


def motes(m):
    """The little flecks of gold wire that hang in the bird's wake."""
    for i in range(18):
        x,y,z=81*sin(37.1*i),47*cos(11.9*i),103*sin(2.664*i)
        m.bead((x,y,z),(.68+.48*cos(i),1.27,1.08),"glint" if i%4 else "gold",5,3)


def build(site):
    if site.index!=0:
        return
    directory=site.root/"models"
    oculus_surface.prepare(directory)
    art.MODELS=directory
    for name in (bell,ornament,wheel,clapper,gallery,rope,pull,candles):
        part=Cast()
        name(part)
        part.save("west_"+name.__name__,"The west carillon, "+name.__name__)
    # Permanent scenery, including the bell at rest.
    x,y,z=WEST
    site.emit("oculus_west_gallery",WEST,glow=(6.1,2.7,1.197))
    site.emit("oculus_west_candles",(x,y-4.457,z),glow=(9.21,4.52,1.329))
    for j,(name,p) in enumerate([("bell",WEST),("ornament",WEST),("wheel",WEST),
            ("clapper",(x,y-.551,z)),("rope",(x+1.352,y-2.861,z+.938)),
            ("pull",(x+1.352,y-2.861,z+.938))]):
        site.emit("oculus_west_"+name,p,key=14000+j)
    # Road-only animated elements leave the frame when the film ends.
    dark=(0,-96,0)
    for j,light in enumerate([(1,.54,.198,17360,5.84),(1,.487,.219,13280,4.76)]):
        site.emit(None,dark,key=14006+j,size=(.01,)*3,light=light)
    nightingale(site,rooks=True)
    site.lines.append("value.overture_live 0")


def nightingale(site,*,rooks=False):
    """Both ends of the story use the same articulated bird and materials."""
    directory=site.root/"models"
    art.MODELS=directory
    parts=[("song",bird_chest),("head",bird_head),("beak",bird_jaw),
           ("tail",songtail),("feet",songfeet),("motes",motes),
           ("silk",silk,False),("fork",silk,True),("filament",filament)]
    for s,suffix in ((-1,"l"),(1,"r")):
        parts.extend([("arm_"+suffix,songwing,s,False),
                      ("wing_"+suffix,songwing,s,True)])
        if rooks:
            parts.append(("rook_"+suffix,blackwing,s))
    if rooks:
        parts.append(("rook",rook))
    for name,make,*args in parts:
        if (directory/("pil_bird_"+name+".gltf")).exists():
            continue
        part=Piece()
        make(part,*args)
        part.save("bird_"+name,"The borrowed song, "+name.replace("_"," "))

    dark=(0,-96,0)
    for j,name in enumerate(("song","head","beak","tail","feet","arm_l","wing_l","arm_r","wing_r")):
        site.emit("pil_bird_"+name,dark,key=14008+j,glow=(7.85,4.26,1.68))
    site.emit(None,dark,key=14017,size=(.001,)*3,light=(1,.716,.299,520,1.38))
    for j in range(5):
        site.emit("pil_bird_motes",dark,key=14018+j,glow=(6.9,5.3,3.2))
    for i in range(17 if rooks else 0):
        for j,name in enumerate(("rook","rook_l","rook_r")):
            site.emit("pil_bird_"+name,dark,key=14023+i*3+j)
    site.emit(None,dark,key=14074,size=(.001,)*3,light=(.275,.686,1,1060,1.79))
    for j in range(4):
        site.emit("pil_bird_fork" if j==3 else "pil_bird_silk",dark,key=14075+j)
    for j in range(3):
        site.emit("pil_bird_filament",dark,key=14079+j,glow=(9.24,6.17,2.52))
