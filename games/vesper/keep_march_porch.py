"""The wake passes through the archivolts into the lantern court of the ward."""
from math import cos,pi,sin,tau

import keep_portal
from keep_mesh import fleche,lancet,pointed
from keep_march_quarry import Quarry,stretchers
from keep_march_grille import archivolts,pin
from keep_march_patina import quarries
from keep_march_ranges import vault


def narthex():
    """Coursed stone continuous through the tunnel and onto the rising street."""
    m=Quarry(916)
    # The outer jambs surround the full five-metre opening of the grille.
    arc=[(2.5,-.32)]+pointed(2.5,4,8,n=14)
    for sign in (-1,1):
        for (u,y),(v,h) in zip(arc,arc[1:]):
            for z,side in ((0,1),(-4,-1)):
                edge=[(sign*u,y,z),(sign*6.4,y,z),(sign*6.4,h,z),(sign*v,h,z)]
                m.face(edge[::sign*side])
        m.face([(sign*6.4,-.32,0),(sign*6.4,-.32,-4),(sign*6.4,8,-4),(sign*6.4,8,0)][::sign])
    m.arch(0,4,2.5,4,8,[(0,-4,''),(0,0,'')],14)
    for sign in (-1,1):
        with m.at(sign*2.5,0,-2,-sign*pi/2):
            # Leave each panel recessed behind the unobstructed five-metre reveal.
            reveal(m)
    m.box((0,11.67,-2),(12.8,7.34,4))
    for z,side in ((0,1),(-4,-1)):
        m.face([(-6.4,15.34,z),(6.4,15.34,z),(0,19.5,z)][::side])
    for sign in (-1,1):
        m.face([(sign*6.4,15.34,0),(sign*6.4,15.34,-4),
                (0,19.5,-4),(0,19.5,0)][::sign])
    # The choked street beyond the chapter boundary is seen through the grille.
    # The first slab abuts the far end of the actual walkable floor at -4.
    stair(m)
    m.box((0,1.121,-16.9),(9.287,1.346,7.32))
    m.box((0,7.291,-20.47),(12.211,14.993,1.763))
    for sign in (-1,1):
        m.box((sign*5.168,7.2,-11.308),(1.945,15,15.12))
        for j in range(5):
            z=-4.57-j*3.59
            m.box((sign*4.242,5.977,z),(.932,12.511,.721))
            m.box((sign*4.172,3.239,z),(.976,.376,.861),'sill')
            if j<4:
                with m.at(sign*3.776,0,z,-sign*pi/2):
                    stanchion(m,j,sign)
        for y in (6.636,11.313):
            m.box((sign*4.102,y,-11.474),(.868,.323,15.216))
    vault(m,0,-13.751,8.925,1.15,5.72,10.717,1.139)
    m.box((0,11.461,-13.765),(9.12,1.541,1.173))
    return m


def lantern(m,x,y,z):
    m.lathe(x,z,[(y-.991,.027,'gold'),(y-.861,.23,'iron'),
        (y-.783,.225,'gold'),(y-.233,.298,'ember'),(y-.197,.321,'gold'),
        (y-.143,.376,'iron'),(y,.054,'lead')],6)
    for j in range(6):
        a=tau*(j+.5)/6
        m.pipe((x+.227*sin(a),y-.82,z+.227*cos(a)),
               (x+.315*sin(a),y-.188,z+.315*cos(a)),.028,'iron',5)


def court(m):
    """Lantern-lit galleries behind the portcullis and a glimpse of the ascent."""
    for side in (-1,1):
        for j in range(4):
            with m.at(side*4.174,0,-6.163-j*3.562,-side*pi/2):
                foot=.46+(.0,.58,1.68,1.79)[j]
                lancet(m,0,0,foot,.949,5.711-foot,'amber' if j==2 else 'black')
                m.box((0,foot-.271,.09),(3.222,.227,.427),'stone')
                for i in (-1,1):
                    lancet(m,i*.692,0,7.174,.472,2.818,'red' if i+j==0 else 'amber',False)
            x=side*3.64
            z=-5.017-j*3.593
            m.pipe((x,4.517,z),(x-side*.639,4.263,z),.061,'iron',6)
            m.pipe((x,3.71,z),(x-side*.513,4.29,z),.054,'iron',6)
            lantern(m,x-.593*side,4.273,z)
    m.arch(0,1.534,3.627,5.72,10.717,[(0,-13.277,'black'),
        (.143,-12.945,'stone'),(.287,-12.968,'ivory'),(.392,-13.301,'shadow')],7)
    for sign in (-1,1):
        for j in range(7):
            x=2.651*sign
            y=.17+j*.276
            z=-8.284-j*.776
            m.lathe(x,z,[(y-.291,.238,'shadow'),(y+.041,.238,'stone'),
                (y+.179,.177,'ivory'),(y+.904,.129,'stone'),(y+1.013,.217,'ivory')],6)
        m.span((x,1.134,-8.126),(x,2.881,-13.278),.376,.224,'stone')
        lantern(m,x,2.13,-8.284)
        m.lathe(x,-8.284,[(1.132,.271,'stone'),(1.283,.228,'ivory')],6)
    # A covered turn into town. The street continues around it to either side.
    for j in range(5):
        h=(4.86,6.192,7.611,6.192,4.86)[j]
        x=(j-2)*1.712
        mat=('black','amber','red','amber','black')[j]
        lancet(m,x,-19.575,2.542,.599,h,mat)
        if j not in (0,4):
            quarries(m,x,-19.545,2.542,.599,2.542+h-1.031,mat)
            for k in range(5):
                y=2.936+k*1.127
                m.box((x,y,-19.42),(1.205,.039,.096),'gold' if k%2 else 'lead')
            for sign in (-1,1):
                m.pipe((x+.472*sign,2.635,-19.462),(x+.48*sign,h+1.516,-19.443),.043,'iron',6)

    for y,h,mat in ((1.85,.211,'shadow'),(2.059,.208,'stone'),(2.291,.184,'ivory')):
        m.box((0,y,-19.455),(9.366,h,.65),mat)


def screen():
    m=keep_portal.gable()
    # Seat the twelve bars of the wheel in the surround. Short horizontal
    # bonds tie the shallow ribs on the gable face back into the masonry.
    for j in range(12):
        a=tau*j/12
        h=13.07
        m.span((2.974*sin(a),h+2.974*cos(a),.19),
               (3.116*sin(a),h+3.116*cos(a),.19),.184,.149,'iron')
    for sign in (-1,1):
        for i,y in enumerate((9.733,11.377,14.618,15.158)):
            m.box((sign*4.456,y,.169),(1.159,.168 if i in (0,3) else .079,.509),
                  'stone' if i in (0,3) else 'lead')
    court(m)
    tapers(m)
    return m


def reliquary():
    m=keep_portal.pier()
    # Recess the ferrule below the small gilded clasp in the mantle.
    m.ring(0,3.294,[(.071,2.38,'iron'),(.071,2.599,'lead'),
           (.107,2.609,'iron'),(.118,2.387,'shadow')],12)
    # Hanging stone baldachin with a pierced frontal arcade.
    for y,h,d,mat in ((5.314,.198,1.333,'shadow'),(5.487,.134,1.541,'stone'),
                      (5.583,.079,1.674,'ivory'),(5.704,.159,1.532,'lead')):
        m.box((0,y,2.451),(d,h,1.372),mat)
    for j in (-1,0,1):
        x=j*.467
        m.arch(x,4.728,.183,4.858,5.251,[(0,2.727,'moss'),(0,3.163,'stone'),
           (.043,3.201,'ivory'),(.097,3.151,'stone'),(.109,2.691,'shadow')],5)
        m.lathe(x-.234,3.067,[(4.391,.012,'gold'),(4.606,.089,'lead'),
             (4.693,.074,'stone'),(4.841,.093,'ivory')],6)
    for sign in (-1,1):
        x=sign*.617
        m.lathe(x,2.716,[(-.037,.196,'moss'),(.333,.193,'stone'),
              (.497,.132,'ivory'),(.934,.107,'stone'),(1.194,.153,'lead')],6)
        m.span((x,5.628,3.081),(0,6.901,3.079),.094,.239,'stone')
        m.span((x,5.84,3.177),(0,7.067,3.17),.053,.089,'ivory')
        fleche(m,x,5.698,3.093,.204,2.06,'stone',6)
    m.pane(0,3.043,5.767,.471,5.884,6.743,'black',6)
    m.ring(0,6.073,[(.171,3.022,'shadow'),(.182,3.153,'lead'),
        (.214,3.155,'gold'),(.256,3.033,'moss')],16)
    fleche(m,0,6.771,3.061,.203,1.524,'stone',6)
    return m


def reveal(m):
    """Side chapel behind the door line. The masons returned its jambs in quoins."""
    m.box((0,.174,-.448),(3.987,1.002,.689),'shadow')
    m.box((0,3.74,-.448),(3.987,.519,.695),'shadow')
    # A stone tie runs through the pier just under each spring.
    m.box((0,3.713,-.191),(4.044,.154,.263),'slate')
    m.box((0,2.088,-.955),(3.299,3.211,.494),'black')
    for s in (-1,1):
        m.box((s*1.782,2.072,-.456),(.422,2.964,.713),'shadow')
        seams=(.656,.987,1.287,1.788,2.141,2.663,2.922,3.268,3.525)
        for i,(a,b) in enumerate(zip(seams,seams[1:])):
            u=.496 if i in (0,7) else .391
            mat=m.rng.choice(('sill','stone','stone','moss','stain'))
            m.stone(s*(1.998-u/2),(a+b)*.5,-.008-m.rng.random()*.025,
                    u,b-a-.013,.203,mat,.012,chip=.054)
    for i,(a,b) in enumerate(((-.091,.173),(.178,.384),(.39,.653),(3.534,3.983))):
        mats=('slate','moss','shadow') if i==0 else ('stone','stain','sill','moss')
        stretchers(m,-1.993,1.993,.5*(a+b),-.007,b-a-.005,.168,4+i%2,mats)
    # The upper joints and spandrels can be seen over the lancets.
    m.box((0,3.367,-.496),(3.449,.437,.472))
    for j in range(4):
        m.box(((j-1.5)*.995,2.927,-.549),(.317,.627,.582),'slate')


def stanchion(m,index,sign):
    """Masonry returns around an iron fork. Its oil lantern hangs below."""
    for y,h,mat in ((.187,.318,'moss'),(.436,.155,'sill'),(.674,.294,'stone'),
                    (1.121,.58,'stain'),(1.612,.349,'sill'),(2.139,.656,'stone'),
                    (2.727,.453,'moss'),(3.486,.111,'slate'),(3.852,.591,'stain'),
                    (4.382,.443,'stone'),(4.784,.332,'sill'),(5.302,.648,'stone')):
        m.stone(0,y,.051,.716,h,.142,mat)
    v=-sign*(.447+.003*index)
    m.stone(v,4.104,.038,.291,1.179,.542,'stain',.022,chip=.031)
    m.stone(v,4.104,.094,.186,.984,.21,'iron',.016,chip=.046,edge='lead')
    for y in (3.716,4.511):
        m.box((v,y,.12),(.146,.159,.178),'iron')
        pin(m,v,y,.218,.048)
    for y in (3.972,4.255):
        pin(m,v,y,.094,.041,'lead')


def stair(m):
    """Beyond the walk surface a raised drain meets the first broken flagstones."""
    m.box((0,-.441,-6.11),(11,.778,4.22),'shadow')
    # A grate straddles the change from setts to flags, clear of the moving doors.
    for d,stone in ((4.073,'slate'),(4.368,'sill')):
        stretchers(m,-4.21,4.21,d,.004,.142,.133,10,(stone,),
                   flat=True,bevel=.009,gap=.008,chip=.022)
    m.box((0,-.031,-4.219),(8.44,.038,.158),'black')
    for j in range(-48,49):
        m.box((j*.086,-.013,-4.219),(.034,.031,.16),'iron')
    for d in (4.144,4.293):
        m.box((0,-.011,-d),(8.395,.031,.023),'lead')
    for j,n in enumerate((7,9,8,7,9,7)):
        d=4.439+(j+.5)*.628
        stretchers(m,-4.223,4.223,d,.002,.618,.14,n,
                   ('slate','moss','moss','stone','sill'),flat=True,bevel=.015)
    # Worn nosings, separate risers and cut joints continue round the corner.
    for j in range(13):
        d=8.404+j*.388
        h=.138*(j+1)
        m.box((0,h-.107,-d-.019),(8.44,.144,.386),'slate')
        stretchers(m,-4.21,4.21,d,h,.381,.142,8+j%3,
                   ('slate','sill','moss','slate','stone'),flat=True,
                   gap=.009,bevel=.014,chip=.037)
    for sign in (-1,1):
        x=sign*2.651
        m.span((x,-.011,-8.139),(x,1.796,-13.251),.454,.36,'moss')
        m.span((x,.123,-8.139),(x,1.93,-13.251),.484,.117,'sill')
        # A split weathering over the balustrade.
        for j in range(6):
            z=-8.105-j*.854
            y=1.261+j*.287
            m.span((x,y,z),(x,y+.28,z-.839),.439,.069,'sill' if j%3 else 'stain')
        m.lathe(x,-8.284,[(-.23,.366,'slate'),(.102,.366,'moss'),
                (.166,.305,'sill'),(.21,.247,'stone')],8)
        m.lathe(x,-8.284,[(1.263,.255,'slate'),(1.364,.247,'sill'),
                (1.424,.171,'iron')],8)


def tapers(m):
    """A few shielded tallow lights left behind the ironwork."""
    for side in (-1,1):
        with m.at(side*2.5,0,-2,-side*pi/2):
            for i,num in enumerate((2,0,3) if side<0 else (1,3,0)):
                x=(i-1)*1.003
                for j in range(num):
                    u=x+(.097,-.086,-.201)[j]
                    z=(-.407,-.374,-.48)[j]
                    h=(1.017,.969,.924)[j]+.039*i+.018*side
                    m.lathe(u,z,[(.831,.052,'shadow'),(.869,.051,'ivory'),
                            (.881,.034,'stone'),(h,.033,'ivory'),(h+.011,.024,'lead')],6)
                    m.pipe((u,h-.003,z),(u,h+.063,z),.004,'iron',4)
                    if j!=2:
                        m.pipe((u,h+.019,z),(u,h+.126,z+.014),.022,'ember',6,tip=.002)
